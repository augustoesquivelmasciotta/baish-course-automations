#!/usr/bin/env python3
"""Join the ASTN availability-poll CSV export with the prepared applicants.

The MCP layer exposes only the anonymous aggregate (`availability_heatmap`), so the
per-person availability pass runs off the poll's CSV export. Deterministic work
happens here: parse the wide CSV, join respondents to applicants by normalized name,
validate every slot count against the persisted heatmap (fail loud on mismatch), and
compute viable blocks plus the partition the report needs. The rules this implements
live in `docs/cohort-scheduling-criteria.md`; scores are frozen before this runs.

Usage:
    prepare_availability.py POLL_CSV PREPARED_JSON --heatmap HEATMAP_JSON
                            [--top A04,A22,...] [--session-slots 4] [-o OUT.json]

POLL_CSV       wide export: one row per respondent, one column per 30-min slot,
               cells "Available" / "Maybe" / empty. A summary "Availability Score"
               row is skipped.
PREPARED_JSON  output of prepare_applications.py. Refs are per-run: pass --top refs
               from the SAME run's payload, never from an older report.
HEATMAP_JSON   persisted mcp__astn__availability_heatmap result (raw JSON or the
               MCP text envelope). Validation baseline, not a data source: any
               per-slot count mismatch aborts (usually a stale export while the
               poll is live — re-export and retry).
--top          accept-list refs in rank order. Enables the top-N block tables and
               the partition (core / partial / individual cases / no data).
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
HEADER_RE = re.compile(r"^(Mon|Tue|Wed|Thu|Fri|Sat|Sun) (\d{1,2}):(\d{2}) (AM|PM)$")
SCORE_ROW = "availability score"
BLOCK_WIDTHS = [3, 4, 5]  # 1h30 / 2h / 2h30 at 30-min slots


def norm_name(raw: str) -> str:
    text = "".join(c for c in unicodedata.normalize("NFD", raw) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", text).strip().lower()


def hm(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def parse_header(columns: list[str]) -> dict[int, tuple[int, int]]:
    """Map CSV column index -> (day, minutes-from-midnight). Column 0 is Respondent."""
    slots: dict[int, tuple[int, int]] = {}
    for i, col in enumerate(columns):
        m = HEADER_RE.match(col.strip())
        if not m:
            continue
        hour = int(m.group(2)) % 12 + (12 if m.group(4) == "PM" else 0)
        slots[i] = (DAYS.index(m.group(1)), hour * 60 + int(m.group(3)))
    if not slots:
        raise SystemExit("error: no slot columns recognized in the CSV header — new export format?")
    return slots


def load_poll(path: Path) -> dict[str, dict[tuple[int, int], str]]:
    """Respondent name -> {(day, minutes): 'a'|'m'}. Empty cells are absent."""
    rows = list(csv.reader(path.open(encoding="utf-8-sig")))
    if not rows:
        raise SystemExit(f"error: {path} is empty")
    slots_by_col = parse_header(rows[0])
    people: dict[str, dict[tuple[int, int], str]] = {}
    for row in rows[1:]:
        if not row or not row[0].strip() or row[0].strip().lower() == SCORE_ROW:
            continue
        name = row[0].strip()
        if name in people:
            raise SystemExit(f"error: duplicate respondent row in the CSV: {name!r}")
        marks: dict[tuple[int, int], str] = {}
        for i, cell in enumerate(row):
            value = cell.strip().lower()
            if i not in slots_by_col or not value:
                continue
            if value not in {"available", "maybe"}:
                raise SystemExit(f"error: unexpected cell value {cell!r} for {name!r} — new export format?")
            marks[slots_by_col[i]] = "a" if value == "available" else "m"
        people[name] = marks
    if not people:
        raise SystemExit(f"error: no respondent rows found in {path}")
    return people


def load_json_maybe_enveloped(path: Path) -> object:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list) and data and isinstance(data[0], dict) and data[0].get("type") == "text":
        data = json.loads(data[0]["text"])
    return data


def validate_against_heatmap(people: dict, heatmap_path: Path) -> None:
    """Every (available, maybe) count per slot must match the heatmap exactly."""
    heat = load_json_maybe_enveloped(heatmap_path)
    if not isinstance(heat, dict) or "slots" not in heat:
        raise SystemExit(f"error: {heatmap_path} does not look like an availability_heatmap result")
    expected = heat["slots"]
    respondent_count = heat.get("respondentCount")

    counts: dict[str, list[int]] = {}
    for marks in people.values():
        for (day, minutes), value in marks.items():
            key = f"{day}|{minutes}"
            counts.setdefault(key, [0, 0])[0 if value == "a" else 1] += 1

    mismatches = []
    for key in sorted(set(counts) | set(expected)):
        got_a, got_m = counts.get(key, [0, 0])
        want = expected.get(key) or {}
        want_a, want_m = int(want.get("available", 0)), int(want.get("maybe", 0))
        if (got_a, got_m) != (want_a, want_m):
            day, minutes = key.split("|")
            mismatches.append(
                f"  {DAYS[int(day)]} {hm(int(minutes))}: csv available={got_a} maybe={got_m}, "
                f"heatmap available={want_a} maybe={want_m}"
            )
    if respondent_count is not None and respondent_count != len(people):
        mismatches.insert(0, f"  respondentCount: csv={len(people)}, heatmap={respondent_count}")
    if mismatches:
        shown = "\n".join(mismatches[:10])
        more = f"\n  ... and {len(mismatches) - 10} more" if len(mismatches) > 10 else ""
        raise SystemExit(
            "error: CSV does not match the heatmap — refusing to run on unverified data.\n"
            f"{shown}{more}\n"
            "  Most likely the poll moved after the export (it stays open). Re-export the CSV,\n"
            "  re-persist the heatmap, and run again."
        )
    print(f"  heatmap validation: OK ({len(expected)} slots, {len(people)} respondents)")


def compact_windows(marks: dict[tuple[int, int], str]) -> str:
    """Human-readable per-day runs; a trailing 'm' marks maybe-only runs."""
    parts = []
    for day in range(len(DAYS)):
        minutes = sorted(m for (d, m) in marks if d == day)
        if not minutes:
            continue
        runs, start, prev = [], minutes[0], minutes[0]
        for m in minutes[1:]:
            if m == prev + 30:
                prev = m
            else:
                runs.append((start, prev))
                start = prev = m
        runs.append((start, prev))
        rendered = []
        for a, b in runs:
            maybe_only = all(marks[(day, x)] == "m" for x in range(a, b + 30, 30))
            rendered.append(f"{hm(a)}-{hm(b + 30)}" + ("m" if maybe_only else ""))
        parts.append(f"{DAYS[day]} " + ",".join(rendered))
    return " | ".join(parts) or "nothing marked"


def contiguous_blocks(all_slots: set[tuple[int, int]], width: int) -> list[tuple[int, int]]:
    """(day, start) pairs whose `width` consecutive 30-min slots all exist in the poll grid."""
    blocks = []
    for day, start in sorted(all_slots):
        if all((day, start + 30 * i) in all_slots for i in range(width)):
            blocks.append((day, start))
    return blocks


def block_fits(marks: dict, day: int, start: int, width: int, firm_only: bool) -> bool:
    values = [marks.get((day, start + 30 * i)) for i in range(width)]
    return all(v == "a" or (not firm_only and v == "m") for v in values)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("poll_csv", type=Path)
    parser.add_argument("prepared_json", type=Path)
    parser.add_argument("--heatmap", type=Path, required=True, help="Persisted availability_heatmap result")
    parser.add_argument("--top", default=None, help="Comma-separated accept-list refs, rank order")
    parser.add_argument("--session-slots", type=int, default=4, help="Block width in 30-min slots for the partition (default 4 = 2h)")
    parser.add_argument("-o", "--out", type=Path, default=None)
    args = parser.parse_args()

    for path in (args.poll_csv, args.prepared_json, args.heatmap):
        if not path.is_file():
            raise SystemExit(f"error: {path} does not exist")

    people = load_poll(args.poll_csv)
    print(f"poll: {len(people)} respondent(s) in {args.poll_csv.name}")
    validate_against_heatmap(people, args.heatmap)

    prepared = load_json_maybe_enveloped(args.prepared_json)
    applications = prepared.get("applications") if isinstance(prepared, dict) else None
    if not applications:
        raise SystemExit(f"error: {args.prepared_json} has no 'applications' — is it prepare_applications.py output?")

    by_norm: dict[str, dict] = {}
    for app in applications:
        key = norm_name(app["name"])
        if key in by_norm:
            raise SystemExit(f"error: two applicants normalize to the same name ({app['name']!r}) — join by name is unsafe, resolve manually")
        by_norm[key] = app

    matched: dict[str, dict] = {}  # ref -> {"name", "marks"}
    csv_only: list[str] = []
    for name, marks in people.items():
        app = by_norm.get(norm_name(name))
        if app is None:
            csv_only.append(name)
        elif app["ref"] in matched:
            raise SystemExit(f"error: two poll rows matched applicant {app['ref']} ({app['name']!r})")
        else:
            matched[app["ref"]] = {"name": app["name"], "marks": marks}
    no_response = [(a["ref"], a["name"]) for a in applications if a["ref"] not in matched]

    print(f"  joined: {len(matched)}/{len(people)} respondents are applicants")
    if csv_only:
        print(f"  respondents with no matching applicant (poll link is public, ignored): {', '.join(csv_only)}")
    if no_response:
        listed = ", ".join(f"{name} ({ref})" for ref, name in no_response)
        print(f"  applicants with no poll response: {listed}")

    top_refs: list[str] = []
    if args.top:
        top_refs = [r.strip() for r in args.top.split(",") if r.strip()]
        known = {a["ref"] for a in applications}
        unknown = [r for r in top_refs if r not in known]
        if unknown:
            raise SystemExit(
                f"error: --top refs not in {args.prepared_json.name}: {', '.join(unknown)}. "
                "Refs are per-run; take them from this run's payload, not from an older report."
            )

    all_slots = {slot for person in people.values() for slot in person}
    result: dict = {
        "pollCsv": str(args.poll_csv),
        "preparedJson": str(args.prepared_json),
        "respondents": len(people),
        "matched": [
            {"ref": ref, "name": data["name"],
             "windows": compact_windows(data["marks"]),
             "slots": {f"{d}|{m}": v for (d, m), v in sorted(data["marks"].items())}}
            for ref, data in sorted(matched.items())
        ],
        "csvOnly": csv_only,
        "noResponse": [{"ref": ref, "name": name} for ref, name in no_response],
    }

    if top_refs:
        names = {a["ref"]: a["name"] for a in applications}
        top_responding = [r for r in top_refs if r in matched]
        print(f"\n=== blocks by top-{len(top_refs)} firm coverage "
              f"({len(top_responding)} of them responded) ===")
        blocks_out = {}
        for width in BLOCK_WIDTHS:
            scored = []
            for day, start in contiguous_blocks(all_slots, width):
                firm = [r for r in top_responding if block_fits(matched[r]["marks"], day, start, width, True)]
                soft = [r for r in top_responding if block_fits(matched[r]["marks"], day, start, width, False)]
                scored.append({"day": day, "start": start, "firm": firm, "soft": soft})
            scored.sort(key=lambda b: (-len(b["firm"]), -len(b["soft"]), b["day"], b["start"]))
            label = f"{width * 30 // 60}h{'30' if width % 2 else ''}"
            blocks_out[label] = scored[:10]
            print(f"-- {label} --")
            for b in scored[:5]:
                miss = [names[r] for r in top_responding if r not in b["soft"]]
                print(f"  {DAYS[b['day']]} {hm(b['start'])}-{hm(b['start'] + 30 * width)}  "
                      f"firm {len(b['firm'])}/{len(top_responding)}, +maybe {len(b['soft'])}  "
                      f"| out: {', '.join(miss) or '-'}")
        result["topBlocks"] = blocks_out

        # Partition at the session width: viable = argmax firm-coverage blocks.
        width = args.session_slots
        scored = []
        for day, start in contiguous_blocks(all_slots, width):
            firm = [r for r in top_responding if block_fits(matched[r]["marks"], day, start, width, True)]
            scored.append((day, start, firm))
        best = max((len(f) for _, _, f in scored), default=0)
        viable = [(d, s, f) for d, s, f in scored if len(f) == best and best > 0]
        core, partial, cases = [], [], []
        for ref in top_responding:
            hits = sum(1 for _, _, f in viable if ref in f)
            (core if hits == len(viable) else partial if hits else cases).append(ref)
        no_data = [r for r in top_refs if r not in matched]

        print(f"\n=== partition (viable = {len(viable)} block(s) of {width * 30}min covering {best}/{len(top_responding)}) ===")
        for day, start, _ in viable:
            print(f"  viable: {DAYS[day]} {hm(start)}-{hm(start + 30 * width)}")
        print(f"  core ({len(core)}): {', '.join(names[r] for r in core) or '-'}")
        if partial:
            print(f"  partial ({len(partial)}): {', '.join(names[r] for r in partial)}")
        print(f"  individual cases ({len(cases)}):")
        for ref in cases:
            print(f"    {names[ref]}: {compact_windows(matched[ref]['marks'])}")
        if no_data:
            print(f"  no data ({len(no_data)}): {', '.join(names[r] for r in no_data)} — send the poll reminder")
        result["partition"] = {
            "sessionMinutes": width * 30,
            "viableBlocks": [{"day": d, "start": s} for d, s, _ in viable],
            "core": [{"ref": r, "name": names[r]} for r in core],
            "partial": [{"ref": r, "name": names[r]} for r in partial],
            "individualCases": [
                {"ref": r, "name": names[r], "windows": compact_windows(matched[r]["marks"])} for r in cases
            ],
            "noData": [{"ref": r, "name": names[r]} for r in no_data],
        }
    else:
        print("\n(no --top given: joined data only; re-run with the accept refs for blocks + partition)")

    out_path = args.out or args.poll_csv.with_suffix(".availability.json")
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nwrote {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

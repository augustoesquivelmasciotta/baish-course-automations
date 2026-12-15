#!/usr/bin/env python3
"""Normalize a raw ASTN applications dump into a compact, scoring-ready payload.

The MCP `astn_list` call for a live cohort returns ~110KB and overflows the tool
result budget, so the orchestrator persists it to a file and this helper reduces
it. Deterministic work (flattening, normalizing, dropping non-merit fields)
happens here; the model spends its tokens on judgment instead of parsing.

Usage:
    prepare_applications.py RAW_DUMP [-o OUT.json] [--include-reviewed]

RAW_DUMP accepts either shape the MCP layer produces:
  - a plain JSON array of application records
  - the wrapper [{"type": "text", "text": "<json array>"}]

Writes the scoring payload to OUT (default: alongside the input as
<name>.prepared.json) and prints a human-readable summary to stdout.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

# Free-text fields the rubric actually scores, in report order.
ESSAY_FIELDS = [
    "aiSafetyEngagement",
    "howCourseHelps",
    "proudestAchievement",
    "relevantSkills",
    "algoMasQueConsideresQueDebamosSaberDeVosParaTuPostulacion",
]

# Structured fields that inform profile fit and the local-cohort filters.
CONTEXT_FIELDS = ["fieldsOfStudy", "careerStage", "location", "linkedinUrl", "otherProfileUrl"]

# Deliberately excluded from the scoring payload: consent flags, phone, and
# dietary needs carry no merit signal and would only add bias surface + tokens.
EXCLUDED = {
    "phone",
    "email",
    "dataShareConsent",
    "futureCohortsConsent",
    "diversityDataConsent",
    "canMentionName",
    "nomineeEmail",
    "applicationFeedback",
    "heardAbout",
    "pronombres",
    "algunaParticularidadQueDebamosSaberDeTuAlimentacion",
}

CABA_PATTERNS = [
    r"\bcaba\b",
    r"ciudad\s+autonoma",
    r"ciudad\s+de\s+buenos\s+aires",
    r"capital\s+federal",
]
# Greater Buenos Aires: reachable for in-person sessions, with commute friction.
AMBA_PATTERNS = [r"\bla\s+plata\b", r"\bgran\s+buenos\s+aires\b", r"\bamba\b", r"\bzona\s+(norte|sur|oeste)\b"]


def _strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def normalize_location(raw: str | None) -> str:
    """Bucket a free-text location for the in-person requirement.

    The field is unconstrained text: a real cohort produced 16 spellings across
    30 applicants, so exact matching is useless. Buckets are advisory, and the
    raw string always travels with them for the model to overrule.
    """
    if not raw or not str(raw).strip():
        return "unknown"
    norm = _strip_accents(str(raw)).lower().strip()
    if any(re.search(p, norm) for p in AMBA_PATTERNS):
        return "amba"
    if any(re.search(p, norm) for p in CABA_PATTERNS):
        return "caba"
    if re.search(r"\bbuenos\s+aires\b", norm):
        return "caba"
    if re.search(r"\bargentina\b", norm):
        return "ar_unspecified"
    return "other"


def tristate(value) -> str:
    """Map an optional boolean to an explicit three-way state.

    `alternativePlacement` is unanswered far more often than it is false. Folding
    "unanswered" into "no" would silently close the redirect path the selection
    criteria reserve for strong-but-misfit candidates, so it stays distinct.
    """
    if value is None or value == "":
        return "unanswered"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if str(value).strip().lower() in {"true", "yes", "si", "sí", "1"}:
        return "yes"
    return "no"


def load_raw(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"error: {path} is not valid JSON ({exc})")
    # Unwrap the MCP text-content envelope if present.
    if isinstance(data, list) and data and isinstance(data[0], dict) and data[0].get("type") == "text":
        try:
            data = json.loads(data[0]["text"])
        except (json.JSONDecodeError, KeyError) as exc:
            raise SystemExit(f"error: could not unwrap MCP text envelope in {path} ({exc})")
    if not isinstance(data, list):
        raise SystemExit(f"error: expected a JSON array of applications in {path}, got {type(data).__name__}")
    return data


def build_record(app: dict, index: int) -> dict:
    responses = app.get("responses") or {}
    first = str(responses.get("firstName") or "").strip()
    last = str(responses.get("lastName") or "").strip()
    name = " ".join(p for p in (first, last) if p) or "(sin nombre)"

    essays = {}
    for key in ESSAY_FIELDS:
        value = responses.get(key)
        if value not in (None, "", [], {}):
            essays[key] = value

    context = {}
    for key in CONTEXT_FIELDS:
        value = responses.get(key)
        if value not in (None, "", [], {}):
            context[key] = value

    extra = sorted(k for k in responses if k not in {*ESSAY_FIELDS, *CONTEXT_FIELDS, *EXCLUDED, "firstName", "lastName", "alternativePlacement"})

    return {
        "ref": f"A{index:02d}",
        "id": app.get("_id"),
        "name": name,
        "status": app.get("status"),
        "submittedAt": app.get("submittedAt"),
        "locationBucket": normalize_location(responses.get("location")),
        "alternativePlacement": tristate(responses.get("alternativePlacement")),
        "context": context,
        "essays": essays,
        "unmappedFields": extra,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("raw_dump", type=Path, help="Path to the persisted astn_list output")
    parser.add_argument("-o", "--out", type=Path, default=None, help="Output path for the prepared payload")
    parser.add_argument(
        "--include-reviewed",
        action="store_true",
        help="Keep applications already decided (default: score only submitted/under_review)",
    )
    args = parser.parse_args()

    if not args.raw_dump.is_file():
        raise SystemExit(f"error: {args.raw_dump} does not exist")

    raw = load_raw(args.raw_dump)
    open_statuses = {"submitted", "under_review"}
    kept, skipped = [], []
    for app in raw:
        if args.include_reviewed or app.get("status") in open_statuses:
            kept.append(app)
        else:
            skipped.append(app)

    records = [build_record(app, i + 1) for i, app in enumerate(kept)]
    out_path = args.out or args.raw_dump.with_suffix(".prepared.json")

    essay_chars = sum(len(str(v)) for r in records for v in r["essays"].values())
    payload = {
        "sourceFile": str(args.raw_dump),
        "totalInDump": len(raw),
        "scored": len(records),
        "skippedAlreadyDecided": len(skipped),
        "essayChars": essay_chars,
        "approxEssayTokens": essay_chars // 4,
        "applications": records,
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # Human-readable summary; the orchestrator reads this to size the next step.
    print(f"prepared {len(records)} application(s) -> {out_path}")
    if skipped:
        print(f"  skipped {len(skipped)} already-decided (use --include-reviewed to keep)")
    print(f"  essay volume: {essay_chars} chars (~{essay_chars // 4} tokens)")
    if essay_chars // 4 > 60_000:
        print("  WARNING: large payload — score in batches of ~25 applicants")

    buckets: dict[str, int] = {}
    alt: dict[str, int] = {}
    thin = []
    for r in records:
        buckets[r["locationBucket"]] = buckets.get(r["locationBucket"], 0) + 1
        alt[r["alternativePlacement"]] = alt.get(r["alternativePlacement"], 0) + 1
        if sum(len(str(v)) for v in r["essays"].values()) < 200:
            thin.append(r["ref"])
    print(f"  location buckets: {buckets}")
    print(f"  alternativePlacement: {alt}")
    if thin:
        print(f"  thin applications (<200 essay chars): {', '.join(thin)}")
    unmapped = sorted({f for r in records for f in r["unmappedFields"]})
    if unmapped:
        print(f"  NOTE: unmapped response fields present, review if scoring-relevant: {unmapped}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

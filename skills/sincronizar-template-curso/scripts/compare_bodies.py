#!/usr/bin/env python3
"""Compara el template de tareas de curso con las ediciones, fila por fila.

Uso: python3 -I compare_bodies.py <workdir> [--template template]
Lee <workdir>/<fuente>/index.json y <id>.md; escribe report.json y report.md.
Salida: 0 ok, 2 si a una fuente le falta index.json.
"""
import argparse
import difflib
import json
import re
import sys
from pathlib import Path

TITLE_JACCARD_MIN = 0.5
BODY_JACCARD_MIN = 0.4
MIN_LINE_LEN = 15
MIN_TOKEN_LEN = 3
NUMBER_FALLBACK_MIN = 0.15
PHASE_RE = re.compile(r"^\s*\d+\.\s")
NUM_RE = re.compile(r"^\s*(\d+(?:\.\d+)*)(\.?)\s*")
FIELDS = ("title", "priority", "description", "dod")


def ws(s):
    return re.sub(r"\s+", " ", s or "").strip()


def split_title(title):
    """-> (numero sin punto final, tuvo punto final, texto)."""
    m = NUM_RE.match(title or "")
    if not m:
        return None, False, ws(title)
    return m.group(1), bool(m.group(2)), ws((title or "")[m.end():])


def norm_title(title):
    return split_title(title)[2].casefold()


def norm_body(text):
    text = re.sub(r'<span\s+discussion-urls="[^"]*"[^>]*>(.*?)</span>', r"\1", text, flags=re.S)
    text = re.sub(r'<(?:page|mention)\s+url="([^"]*)"[^>]*>(.*?)</(?:page|mention)>',
                  r'<ref url="\1">\2</ref>', text, flags=re.S)
    text = re.sub(r'<(?:page|mention)\s+url="([^"]*)"[^>]*/>', r'<ref url="\1"></ref>', text)
    lines = [ln.rstrip() for ln in text.split("\n")]
    lines = [ln for ln in lines if ln.strip() != "<p />"]
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def edition_markers(text):
    found = []
    for ln in text.split("\n"):
        if re.search(r"-\s*\[[xX]\]", ln) or 'checked="true"' in ln:
            found.append(ln.strip())
    return found


def line_set(lines):
    out = set()
    for ln in lines:
        t = re.sub(r"<[^>]+>", " ", ln)
        t = re.sub(r"^\s*[-*]?\s*\[[ xX]?\]\s*", "", t)
        t = ws(t).casefold()
        if len(t) >= MIN_LINE_LEN:
            out.add(t)
    return out


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def tokens(title):
    return {w for w in re.findall(r"\w+", norm_title(title)) if len(w) >= MIN_TOKEN_LEN}


def load_source(path):
    idx = path / "index.json"
    if not idx.is_file():
        raise FileNotFoundError(str(idx))
    rows = json.loads(idx.read_text(encoding="utf-8"))
    for r in rows:
        f = path / (r["id"] + ".md")
        r["_has_file"] = f.is_file()
        r["_body"] = f.read_text(encoding="utf-8") if f.is_file() else ""
        r["_fetch_issue"] = next((ln for ln in r["_body"].split("\n")
                                  if ln.startswith(("!!TRUNCATED", "!!FETCH_FAILED"))), None)
    return rows


def is_phase(title):
    """Fase: un solo número seguido de punto y espacio, como `2. Difundir...`."""
    return bool(PHASE_RE.match(title or ""))


def match_edition(trows, erows):
    """Parea en tres pasadas: título exacto, título parecido, mismo número."""
    used_t, used_e, found = set(), set(), {}
    cands = [e for e in erows if not e.get("loose")]
    # 1. título exacto: reclama primero sus filas
    by_title = {}
    for t in trows:
        by_title.setdefault(norm_title(t["title"]), []).append(t)
    for e in cands:
        for t in by_title.get(norm_title(e["title"]), []):
            if t["id"] not in used_t:
                used_t.add(t["id"])
                used_e.add(e["id"])
                found[e["id"]] = (t, "title")
                break
    # 2. título parecido: los mejores puntajes primero
    scored = sorted(((jaccard(tokens(e["title"]), tokens(t["title"])), i, j, e, t)
                     for i, e in enumerate(cands) if e["id"] not in used_e
                     for j, t in enumerate(trows) if t["id"] not in used_t),
                    key=lambda x: (-x[0], x[1], x[2]))
    for score, _, _, e, t in scored:
        if score < TITLE_JACCARD_MIN:
            break
        if e["id"] in used_e or t["id"] in used_t:
            continue
        used_t.add(t["id"])
        used_e.add(e["id"])
        found[e["id"]] = (t, "similar")
    # 3. mismo número, solo si la fila sigue libre y los títulos no son ajenos
    for e in cands:
        if e["id"] in used_e:
            continue
        n = split_title(e["title"])[0]
        if not n:
            continue
        best, best_s = None, NUMBER_FALLBACK_MIN
        for t in trows:
            if t["id"] in used_t or split_title(t["title"])[0] != n:
                continue
            sc = jaccard(tokens(e["title"]), tokens(t["title"]))
            if sc > best_s:
                best, best_s = t, sc
        if best is not None:
            used_t.add(best["id"])
            used_e.add(e["id"])
            found[e["id"]] = (best, "number")
    pairs = [(found[e["id"]][0], e, found[e["id"]][1]) for e in cands if e["id"] in found]
    unmatched = [e for e in cands if e["id"] not in found]
    missing = [t for t in trows if t["id"] not in used_t]
    return pairs, unmatched, missing


def compare_pair(t, e, method):
    tl, el = norm_body(t["_body"]), norm_body(e["_body"])
    differing = [f for f in FIELDS if ws(t.get(f)) != ws(e.get(f))]
    body_same = tl == el
    diff = "" if body_same else "\n".join(difflib.unified_diff(
        tl, el, fromfile="template", tofile="edicion", lineterm=""))
    return {
        "template_id": t["id"], "edition_id": e["id"],
        "template_title": t["title"], "edition_title": e["title"],
        "method": method,
        "number_changed": split_title(t["title"])[0] != split_title(e["title"])[0],
        "status": "identical" if body_same and not differing else "differs",
        "body_differs": not body_same,
        "fields_differing": differing,
        "diff": diff,
        "edition_markers": [] if body_same else edition_markers(e["_body"]),
        "fetch_issues": [x for x in (t["_fetch_issue"], e["_fetch_issue"]) if x],
    }


def redundancy(trows):
    out = {"duplicated_numbers": [], "trailing_dot_numbers": [], "overlaps": [],
           "empty_bodies": [], "pending_notes": []}
    nums = {}
    for t in trows:
        n, dot, _ = split_title(t["title"])
        if n:
            nums.setdefault(n, []).append(t["title"])
    out["duplicated_numbers"] = [{"number": n, "titles": ts} for n, ts in nums.items() if len(ts) > 1]
    dotted = [(t["title"], split_title(t["title"])) for t in trows
              if split_title(t["title"])[0] and "." in split_title(t["title"])[0]]
    with_dot = [title for title, (_, d, _) in dotted if d]
    if dotted and len(with_dot) / len(dotted) < 0.5:
        out["trailing_dot_numbers"] = with_dot
    sets = [(t, tokens(t["title"]), line_set(norm_body(t["_body"]))) for t in trows]
    for i in range(len(sets)):
        for j in range(i + 1, len(sets)):
            a, b = sets[i], sets[j]
            if is_phase(a[0]["title"]) or is_phase(b[0]["title"]):
                continue
            if a[0].get("parent_id") == b[0]["id"] or b[0].get("parent_id") == a[0]["id"]:
                continue
            tj, bj = jaccard(a[1], b[1]), jaccard(a[2], b[2])
            if tj >= TITLE_JACCARD_MIN or bj >= BODY_JACCARD_MIN:
                out["overlaps"].append({"a": a[0]["title"], "b": b[0]["title"],
                                        "title_jaccard": round(tj, 2), "body_jaccard": round(bj, 2)})
    for t in trows:
        if not norm_body(t["_body"]) and not is_phase(t["title"]):
            out["empty_bodies"].append(t["title"])
        k = len(re.findall(r"\\?\[pendiente", t["_body"]))
        if k:
            out["pending_notes"].append({"title": t["title"], "count": k})
    return out


def render_md(report):
    L = ["# Reporte de sincronización del template", ""]
    for name, ed in report["editions"].items():
        L += [f"## {name}", "", "| Nº | Título | Estado | Campos que difieren |", "|---|---|---|---|"]
        for p in ed["pairs"]:
            num = split_title(p["template_title"])[0] or ""
            fields = list(p["fields_differing"]) + (["body"] if p["body_differs"] else [])
            if p["number_changed"]:
                fields.append("numero")
            L.append(f"| {num} | {norm_title(p['template_title'])} | {p['status']} | {', '.join(fields)} |")
        for m in ed["missing_in_edition"]:
            L.append(f"| {split_title(m['title'])[0] or ''} | {norm_title(m['title'])} | missing | |")
        L.append("")
        for p in ed["pairs"]:
            if p["status"] == "identical":
                continue
            L += [f"<details><summary>{p['edition_title']}</summary>", ""]
            if p["edition_markers"]:
                L += ["Contenido propio de la edición (no pisar a ciegas):", ""]
                L += [f"- `{x}`" for x in p["edition_markers"]] + [""]
            if p["fetch_issues"]:
                L += [f"Aviso de lectura: {', '.join(p['fetch_issues'])}", ""]
            if p["diff"]:
                L += ["```diff", p["diff"], "```", ""]
            L += ["</details>", ""]
        L += ["### Sin pareja", ""]
        L += [f"- Solo en la edición: {u['title']}" for u in ed["unmatched_in_edition"]]
        L += [f"- Solo en el template: {m['title']}" for m in ed["missing_in_edition"]]
        L += [f"- Suelta: {x['title']}" for x in ed["loose"]]
        L.append("")
    r = report["redundancy"]
    L += ["## Redundancias en el template", ""]
    L += [f"- Número duplicado {d['number']}: {'; '.join(d['titles'])}" for d in r["duplicated_numbers"]]
    L += [f"- Punto final en el número: {t}" for t in r["trailing_dot_numbers"]]
    L += [f"- Se pisan: {o['a']} / {o['b']} (títulos {o['title_jaccard']}, cuerpos {o['body_jaccard']})"
          for o in r["overlaps"]]
    L += [f"- Cuerpo vacío: {t}" for t in r["empty_bodies"]]
    L += [f"- Notas pendiente ({n['count']}): {n['title']}" for n in r["pending_notes"]]
    L.append("")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("workdir")
    ap.add_argument("--template", default="template")
    a = ap.parse_args(argv)
    wd = Path(a.workdir)
    try:
        trows = load_source(wd / a.template)
        sources = {d.name: load_source(d) for d in sorted(wd.iterdir())
                   if d.is_dir() and d.name != a.template}
    except FileNotFoundError as err:
        print(f"falta {err}", file=sys.stderr)
        return 2
    report = {"template": a.template, "editions": {}, "redundancy": redundancy(trows)}
    for name, erows in sources.items():
        pairs, unmatched, missing = match_edition(trows, erows)
        report["editions"][name] = {
            "pairs": [compare_pair(t, e, m) for t, e, m in pairs],
            "unmatched_in_edition": [{"id": e["id"], "title": e["title"]} for e in unmatched],
            "missing_in_edition": [{"id": t["id"], "title": t["title"]} for t in missing],
            "loose": [{"id": e["id"], "title": e["title"]} for e in erows if e.get("loose")],
        }
    (wd / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (wd / "report.md").write_text(render_md(report), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

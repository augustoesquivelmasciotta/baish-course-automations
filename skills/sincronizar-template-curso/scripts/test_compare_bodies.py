import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def write(d, rows):
    d.mkdir(parents=True)
    idx = []
    for i, (title, body, extra) in enumerate(rows):
        pid = d.name[:1] * 8 + f"{i:024d}"
        row = {"id": pid, "title": title, "url": "u", "last_edited": "t", "status": "", "priority": "",
               "description": "", "dod": "", "parent_id": None}
        row.update(extra)
        idx.append(row)
        (d / f"{row['id']}.md").write_text(body, encoding="utf-8")
    (d / "index.json").write_text(json.dumps(idx), encoding="utf-8")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        body_a = "- [ ] Publicar el formulario de inscripcion en ASTN\n- [ ] Avisar en los canales de difusion"
        write(wd / "template", [
            ("1.3 Abrir la inscripción del curso", body_a, {}),
            ("1.3 Abrir inscripción del curso formulario", "- [ ] Revisar el formulario antes de publicarlo\n<p />", {}),
            ("2.1 Coordinar comunicación pública", "", {}),
            ("5.1 Comunicar el cierre", "- [ ] Mandar el mensaje de cierre a participantes", {}),
            ("3. Difundir el curso", "", {"id": "p" * 32}),
            ("3.1 Difundir el curso en redes", "- [ ] Publicar el anuncio del curso en redes sociales", {"parent_id": "p" * 32}),
            ("4.4 Gestionar la facilitación", "- [ ] Coordinar las sesiones con facilitadores", {}),
            ("4.4 Abrir la inscripción en ASTN", "- [ ] Publicar la inscripción en ASTN", {}),
        ])
        write(wd / "tais", [
            ("1.3 Abrir la inscripción del curso", body_a + "\n", {}),
            ("1.3 Abrir inscripción del curso formulario",
             "- [x] Revisar el formulario antes de publicarlo\n- [ ] Pedir OK al coordinador", {}),
            ("9.9 Coordinar comunicación pública", "", {}),
            ("Llamar a la sede", "algo", {"loose": True}),
            ("3. Difundir el curso", "", {}),
            ("3.1 Difundir el curso en redes", "- [ ] Publicar el anuncio del curso en redes sociales", {}),
            ("4.4 Abrir la inscripción en ASTN y la planilla", "- [ ] Publicar la inscripción en ASTN", {}),
        ])
        r = subprocess.run([sys.executable, "-I", str(HERE / "compare_bodies.py"), str(wd)])
        assert r.returncode == 0, "exit code"
        rep = json.loads((wd / "report.json").read_text(encoding="utf-8"))
        ed = rep["editions"]["tais"]
        by = {p["template_title"]: p for p in ed["pairs"]}
        assert by["1.3 Abrir la inscripción del curso"]["status"] == "identical"
        b = by["1.3 Abrir inscripción del curso formulario"]
        assert b["status"] == "differs" and b["body_differs"] and b["edition_markers"], b
        assert "-" in b["diff"] and b["diff"].startswith("--- template")
        c = by["2.1 Coordinar comunicación pública"]
        assert c["method"] == "title" and c["number_changed"] and not c["body_differs"] and c["fields_differing"] == ["title"], c
        d = by["4.4 Abrir la inscripción en ASTN"]
        assert d["edition_title"] == "4.4 Abrir la inscripción en ASTN y la planilla" and d["method"] == "similar", d
        assert [m["title"] for m in ed["missing_in_edition"]] == ["5.1 Comunicar el cierre", "4.4 Gestionar la facilitación"]
        assert [x["title"] for x in ed["loose"]] == ["Llamar a la sede"]
        red = rep["redundancy"]
        assert red["duplicated_numbers"] and red["duplicated_numbers"][0]["number"] == "1.3"
        assert red["overlaps"], "overlap"
        assert not any("Difundir" in x for x in red["empty_bodies"]), red["empty_bodies"]
        assert not any("Difundir" in o["a"] + o["b"] for o in red["overlaps"]), red["overlaps"]
        assert "2.1 Coordinar comunicación pública" in red["empty_bodies"]
        (wd / "roto").mkdir()
        r2 = subprocess.run([sys.executable, "-I", str(HERE / "compare_bodies.py"), str(wd)],
                            stderr=subprocess.DEVNULL)
        assert r2.returncode == 2, "falta index.json debe dar 2"
    print("OK: todos los chequeos pasaron")


main()

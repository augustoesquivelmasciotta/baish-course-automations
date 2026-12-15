import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vista_template as vt  # noqa: E402

FIXTURE = {
    "title": "Template de cursos: estructura",
    "info": ["Contexto de prueba"],
    "trees": [
        {"key": "template", "label": "Template", "editable": True, "nodes": [
            {"id": "a" * 32, "title": "Preparar la edición", "number": "1.", "status": "Not started", "change": None,
             "children": [
                 {"id": "b" * 32, "title": "Definir fechas", "number": "1.0.1", "status": "Not started", "change": None, "children": []},
                 {"id": "new-1", "title": "Confirmar sede", "number": None, "status": "Not started",
                  "change": {"type": "new", "why": "Falta el paso"}, "children": []},
             ]},
            {"id": "c" * 32, "title": "Cierre </script>", "number": "2.", "status": "Done",
             "change": {"type": "rename", "why": "Más claro", "from": "Cerrar"}, "children": []},
        ]},
        {"key": "ed", "label": "Edición", "editable": False, "nodes": []},
    ],
}


ROSTER = [{"name": "el coordinador", "id": "11111111-aaaa"}, {"name": "el owner de TAIS", "id": "22222222-bbbb"}]
MEETING = {
    "title": "Weekly Cursos (19/11): tareas para Notion",
    "crumb": "Weekly Cursos",
    "info": ["Reunión del 19/11"],
    "unreadSources": ["Gemini notes de leadership: no se pudo abrir"],
    "ambiguities": [
        {"id": "amb-1", "letter": "A", "text": "¿Quién se encarga de la sede?", "assumed": "el owner de TAIS", "affects": ["new-1"]},
        {"id": "amb-2", "letter": "B", "text": "¿La fecha es el 25 o el 26?", "assumed": "el 25", "affects": ["new-2", "d" * 32]},
    ],
    "trees": [
        {"key": "crear", "label": "Crear en 📑 Tasks", "editable": True, "numbering": False,
         "schema": [{"name": "Assignee", "type": "person", "options": ROSTER}, {"name": "Dates", "type": "date"}],
         "nodes": [
             {"id": "new-1", "title": "Confirmar sede </script>", "number": None, "status": None,
              "change": {"type": "new", "why": "Lo dijeron en la reunión"},
              "props": [{"name": "Assignee", "type": "person", "value": "el owner de TAIS"}, {"name": "Dates", "type": "date", "value": "25 de noviembre de 2026"}],
              "body": "- [ ] Pedir la sala", "children": [
                  {"id": "new-1a", "title": "Mandar mail", "number": None, "status": None, "change": {"type": "new", "why": "x"}, "children": []}]},
             {"id": "new-2", "title": "Cerrar inscripción", "number": None, "status": None,
              "change": {"type": "new", "why": "x"}, "props": [{"name": "Assignee", "type": "person", "value": "el coordinador"}], "children": []},
         ]},
        {"key": "cambiar", "label": "Cambiar una tarea existente", "editable": True, "numbering": False, "schema": [],
         "nodes": [{"id": "d" * 32, "title": "Armar agenda", "number": None, "status": "Not started",
                    "change": {"type": "edit", "why": "Cambia el texto"}, "body": "- [ ] uno", "proposedBody": "- [ ] uno\n- [ ] dos", "children": []}]},
    ],
    "messages": [
        {"id": "m1", "to": "el owner de TAIS", "channel": "DM Slack", "text": "Hola el owner de TAIS, te asigné la sede.", "why": "Tarea nueva"},
        {"id": "m2", "to": "#gobernanza-equipo", "channel": "Canal", "text": "Resumen de la weekly.", "accepted": False},
        {"id": "m3", "to": "Persona Tres", "channel": "WhatsApp (lo mandás vos)", "text": "Resumen", "noAccept": True},
    ],
    "readonly": [{"label": "Ya trackeado", "items": ["Lanzar la inscripción", "Armar el flyer"]},
                 {"label": "No se crea", "items": ["Idea suelta"]}],
}


class VistaTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.json = self.tmp / "prop.json"
        self.json.write_text(json.dumps(FIXTURE, ensure_ascii=False), encoding="utf-8")

    def build(self):
        self.assertEqual(vt.main(["page", str(self.json)]), 0)
        return self.tmp / "prop.html"

    def test_page_embeds_data_without_external_urls(self):
        text = self.build().read_text(encoding="utf-8")
        self.assertEqual(vt.load_data(self.tmp / "prop.html"), FIXTURE)
        self.assertIn("Confirmar sede", text)
        self.assertNotRegex(text, r"<(script|link)[^>]+(src|href)=[\"']https?:")
        self.assertNotIn("</script>\"", text.split('id="data">')[1].split("</script>")[0])

    def test_safe_url_allows_slack_app_links(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node no disponible")
        page = self.build().read_text(encoding="utf-8")
        fn = re.search(r"function safeUrl\(u\) \{.*?\}\n", page).group(0)
        prog = fn + "console.log(JSON.stringify([safeUrl('slack://channel?team=T&id=D&message=1.2'), safeUrl('https://a.b'), safeUrl('javascript:alert(1)')]));"
        out = json.loads(subprocess.run([node, "-e", prog], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out, ["slack://channel?team=T&id=D&message=1.2", "https://a.b", "#"])

    def test_open_endpoint_only_opens_slack_links(self):
        src = self.build()
        log = self.tmp / "opened.txt"
        fake = self.tmp / "fake-open.sh"
        fake.write_text('#!/bin/sh\necho "$1" >> "%s"\n' % log)
        fake.chmod(0o755)
        old = vt.OPEN_BIN
        vt.OPEN_BIN = str(fake)
        srv = vt.make_server(src)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"

        def post(url):
            req = urllib.request.Request(f"{base}/api/open?t={srv.token}", data=json.dumps({"url": url}).encode(),
                                         headers={"Content-Type": "application/json"}, method="POST")
            return urllib.request.urlopen(req)
        try:
            ok = "slack://channel?team=<SLACK_TEAM_ID>&id=<SLACK_DM_ID>&message=1795111919.216709"
            self.assertEqual(json.loads(post(ok).read())["ok"], True)
            for bad in ["https://evil.example", "slack://channel?team=T&id=D;rm -rf", "file:///etc/passwd"]:
                with self.assertRaises(urllib.error.HTTPError) as cm:
                    post(bad)
                self.assertEqual(cm.exception.code, 400)
            req = urllib.request.Request(f"{base}/api/open?t={srv.token}", data=b"[1, 2]",
                                         headers={"Content-Type": "application/json"}, method="POST")
            with self.assertRaises(urllib.error.HTTPError) as cm:
                urllib.request.urlopen(req)
            self.assertEqual(cm.exception.code, 400)
            self.assertEqual(log.read_text().split(), [ok])
        finally:
            vt.OPEN_BIN = old
            srv.shutdown()
            srv.server_close()

    def test_answer_writes_result_and_rejects_second(self):
        src = self.build()
        srv = vt.make_server(src)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        t = srv.token
        try:
            html_ = urllib.request.urlopen(f"{base}/?t={t}").read().decode()
            self.assertIn("Confirmar sede", html_)
            with self.assertRaises(urllib.error.HTTPError) as cm:
                urllib.request.urlopen(f"{base}/?t=mal")
            self.assertEqual(cm.exception.code, 403)
            body = {"trees": [{"key": "template", "label": "Template", "nodes": [
                {"id": "a" * 32, "title": "X", "number": "1.", "parentId": None, "order": 0, "change": None, "comment": "ok"}]}]}
            req = urllib.request.Request(f"{base}/api/answer?t={t}", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"}, method="POST")
            self.assertEqual(json.loads(urllib.request.urlopen(req).read())["ok"], True)
            self.assertTrue(srv.done.is_set())
            res = json.loads((self.tmp / "prop-resultado.json").read_text(encoding="utf-8"))
            self.assertEqual(res["trees"][0]["nodes"][0]["comment"], "ok")
            self.assertTrue(json.loads((self.tmp / "prop-status.json").read_text())["ok"])
            estado = json.loads(urllib.request.urlopen(f"{base}/api/estado?t={t}").read())
            self.assertEqual(estado["answer"], res)
            with self.assertRaises(urllib.error.HTTPError) as cm:
                urllib.request.urlopen(req)
            self.assertEqual(cm.exception.code, 409)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_props_and_body_reach_html_and_script_is_escaped(self):
        data = json.loads(json.dumps(FIXTURE))
        n = data["trees"][0]["nodes"][0]
        n["url"] = "<NOTION_PAGE_URL>/" + "a" * 32
        n["props"] = [{"name": "Carril", "type": "select", "value": "Logística"},
                      {"name": "Status", "type": "status", "value": "Not started"}]
        n["body"] = "- [ ] Paso uno\n<script>alert(1)</script>\n<toggle>\nResumen\n\tdetalle **negrita**\n</toggle>"
        self.json.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        page = self.build()
        text = page.read_text(encoding="utf-8")
        self.assertEqual(vt.load_data(page), data)
        self.assertIn("Logística", text)
        self.assertIn("Paso uno", text)
        self.assertNotIn("<script>alert(1)", text)
        self.assertIn("\\u003cscript>alert", text)
        node = shutil.which("node")
        if not node:
            self.skipTest("node no disponible para probar el renderizador")
        code = text.split("/*MD-START*/")[1].split("/*MD-END*/")[0]
        prog = code + "\nconsole.log(JSON.stringify([md(%s), inl('**b** [x](javascript:1) \\\\. <mention url=\"https://a.b\">T</mention>')]));" % json.dumps(n["body"])
        out = subprocess.run([node, "-e", prog], capture_output=True, text=True, check=True).stdout
        html_, inline = json.loads(out)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html_)
        self.assertNotIn("<script", html_)
        self.assertIn('<span class="cb">', html_)
        self.assertIn('<span class="nt">Resumen</span></summary><div class="kids">', html_)
        self.assertIn("<b>negrita</b>", html_)
        self.assertIn('href="#"', inline)
        self.assertIn('class="mn"', inline)

    def test_inline_comments_reach_answer(self):
        page = self.build()
        text = page.read_text(encoding="utf-8")
        for needle in ("inlineComments", "Comentar", "createTreeWalker", "mark.ic"):
            self.assertIn(needle, text)
        self.assertNotIn("innerHTML = md(info.body).replace", text)
        srv = vt.make_server(page)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        ic = {"id": "ic-1", "field": "body", "quote": "Paso", "prefix": "- [ ] ", "suffix": " uno", "text": "revisar", "at": "2026-11-16T10:00:00Z"}
        body = {"trees": [{"key": "template", "label": "Template", "nodes": [
            {"id": "a" * 32, "title": "X", "number": "1.", "parentId": None, "order": 0, "change": None,
             "comment": "fila", "inlineComments": [ic]}]}]}
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}/api/answer?t={srv.token}",
                                         data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
            urllib.request.urlopen(req).read()
        finally:
            srv.shutdown()
            srv.server_close()
        res = json.loads((self.tmp / "prop-resultado.json").read_text(encoding="utf-8"))
        node = res["trees"][0]["nodes"][0]
        self.assertEqual(node["inlineComments"], [ic])
        self.assertEqual(node["comment"], "fila")

    def test_prop_edits_reach_answer(self):
        data = json.loads(json.dumps(FIXTURE))
        data["trees"][0]["schema"] = [{"name": "Status", "type": "status", "options": [{"name": "Not started", "color": "gray"}, {"name": "Done", "color": "green"}]}]
        self.json.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        page = self.build()
        text = page.read_text(encoding="utf-8")
        for needle in ("propEdits", "openMenu", "type=\"date\"" if False else "'date'", "Vacío"):
            self.assertIn(needle, text)
        self.assertEqual(vt.load_data(page)["trees"][0]["schema"][0]["name"], "Status")
        srv = vt.make_server(page)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        edits = {"Status": {"from": "Not started", "to": "Done"}, "Tags": {"from": None, "to": ["Recurring"]}}
        body = {"trees": [{"key": "template", "label": "Template", "nodes": [
            {"id": "a" * 32, "title": "X", "number": "1.", "parentId": None, "order": 0, "change": None,
             "comment": "", "inlineComments": [], "propEdits": edits}]}]}
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}/api/answer?t={srv.token}",
                                         data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
            urllib.request.urlopen(req).read()
        finally:
            srv.shutdown()
            srv.server_close()
        res = json.loads((self.tmp / "prop-resultado.json").read_text(encoding="utf-8"))
        self.assertEqual(res["trees"][0]["nodes"][0]["propEdits"], edits)

    def test_proposed_body_and_body_edit(self):
        data = json.loads(json.dumps(FIXTURE))
        n = data["trees"][0]["nodes"][0]
        n["body"] = "- [ ] uno\n- [ ] dos\n- [ ] tres"
        n["proposedBody"] = "- [ ] uno\n- [ ] DOS nuevo\n- [ ] tres"
        n["change"] = {"type": "edit", "why": "mejor texto"}
        self.json.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        page = self.build()
        text = page.read_text(encoding="utf-8")
        for needle in ("proposedBody", "Ver cambios", "Cambia el cuerpo", "Cuerpo editado", "bodyEdit", "Editar"):
            self.assertIn(needle, text)
        self.assertEqual(vt.load_data(page)["trees"][0]["nodes"][0]["proposedBody"], n["proposedBody"])
        node = shutil.which("node")
        if node:
            code = text.split("/*MD-START*/")[1].split("/*MD-END*/")[0]
            prog = code + "\nconsole.log(JSON.stringify(diffHtml(%s, %s)));" % (json.dumps(n["body"]), json.dumps(n["proposedBody"]))
            out = json.loads(subprocess.run([node, "-e", prog], capture_output=True, text=True, check=True).stdout)
            self.assertIn('class="dchunk del"', out)
            self.assertIn('class="dchunk add"', out)
            self.assertIn("DOS nuevo", out)
        srv = vt.make_server(page)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        body = {"trees": [{"key": "template", "label": "Template", "nodes": [
            {"id": "a" * 32, "title": "X", "number": "1.", "parentId": None, "order": 0,
             "change": {"type": "edit", "why": "mejor texto", "from": None, "accepted": True},
             "comment": "", "inlineComments": [], "propEdits": {}, "bodyEdit": "- [ ] final"}]}]}
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}/api/answer?t={srv.token}",
                                         data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
            urllib.request.urlopen(req).read()
        finally:
            srv.shutdown()
            srv.server_close()
        res = json.loads((self.tmp / "prop-resultado.json").read_text(encoding="utf-8"))
        got = res["trees"][0]["nodes"][0]
        self.assertEqual(got["bodyEdit"], "- [ ] final")
        self.assertEqual(got["change"]["type"], "edit")

    def _server(self):
        page = self.build()
        srv = vt.make_server(page)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        return page, srv, f"http://127.0.0.1:{srv.server_address[1]}"

    def test_comments_endpoint_writes_file_and_log(self):
        page, srv, base = self._server()
        threads = [{"id": "th-1", "nodeId": "a" * 32, "messages": [{"by": "user", "text": "hola", "at": "2026-11-17T10:00:00Z"}], "resolved": False},
                   {"id": "th-2", "nodeId": "a" * 32, "field": "body", "quote": "x", "prefix": "", "suffix": "",
                    "messages": [{"by": "user", "text": "a", "at": "t1"}, {"by": "claude", "text": "b", "at": "t2"}], "resolved": True}]
        try:
            req = urllib.request.Request(f"{base}/api/comments?t={srv.token}", data=json.dumps({"threads": threads}).encode(),
                                         headers={"Content-Type": "application/json"}, method="POST")
            self.assertTrue(json.loads(urllib.request.urlopen(req).read())["ok"])
            bad = urllib.request.Request(f"{base}/api/comments?t=mal", data=b"{}", method="POST")
            with self.assertRaises(urllib.error.HTTPError) as cm:
                urllib.request.urlopen(bad)
            self.assertEqual(cm.exception.code, 403)
            bad2 = urllib.request.Request(f"{base}/api/comments?t={srv.token}", data=b'{"x":1}', method="POST")
            with self.assertRaises(urllib.error.HTTPError) as cm:
                urllib.request.urlopen(bad2)
            self.assertEqual(cm.exception.code, 400)
            self.assertFalse((self.tmp / "prop-resultado.json").exists())
        finally:
            srv.shutdown()
            srv.server_close()
        saved = json.loads((self.tmp / "prop-comentarios.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["threads"], threads)
        log = (self.tmp / "prop-comentarios.log").read_text(encoding="utf-8")
        self.assertIn("threads=2 messages=3", log)

    def test_replies_endpoint_and_merge(self):
        page, srv, base = self._server()
        try:
            empty = json.loads(urllib.request.urlopen(f"{base}/api/replies?t={srv.token}").read())
            self.assertEqual(empty, {"replies": [], "resolve": []})
            data = {"replies": [{"threadId": "th-1", "text": "dale", "at": "2026-11-17T11:00:00Z"}], "resolve": ["th-2"]}
            (self.tmp / "prop-respuestas.json").write_text(json.dumps(data), encoding="utf-8")
            got = json.loads(urllib.request.urlopen(f"{base}/api/replies?t={srv.token}").read())
            self.assertEqual(got, data)
            with self.assertRaises(urllib.error.HTTPError) as cm:
                urllib.request.urlopen(f"{base}/api/replies?t=mal")
            self.assertEqual(cm.exception.code, 403)
        finally:
            srv.shutdown()
            srv.server_close()
        node = shutil.which("node")
        if not node:
            self.skipTest("node no disponible")
        text = page.read_text(encoding="utf-8")
        code = text.split("/*TH-START*/")[1].split("/*TH-END*/")[0]
        prog = code + """
const ths = [{id:'th-1', messages:[{by:'user',text:'q',at:'a'}], resolved:false}, {id:'th-2', messages:[{by:'user',text:'z',at:'b'}], resolved:false}];
const d = %s;
const c1 = applyReplies(ths, d), c2 = applyReplies(ths, d);
console.log(JSON.stringify({c1, c2, th1: ths[0], res2: ths[1].resolved, leg: legacyThreads('abc12345678', 'fila', [{id:'ic-9', field:'body', quote:'q', prefix:'', suffix:'', text:'t', at:'x'}])}));
""" % json.dumps(data)
        out = json.loads(subprocess.run([node, "-e", prog], capture_output=True, text=True, check=True).stdout)
        self.assertTrue(out["c1"])
        self.assertFalse(out["c2"])
        self.assertEqual([m["by"] for m in out["th1"]["messages"]], ["user", "claude"])
        self.assertTrue(out["th1"]["unread"])
        self.assertTrue(out["res2"])
        self.assertEqual([x["messages"][0]["text"] for x in out["leg"]], ["fila", "t"])

    def test_general_thread_results_look_and_read_at(self):
        data = json.loads(json.dumps(FIXTURE))
        data["look"] = [{"text": "Mirá esto", "nodeId": "a" * 32, "treeKey": "template"}]
        data["readAt"] = "2026-11-16T22:30:00Z"
        self.json.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        page, srv, base = self._server()
        text = page.read_text(encoding="utf-8")
        for needle in ("Notas para Claude", "Qué mirar", "readAt", "/api/results", "Antes", "Copiar notas", "Expandir todo"):
            self.assertIn(needle, text)
        general = {"id": "general", "nodeId": None, "messages": [{"by": "user", "text": "nota", "at": "t"}], "resolved": False}
        try:
            req = urllib.request.Request(f"{base}/api/comments?t={srv.token}", data=json.dumps({"threads": [general]}).encode(),
                                         headers={"Content-Type": "application/json"}, method="POST")
            urllib.request.urlopen(req).read()
            empty = json.loads(urllib.request.urlopen(f"{base}/api/results?t={srv.token}").read())
            self.assertEqual(empty, {"at": None, "items": []})
            res = {"at": "2026-11-17T13:40:00Z", "items": [{"treeKey": "template", "nodeId": "a" * 32, "ok": False, "why": "x", "url": "<NOTION_PAGE_URL>/" + "a" * 32}]}
            (self.tmp / "prop-aplicado.json").write_text(json.dumps(res), encoding="utf-8")
            got = json.loads(urllib.request.urlopen(f"{base}/api/results?t={srv.token}").read())
            self.assertEqual(got, res)
            with self.assertRaises(urllib.error.HTTPError) as cm:
                urllib.request.urlopen(f"{base}/api/results?t=mal")
            self.assertEqual(cm.exception.code, 403)
            ans = {"trees": [{"key": "template", "label": "T", "nodes": []}], "general": general}
            req = urllib.request.Request(f"{base}/api/answer?t={srv.token}", data=json.dumps(ans).encode(),
                                         headers={"Content-Type": "application/json"}, method="POST")
            urllib.request.urlopen(req).read()
        finally:
            srv.shutdown()
            srv.server_close()
        saved = json.loads((self.tmp / "prop-comentarios.json").read_text(encoding="utf-8"))
        self.assertIsNone(saved["threads"][0]["nodeId"])
        self.assertEqual(saved["threads"][0]["id"], "general")
        self.assertEqual(json.loads((self.tmp / "prop-resultado.json").read_text(encoding="utf-8"))["general"], general)

    def _meeting_page(self):
        mj = self.tmp / "meet.json"
        mj.write_text(json.dumps(MEETING, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(vt.main(["page", str(mj)]), 0)
        return self.tmp / "meet.html"

    def _post(self, base, tok, path, body):
        req = urllib.request.Request(f"{base}{path}?t={tok}", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        return json.loads(urllib.request.urlopen(req).read())

    def test_meeting_page_renders_sections(self):
        page = self._meeting_page()
        text = page.read_text(encoding="utf-8")
        data = vt.load_data(page)
        self.assertEqual(data, MEETING)
        for needle in ("ambiguities", "unreadSources", "renderAmbs", "renderExtras", "buildMsg", "numbering",
                       "assignT", "personOk", "answerBody", "noAccept", "Copiar", "Ambigüedades", "Mensajes", "Fuentes que no se pudieron leer"):
            self.assertIn(needle, text)
        self.assertIn("Ya trackeado", text)
        self.assertNotIn("</script>\"", text.split('id="data">')[1].split("</script>")[0])
        self.assertNotRegex(text, r"<(script|link)[^>]+(src|href)=[\"']https?:")

    def test_meeting_page_script_parses(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node no disponible")
        text = self._meeting_page().read_text(encoding="utf-8")
        code = text.split("<script>\n", 1)[1].rsplit("</script>", 1)[0]
        js = self.tmp / "page.js"
        js.write_text(code, encoding="utf-8")
        subprocess.run([node, "--check", str(js)], capture_output=True, text=True, check=True)

    def test_meeting_answer_has_ambiguities_and_messages(self):
        page = self._meeting_page()
        srv = vt.make_server(page)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        thread = {"id": "amb-amb-1", "nodeId": None, "ambId": "amb-1", "resolved": False,
                  "messages": [{"by": "user", "text": "el owner de TAIS", "at": "t1"}, {"by": "claude", "text": "ok", "at": "t2"}]}
        body = {
            "trees": [{"key": "crear", "label": "Crear", "numbering": False, "nodes": [
                {"id": "new-1", "title": "Confirmar sede", "number": None, "parentId": None, "order": 0,
                 "change": {"type": "new", "why": "x", "from": None, "accepted": True}, "comment": "", "inlineComments": [],
                 "propEdits": {"Assignee": {"from": "el owner de TAIS", "to": "el coordinador", "toId": "11111111-aaaa"}}}]}],
            "ambiguities": [{"id": "amb-1", "answer": "el owner de TAIS", "thread": thread}, {"id": "amb-2", "answer": "", "thread": None}],
            "messages": [{"id": "m1", "to": "el owner de TAIS", "channel": "DM Slack", "accepted": True, "text": "Texto editado"},
                         {"id": "m2", "to": "#gobernanza-equipo", "channel": "Canal", "accepted": False, "text": "Resumen de la weekly."}],
        }
        try:
            self.assertTrue(self._post(base, srv.token, "/api/answer", body)["ok"])
        finally:
            srv.shutdown()
            srv.server_close()
        res = json.loads((self.tmp / "meet-resultado.json").read_text(encoding="utf-8"))
        self.assertEqual(res["ambiguities"][0]["answer"], "el owner de TAIS")
        self.assertEqual(res["ambiguities"][0]["thread"]["messages"][1]["by"], "claude")
        self.assertEqual(res["messages"][0]["text"], "Texto editado")
        self.assertFalse(res["messages"][1]["accepted"])
        self.assertEqual(res["trees"][0]["nodes"][0]["propEdits"]["Assignee"]["to"], "el coordinador")
        self.assertIs(res["trees"][0]["numbering"], False)

    def test_template_answer_has_no_extra_keys(self):
        src = self.build()
        srv = vt.make_server(src)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            self._post(f"http://127.0.0.1:{srv.server_address[1]}", srv.token, "/api/answer",
                       {"trees": [{"key": "template", "label": "T", "nodes": []}]})
        finally:
            srv.shutdown()
            srv.server_close()
        res = json.loads((self.tmp / "prop-resultado.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(res), ["trees"])

    def test_meeting_comments_with_ambiguity_thread(self):
        page = self._meeting_page()
        srv = vt.make_server(page)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        th = {"id": "msg-m1", "nodeId": None, "msgId": "m1", "label": "Mensaje para el owner de TAIS", "resolved": False,
              "messages": [{"by": "user", "text": "¿Más corto?", "at": "t"}]}
        try:
            self.assertTrue(self._post(base, srv.token, "/api/comments", {"threads": [th]})["ok"])
        finally:
            srv.shutdown()
            srv.server_close()
        saved = json.loads((self.tmp / "meet-comentarios.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["threads"][0]["msgId"], "m1")

    def test_bad_meeting_input_rejected(self):
        for bad in ({"trees": [], "messages": [{"to": "x"}]}, {"trees": [], "ambiguities": "x"},
                    {"trees": [], "messages": [{"id": "a"}, {"id": "a"}]}, {"trees": [], "readonly": {}}):
            with self.assertRaises(ValueError):
                vt.build_page(bad)
        self.assertIn("Weekly", vt.build_page(MEETING, "meet"))

    def test_aplicado_messages_reach_results_endpoint(self):
        page = self._meeting_page()
        text = page.read_text(encoding="utf-8")
        for needle in ("RESM", "✓ enviado", "✗ no se envió"):
            self.assertIn(needle, text)
        srv = vt.make_server(page)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        try:
            res = {"at": "2026-11-19T15:00:00Z", "items": [],
                   "messages": [{"id": "m1", "ok": True, "url": "https://x.slack.com/archives/C1/p1"},
                                {"id": "m2", "ok": False, "why": "canal sin permiso"}]}
            (self.tmp / "meet-aplicado.json").write_text(json.dumps(res), encoding="utf-8")
            got = json.loads(urllib.request.urlopen(f"{base}/api/results?t={srv.token}").read())
            self.assertEqual(got, res)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_edit_labels_in_page(self):
        text = self._meeting_page().read_text(encoding="utf-8")
        for needle in ("tagText", "c.label", "'Cambia'", "(antes: "):
            self.assertIn(needle, text)
        node = shutil.which("node")
        if not node:
            self.skipTest("node no disponible")
        code = text.split("const TYPE = ", 1)[1].split("function pillClass", 1)[0]
        prog = ("const ORIG = {a: {proposedBody: 'x'}, b: {}};\nconst TYPE = " + code +
                "\nconsole.log(JSON.stringify([tagText({id:'a', change:{type:'edit'}}), tagText({id:'b', change:{type:'edit'}}),"
                " tagText({id:'b', change:{type:'edit', label:'Se cierra'}}), tagText({id:'b', change:{type:'new'}})]));")
        out = json.loads(subprocess.run([node, "-e", prog], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(out, ["Cambia el cuerpo", "Cambia", "Se cierra", "Nueva"])

    def test_change_label_survives_result_and_readonly_render(self):
        chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
        if not Path(chrome).exists():
            self.skipTest("Chrome no disponible")
        data = json.loads(json.dumps(MEETING))
        data["trees"][1]["nodes"][0]["change"] = {"type": "edit", "label": "Se cierra", "from": "Por hacer", "why": "x"}
        data["trees"][1]["nodes"][0].pop("proposedBody")
        mj = self.tmp / "lab.json"
        mj.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(vt.main(["page", str(mj)]), 0)
        page = self.tmp / "lab.html"
        text = page.read_text(encoding="utf-8")
        inj = ("<script>setTimeout(()=>{const o=document.createElement('pre');o.id='out';"
               "try{const f=flatten(state.trees[1]);const r=rebuild({trees:[f]})[0].nodes[0];"
               "o.textContent=JSON.stringify([f.nodes[0].change, tagText(r)]);}catch(e){o.textContent='ERR '+e;}"
               "document.body.append(o);},600);</script></body>")
        page.write_text(text.replace("</body>", inj), encoding="utf-8")
        out = subprocess.run([chrome, "--headless=new", "--disable-gpu", f"--user-data-dir={self.tmp}/chp",
                              "--virtual-time-budget=4000", "--dump-dom", f"file://{page}"],
                             capture_output=True, text=True, timeout=90).stdout
        m = re.search(r'<pre id="out">(.*?)</pre>', out, re.S)
        self.assertIsNotNone(m, "la página no escribió el resultado de la prueba")
        import html as _h
        change, tag = json.loads(_h.unescape(m.group(1)))
        self.assertEqual(change["label"], "Se cierra")
        self.assertEqual(change["from"], "Por hacer")
        self.assertEqual(tag, "Se cierra")

    def test_bad_body_rejected(self):
        src = self.build()
        srv = vt.make_server(src)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}/api/answer?t={srv.token}",
                                         data=b'{"x":1}', method="POST")
            with self.assertRaises(urllib.error.HTTPError) as cm:
                urllib.request.urlopen(req)
            self.assertEqual(cm.exception.code, 400)
            self.assertFalse((self.tmp / "prop-resultado.json").exists())
        finally:
            srv.shutdown()
            srv.server_close()

    # Pestaña «Tus tareas» (D135): la vista lanza compromisos.py serve como hijo y su «Listo» exige el resultado de SP.
    def _sp_setup(self):
        sp_page = self.tmp / "2026-12-16-weekly-cursos-tareas-sp.html"
        sp_page.write_text("<html>tareas</html>", encoding="utf-8")
        fake = self.tmp / "fake_compromisos.py"
        fake.write_text("import sys, time\nprint('Página abierta (sin abrir): http://127.0.0.1:9/?t=sp' + sys.argv[2][-8:], flush=True)\n"
                        "open(sys.argv[2] + '.args', 'w').write(' '.join(sys.argv[1:]))\ntime.sleep(30)\n", encoding="utf-8")
        mj = self.tmp / "2026-12-16-weekly-cursos-vista.json"
        mj.write_text(json.dumps(dict(MEETING, spTab={"page": sp_page.name, "label": "Tus tareas (SP)"}), ensure_ascii=False), encoding="utf-8")
        self.assertEqual(vt.main(["page", str(mj)]), 0)
        return mj.with_suffix(".html"), sp_page, fake

    def test_sp_tab_page_resolves_and_validates(self):
        page, sp_page, _ = self._sp_setup()
        data = vt.load_data(page)
        self.assertEqual(data["spTab"]["page"], str(sp_page.resolve()))
        text = page.read_text(encoding="utf-8")
        for needle in ("/api/sptab", "showSp", "needSp", 'id="sptab"'):
            self.assertIn(needle, text)
        bad = self.tmp / "bad.json"
        bad.write_text(json.dumps(dict(MEETING, spTab={"page": "otra.html"})), encoding="utf-8")
        self.assertEqual(vt.main(["page", str(bad)]), 1)
        bad.write_text(json.dumps(dict(MEETING, spTab={"page": "falta-tareas-sp.html"})), encoding="utf-8")
        self.assertEqual(vt.main(["page", str(bad)]), 1)

    def test_sp_tab_page_script_parses(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node no disponible")
        page, _, _ = self._sp_setup()
        code = page.read_text(encoding="utf-8").split("<script>\n", 1)[1].rsplit("</script>", 1)[0]
        js = self.tmp / "sp.js"
        js.write_text(code, encoding="utf-8")
        subprocess.run([node, "--check", str(js)], capture_output=True, text=True, check=True)

    def test_sp_tab_child_and_listo_waits_for_sp(self):
        page, sp_page, fake = self._sp_setup()
        old = vt.COMPROMISOS
        vt.COMPROMISOS = str(fake)
        srv = vt.make_server(page)
        vt.attach_sp(srv, vt.load_data(page))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base, t = f"http://127.0.0.1:{srv.server_address[1]}", srv.token
        try:
            st = {}
            for _ in range(50):
                st = json.loads(urllib.request.urlopen(f"{base}/api/sptab?t={t}").read())
                if st.get("url"):
                    break
                time.sleep(0.1)
            self.assertTrue(st["url"].startswith("http://127.0.0.1:9/?t=sp"), st)
            self.assertFalse(st["answered"])
            self.assertIn("serve", (sp_page.parent / (sp_page.name + ".args")).read_text())
            self.assertIn("--no-open", (sp_page.parent / (sp_page.name + ".args")).read_text())
            body = {"trees": [{"key": "crear", "label": "x", "nodes": []}]}
            with self.assertRaises(urllib.error.HTTPError) as cm:
                self._post(base, t, "/api/answer", body)
            self.assertEqual(cm.exception.code, 409)
            self.assertTrue(json.loads(cm.exception.read())["needSp"])
            self.assertFalse((self.tmp / (page.stem + "-resultado.json")).exists())
            (self.tmp / (sp_page.stem + "-resultado.json")).write_text('{"ok": true, "results": []}', encoding="utf-8")
            self.assertTrue(json.loads(urllib.request.urlopen(f"{base}/api/sptab?t={t}").read())["answered"])
            self.assertTrue(self._post(base, t, "/api/answer", body)["ok"])
            self.assertTrue((self.tmp / (page.stem + "-resultado.json")).is_file())
        finally:
            vt.COMPROMISOS = old
            srv.shutdown()
            srv.server_close()
            proc = srv.sp.proc
            srv.sp.stop()
        self.assertIsNotNone(proc.poll())

    def test_page_without_sp_tab_has_no_endpoint(self):
        srv = vt.make_server(self.build())
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with self.assertRaises(urllib.error.HTTPError) as cm:
                urllib.request.urlopen(f"http://127.0.0.1:{srv.server_address[1]}/api/sptab?t={srv.token}")
            self.assertEqual(cm.exception.code, 404)
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()

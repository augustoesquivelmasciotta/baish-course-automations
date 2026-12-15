#!/usr/bin/env python3
"""Vista tipo Notion para revisar tareas que se van a cargar en Notion.

La usan `sincronizar-template-curso` (estructura del template), las skills post-weekly
(tareas de la reunión, mensajes de seguimiento y ambigüedades en una sola página) y el gate de
`nueva-edicion-curso` (D116, desde la capa privada `CLAUDE.local.md`).

  vista_template.py page <propuestas.json>          escribe <stem>.html junto al JSON
  vista_template.py serve <stem>.html [--detach] [--timeout S] [--no-open]

`serve` abre la página en una pestaña de Orca (o Chrome) con un servidor local con token.
Al tocar «Listo» la página manda POST /api/answer y el servidor escribe
<stem>-resultado.json y <stem>-status.json y termina. Si <stem>-resultado.json ya existe,
la página lo muestra de solo lectura y no acepta otra respuesta: una respuesta por página. Una
segunda vuelta es una página nueva solo con lo que quedó abierto (<fecha>-<slug>-r2-vista.json,
-r3-vista...), con su propio resultado. <stem>-aplicado.json ({at, items, messages?}) marca ✓/✗ en
las tareas y en los mensajes.

La primera línea de stdout es «Página abierta (<modo>): <url>».
Entrada: {title, info[], look[], readAt, trees:[{key,label,editable,numbering?,schema,nodes}],
ambiguities?:[{id,letter,text,assumed,affects[]}], messages?:[{id,to,channel,text,why?,accepted?,noAccept?}],
readonly?:[{label,items[]}], unreadSources?:[text], crumb?}. Todo lo que no es `trees` es opcional.
Un nodo con change.accepted:false arranca rechazado; un mensaje con accepted:false, también.
Ids de hilo para -respuestas.json: 'amb-<id>' (ambigüedad) y 'msg-<id>' (mensaje).
Resultado: {trees, general?, ambiguities?, messages?}; las dos últimas claves solo si la entrada las tenía.

Pestaña «Tus tareas» (gate de post-weekly, D135): con `spTab: {page, label?}` en la entrada (`page` es la
página `<...>-tareas-sp.html` que ya armó `compromisos.py page`, de Planificación), la vista suma una pestaña
más que muestra esa página en un iframe: `serve` lanza `compromisos.py serve <page> --no-open` como proceso
hijo (sin tocar compromisos.py) y la página lo pide con GET /api/sptab ({url, answered, error}). Esa pestaña
crea en SP con su propio «Crear» / «No crear nada» y escribe su `<...>-tareas-sp-resultado.json`, como
siempre. «Listo» de la vista exige que ese resultado ya exista (si no, 409 con needSp y la página lleva a la
pestaña): así el `<stem>-resultado.json` de la vista, que es la señal del chip, llega solo con las dos
pestañas respondidas. COMPROMISOS_PY cambia la ruta de compromisos.py (para las pruebas).
Solo biblioteca estándar; la página no carga nada externo.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import secrets
import subprocess
import sys
import threading
import time
import zlib
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

OPEN_BIN = os.environ.get("VISTA_OPEN_BIN") or "/usr/bin/open"
SLACK_RE = re.compile(r"^slack://channel\?team=[A-Z0-9]+&id=[A-Z0-9]+(&message=[0-9]+\.[0-9]+)?$")
DATA_RE = re.compile(r'<script type="application/json" id="data">(.*?)</script>', re.S)
COMPROMISOS = os.environ.get("COMPROMISOS_PY") or str(Path.home() / "<PLANNING_REPO>/scripts/compromisos.py")
SP_SUFFIX = "-tareas-sp"
READY_RE = re.compile(r"^P[aá]gina abierta \([^)]*\): (\S+)")

PAGE = r"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
:root {
  --bg: #ffffff; --text: #37352f; --muted: rgba(55,53,47,0.65); --faint: rgba(55,53,47,0.4);
  --line: rgba(55,53,47,0.09); --hover: rgba(55,53,47,0.04); --callout: #f1f1ef;
  --blue: #2383e2; --blue-hl: rgba(35,131,226,0.14); --seg: rgba(55,53,47,0.08); --segsel: #ffffff;
  --pop: #ffffff; --popsh: rgba(15,15,15,0.05) 0 0 0 1px, rgba(15,15,15,0.1) 0 3px 6px, rgba(15,15,15,0.2) 0 9px 24px;
  --input: rgba(242,241,238,0.6);
  --s-ns: rgba(227,226,224,0.5); --d-ns: #91918e; --s-ip: #d3e5ef; --d-ip: #2383e2; --s-dn: #dbeddb; --d-dn: #448361;
  --s-pu: #e8deee; --d-pu: #9065b0; --s-or: #fadec9; --d-or: #d9730d; --s-rd: #ffe2dd; --d-rd: #df5452;
  --t-new-bg: #dbeddb; --t-new: #1c3829; --t-ren-bg: #d3e5ef; --t-ren: #183347; --t-arc-bg: #ffe2dd; --t-arc: #5d1715;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #191919; --text: #d4d4d4; --muted: rgba(255,255,255,0.54); --faint: rgba(255,255,255,0.3);
    --line: rgba(255,255,255,0.094); --hover: rgba(255,255,255,0.055); --callout: #252525;
    --seg: rgba(255,255,255,0.09); --segsel: #3f3f3f; --pop: #252525;
    --popsh: rgba(15,15,15,0.2) 0 0 0 1px, rgba(15,15,15,0.4) 0 3px 6px, rgba(15,15,15,0.5) 0 9px 24px;
    --input: rgba(255,255,255,0.06);
    --s-ns: rgba(71,76,80,0.7); --s-ip: #28456c; --s-dn: #2b593f; --s-pu: #492f64; --s-or: #5c3b23; --s-rd: #5d2b2b;
    --t-new-bg: #2b593f; --t-new: #e1f1e4; --t-ren-bg: #28456c; --t-ren: #dbeaf8; --t-arc-bg: #5d2b2b; --t-arc: #ffe4df;
  }
}
* { box-sizing: border-box; }
html, body { margin: 0; }
body { background: var(--bg); color: var(--text); font: 14px/1.5 ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI Variable Display", "Segoe UI", Helvetica, "Apple Color Emoji", Arial, sans-serif; -webkit-font-smoothing: antialiased; }
button { font: inherit; color: inherit; cursor: pointer; border: 0; background: transparent; padding: 0; }
.crumb { height: 45px; display: flex; align-items: center; padding: 0 12px; font-size: 14px; color: var(--muted); gap: 6px; white-space: nowrap; overflow: hidden; }
.crumb span.cur { color: var(--text); overflow: hidden; text-overflow: ellipsis; }
.page { max-width: 900px; margin: 0 auto; padding: 0 96px 160px; }
h1 { font-size: 40px; line-height: 1.2; font-weight: 700; margin: 48px 0 12px; letter-spacing: -.01em; }
.callout { display: flex; gap: 10px; background: var(--callout); border-radius: 4px; padding: 16px 16px 16px 14px; font-size: 16px; line-height: 1.5; margin: 4px 0 20px; }
.callout .em { font-size: 20px; line-height: 1.4; }
.callout p { margin: 0 0 4px; } .callout p:last-child { margin: 0; }
.tabsrow { display: flex; align-items: center; border-bottom: 1px solid var(--line); gap: 2px; min-height: 40px; position: sticky; top: 0; background: var(--bg); z-index: 4; }
.tabs { display: flex; gap: 2px; overflow-x: auto; flex: 1; align-self: stretch; }
.tab { display: flex; align-items: center; gap: 6px; padding: 0 8px; margin: 4px 0; border-bottom: 2px solid transparent; border-radius: 4px 4px 0 0; color: var(--muted); font-size: 14px; font-weight: 500; white-space: nowrap; margin-bottom: -1px; }
.tab:hover { background: var(--hover); }
.tab.active { color: var(--text); border-bottom-color: var(--text); border-radius: 0; }
.tab svg { width: 16px; height: 16px; fill: currentColor; flex: none; }
.tools { display: flex; align-items: center; gap: 2px; padding-left: 8px; }
.tool { width: 28px; height: 28px; border-radius: 4px; display: flex; align-items: center; justify-content: center; color: var(--muted); }
.tool:hover { background: var(--hover); }
.tool svg { width: 16px; height: 16px; fill: none; stroke: currentColor; stroke-width: 1.6; stroke-linecap: round; stroke-linejoin: round; }
.discard { color: var(--faint); font-size: 12px; margin-left: 8px; text-decoration: none; white-space: nowrap; }
.discard:hover { color: var(--muted); text-decoration: underline; }
.go { background: var(--blue); color: #fff; height: 28px; padding: 0 12px; border-radius: 6px; font-size: 14px; font-weight: 500; margin-left: 8px; }
.go:hover { background: #0077d4; } .go:disabled { opacity: .5; cursor: default; }
.hint { font-size: 12px; color: var(--faint); margin: 8px 0 4px; }
.note { color: var(--muted); font-size: 14px; padding: 8px 0 0; }
.tree { padding-bottom: 8px; }
.node { position: relative; }
.row { display: flex; align-items: center; gap: 6px; min-height: 34px; padding: 2px 6px 2px calc(24px + var(--d, 0) * 24px); border-bottom: 1px solid var(--line); position: relative; }
.row:hover { background: var(--hover); }
.row.dragging { opacity: .4; }
.handle { position: absolute; left: calc(var(--d, 0) * 24px); width: 20px; height: 24px; display: flex; align-items: center; justify-content: center; color: var(--faint); font-size: 13px; letter-spacing: -3px; cursor: grab; opacity: 0; user-select: none; border-radius: 3px; }
.handle:hover { background: var(--hover); }
.row:hover .handle { opacity: 1; }
.row.d-before::before, .row.d-after::after { content: ""; position: absolute; left: calc(24px + var(--d, 0) * 24px); right: 0; height: 2px; background: var(--blue); z-index: 2; }
.row.d-before::before { top: -1px; } .row.d-after::after { bottom: -1px; }
.row.d-into { background: var(--blue-hl); }
.arrow { width: 20px; height: 20px; flex: none; display: flex; align-items: center; justify-content: center; color: var(--faint); cursor: pointer; border-radius: 3px; user-select: none; }
.arrow:hover { background: var(--hover); }
.arrow svg { width: 10px; height: 10px; fill: currentColor; transition: transform .1s; }
.arrow.open svg { transform: rotate(90deg); }
.arrow.leaf { visibility: hidden; }
.icon { flex: none; width: 18px; height: 18px; color: var(--faint); display: flex; }
.icon svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 1.3; stroke-linecap: round; stroke-linejoin: round; }
.num { color: var(--muted); flex: none; font-variant-numeric: tabular-nums; }
.old { color: var(--faint); text-decoration: line-through; flex: none; font-size: 12px; font-variant-numeric: tabular-nums; }
.title { min-width: 0; overflow-wrap: anywhere; border-radius: 3px; padding: 0 2px; outline: none; font-weight: 400; }
.row.top .title { font-weight: 500; }
.title[contenteditable="true"] { box-shadow: 0 0 0 2px rgba(35,131,226,.57); background: var(--bg); }
.row.rejected-new .title, .row.rejected-new .num { text-decoration: line-through; opacity: .5; }
.row.c-new { background: rgba(68,131,97,0.13); box-shadow: inset 3px 0 0 #448361; }
.row.c-archive { background: rgba(212,76,71,0.11); box-shadow: inset 3px 0 0 #d44c47; }
.row.c-archive .title { text-decoration: line-through; opacity: .6; }
.row.c-edit { background: rgba(35,131,226,0.10); box-shadow: inset 3px 0 0 #2383e2; }
.row.c-rename { background: rgba(35,131,226,0.10); box-shadow: inset 3px 0 0 #2383e2; }
.row.c-num { background: rgba(203,145,47,0.12); box-shadow: inset 3px 0 0 #cb912f; }
.row.c-new:hover, .row.c-archive:hover, .row.c-rename:hover, .row.c-edit:hover, .row.c-num:hover { filter: brightness(0.97); }
.spacer { flex: 1; }
.pill { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; line-height: 20px; height: 20px; padding: 0 8px 0 6px; border-radius: 10px; white-space: nowrap; flex: none; background: var(--s-ns); color: var(--text); }
.pill i { width: 8px; height: 8px; border-radius: 50%; background: var(--d-ns); }
.pill.ip { background: var(--s-ip); } .pill.ip i { background: var(--d-ip); }
.pill.dn { background: var(--s-dn); } .pill.dn i { background: var(--d-dn); }
.pill.pu { background: var(--s-pu); } .pill.pu i { background: var(--d-pu); }
.pill.or { background: var(--s-or); } .pill.or i { background: var(--d-or); }
.pill.rd { background: var(--s-rd); } .pill.rd i { background: var(--d-rd); }
.tag { font-size: 12px; line-height: 20px; height: 20px; padding: 0 6px; border-radius: 3px; white-space: nowrap; flex: none; cursor: help; }
.tag.new { background: var(--t-new-bg); color: var(--t-new); }
.tag.rename, .tag.edit { background: var(--t-ren-bg); color: var(--t-ren); }
.tag.bedit { background: #fdecc8; color: #402c1b; }
@media (prefers-color-scheme: dark) { .tag.bedit { background: #56452f; color: #fbe9c4; } }
.tag.archive { background: var(--t-arc-bg); color: var(--t-arc); }
.acc { display: inline-flex; background: var(--seg); border-radius: 5px; padding: 2px; flex: none; }
.acc button { font-size: 12px; line-height: 18px; padding: 0 8px; border-radius: 4px; color: var(--muted); }
.acc button.on { background: var(--segsel); color: var(--text); box-shadow: rgba(15,15,15,0.1) 0 0 0 1px, rgba(15,15,15,0.1) 0 1px 2px; }
.acc button:disabled { cursor: default; }
.cm { width: 24px; height: 24px; border-radius: 4px; display: flex; align-items: center; justify-content: center; color: var(--muted); opacity: 0; flex: none; }
.cm svg { width: 16px; height: 16px; fill: none; stroke: currentColor; stroke-width: 1.5; stroke-linejoin: round; }
.cm.has { opacity: 1; color: var(--blue); } .cm.has svg { fill: var(--blue-hl); }
.row:hover .cm { opacity: 1; } .cm:hover { background: var(--hover); }
.pop { position: absolute; left: calc(60px + var(--d, 0) * 24px); right: 12px; max-width: 420px; z-index: 6; background: var(--pop); border-radius: 6px; box-shadow: var(--popsh); padding: 8px; margin-top: 2px; }
.pop textarea { width: 100%; font: inherit; font-size: 14px; color: var(--text); background: var(--input); border: 0; border-radius: 4px; padding: 6px 8px; resize: vertical; min-height: 56px; outline: none; box-shadow: inset 0 0 0 1px var(--line); }
.pop textarea:focus { box-shadow: inset 0 0 0 2px rgba(35,131,226,.57); }
.pop .cro { white-space: pre-wrap; font-size: 14px; }
.cm .cn { font-size: 11px; margin-left: 2px; }
.cm.has { width: auto; padding: 0 5px; }
mark.ic { background: rgba(255,212,0,0.14); border-bottom: 2px solid rgba(255,212,0,0.8); color: inherit; cursor: pointer; }
@media (prefers-color-scheme: dark) { mark.ic { background: rgba(255,212,0,0.12); border-bottom-color: rgba(255,212,0,0.6); } }
.cmtbtn { position: fixed; z-index: 40; display: flex; gap: 6px; align-items: center; background: var(--pop); color: var(--text); border-radius: 6px; box-shadow: var(--popsh); padding: 4px 10px; font-size: 13px; font-weight: 500; }
.cmtbtn svg { width: 15px; height: 15px; fill: none; stroke: currentColor; stroke-width: 1.5; stroke-linejoin: round; }
.icpop { position: fixed; z-index: 41; width: 300px; max-width: calc(100vw - 16px); background: var(--pop); color: var(--text); border-radius: 6px; box-shadow: var(--popsh); padding: 10px; font-size: 14px; }
.icpop textarea { width: 100%; font: inherit; color: var(--text); background: var(--input); border: 0; border-radius: 4px; padding: 6px 8px; resize: vertical; min-height: 56px; outline: none; box-shadow: inset 0 0 0 1px var(--line); }
.icpop textarea:focus { box-shadow: inset 0 0 0 2px rgba(35,131,226,.57); }
.icq { color: var(--muted); font-style: italic; font-size: 13px; border-left: 2px solid var(--line); padding-left: 8px; margin-bottom: 8px; overflow-wrap: anywhere; }
.ict { white-space: pre-wrap; margin-bottom: 8px; overflow-wrap: anywhere; }
.icb { display: flex; gap: 6px; justify-content: flex-end; margin-top: 8px; }
.icbtn { font-size: 12px; padding: 2px 8px; border-radius: 4px; color: var(--muted); }
.icbtn:hover { background: var(--hover); }
.icbtn.main { background: var(--blue); color: #fff; }
.csec { margin-top: 40px; border-top: 1px solid var(--line); padding-top: 14px; }
.csec h3 { margin: 0 0 8px; font-size: 14px; font-weight: 500; color: var(--muted); }
.cit { padding: 8px 0; }
.sinubicar { margin-left: 8px; font-style: normal; font-size: 11px; padding: 0 6px; border-radius: 3px; background: var(--s-or); color: var(--text); }
.pill.pc-gray { background: var(--s-ns); } .pill.pc-gray i { background: var(--d-ns); }
.pill.pc-blue { background: var(--s-ip); } .pill.pc-blue i { background: var(--d-ip); }
.pill.pc-green { background: var(--s-dn); } .pill.pc-green i { background: var(--d-dn); }
.pill.pc-purple { background: var(--s-pu); } .pill.pc-purple i { background: var(--d-pu); }
.pill.pc-orange { background: var(--s-or); } .pill.pc-orange i { background: var(--d-or); }
.pill.pc-red { background: var(--s-rd); } .pill.pc-red i { background: var(--d-rd); }
.pill.pc-yellow { background: #fdecc8; } .pill.pc-yellow i { background: #dfab01; }
.pill.pc-brown { background: #e9e5e3; } .pill.pc-brown i { background: #9f6b53; }
.pill.pc-pink { background: #f5e0e9; } .pill.pc-pink i { background: #c14c8a; }
.tg-gray { background: #e3e2e0; } .tg-purple { background: #e8deee; } .tg-pink { background: #f5e0e9; }
@media (prefers-color-scheme: dark) {
  .tg-gray { background: #454b4e; } .tg-purple { background: #492f64; } .tg-pink { background: #69314c; }
  .pill.pc-yellow { background: #56452f; } .pill.pc-brown { background: #603b2c; } .pill.pc-pink { background: #69314c; }
}
.pvwrap { flex: 1; min-width: 0; }
.pv.ed { cursor: pointer; border-radius: 4px; padding: 0 4px; margin-left: -4px; }
.pv.ed:hover { background: var(--hover); }
.vacio { color: var(--faint); }
.rmx { margin-left: 4px; color: var(--muted); cursor: pointer; }
.rmx:hover { color: var(--text); }
.prop.chg { background: rgba(255,212,0,0.12); border-radius: 4px; }
.pold { font-size: 12px; color: var(--faint); text-decoration: line-through; padding: 0 0 4px; overflow-wrap: anywhere; }
.prst { color: var(--muted); font-size: 15px; padding: 0 6px; height: 26px; border-radius: 4px; flex: none; }
.prst:hover { background: var(--hover); color: var(--text); }
.ptxt { width: 100%; font: inherit; color: var(--text); background: var(--input); border: 0; border-radius: 4px; padding: 4px 6px; resize: vertical; outline: none; box-shadow: inset 0 0 0 2px rgba(35,131,226,.57); }
.pmenu { position: fixed; z-index: 42; width: 260px; max-width: calc(100vw - 16px); background: var(--pop); color: var(--text); border-radius: 6px; box-shadow: var(--popsh); padding: 6px; font-size: 14px; }
.pmenu > input { width: 100%; font: inherit; color: var(--text); background: var(--input); border: 0; border-radius: 4px; padding: 5px 8px; outline: none; box-shadow: inset 0 0 0 1px var(--line); margin-bottom: 6px; }
.mlist { max-height: 260px; overflow-y: auto; }
.mopt { display: flex; align-items: center; justify-content: space-between; padding: 4px 6px; border-radius: 4px; cursor: pointer; }
.mopt:hover { background: var(--hover); }
.mopt.clr { color: var(--muted); }
.mopt .tick { color: var(--text); }
.pdate .drow { display: flex; align-items: center; justify-content: space-between; padding: 4px 6px; gap: 10px; color: var(--muted); }
.pdate input[type=date] { font: inherit; color: var(--text); background: var(--input); border: 0; border-radius: 4px; padding: 3px 6px; box-shadow: inset 0 0 0 1px var(--line); color-scheme: light dark; }
.pdate > .icbtn { margin: 4px 0 0 6px; }
.ptt.ed { cursor: text; border-radius: 4px; }
.ptt.ed:hover { background: var(--hover); }
.ptt[contenteditable="true"] { outline: none; box-shadow: 0 0 0 2px rgba(35,131,226,.57); background: var(--bg); }
.btool { display: flex; align-items: center; gap: 6px; margin: 0 0 8px; }
.btool .sp { flex: 1; }
.bnote { font-size: 12px; color: var(--muted); padding: 0 6px; border-radius: 3px; background: var(--t-ren-bg); }
.bnote.bed { background: #fdecc8; color: #402c1b; }
.blabel { font-size: 12px; color: var(--faint); margin: 8px 0 4px; }
.bmono { width: 100%; min-height: 220px; font: 13px/1.5 SFMono-Regular, Menlo, Consolas, monospace; color: var(--text); background: var(--input); border: 0; border-radius: 4px; padding: 10px 12px; resize: vertical; outline: none; box-shadow: inset 0 0 0 1px var(--line); white-space: pre; tab-size: 2; }
.bmono:focus { box-shadow: inset 0 0 0 2px rgba(35,131,226,.57); }
.bprev { border-top: 1px solid var(--line); padding-top: 8px; }
.dchunk.del { background: rgba(212,76,71,0.12); box-shadow: inset 3px 0 0 #d44c47; color: var(--muted); border-radius: 3px; margin: 2px 0; }
.dchunk.del * { text-decoration: line-through; }
.dchunk.add { background: rgba(68,131,97,0.14); box-shadow: inset 3px 0 0 #448361; border-radius: 3px; margin: 2px 0; }
.sendc { background: var(--seg); color: var(--text); height: 28px; padding: 0 12px; border-radius: 6px; font-size: 14px; font-weight: 500; margin-left: 8px; white-space: nowrap; }
.sendc:hover { background: rgba(55,53,47,0.14); }
.toast.flash { z-index: 60; }
.cm.unread { opacity: 1; background: var(--blue); color: #fff; }
.cm.unread svg { fill: none; }
.udot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: var(--blue); margin-left: 6px; }
mark.ic.unread::after { content: ''; display: inline-block; width: 6px; height: 6px; border-radius: 50%; background: var(--blue); margin-left: 2px; vertical-align: super; }
mark.ic.resolved { background: transparent; border-bottom: 2px dashed var(--faint); opacity: .7; }
.icpop.thread { width: 320px; max-height: 70vh; overflow-y: auto; }
.resbanner { font-size: 12px; color: var(--muted); margin-bottom: 6px; }
.msg { margin-bottom: 8px; }
.mh { display: flex; align-items: center; gap: 6px; font-size: 12px; color: var(--muted); margin-bottom: 2px; }
.mh b { color: var(--text); font-weight: 600; }
.av2 { width: 18px; height: 18px; border-radius: 50%; background: var(--s-ns); display: inline-flex; align-items: center; justify-content: center; font-size: 10px; color: var(--text); }
.msg.claude .av2 { background: var(--s-pu); }
.cit { cursor: pointer; border-radius: 4px; padding: 8px 6px; }
.cit:hover { background: var(--hover); }
.cit.resolved { opacity: .55; }
.cnt { font-size: 12px; color: var(--faint); }
.toast { position: fixed; left: 50%; bottom: 32px; transform: translateX(-50%); background: #2f2f2f; color: #fff; padding: 10px 18px; border-radius: 6px; font-size: 14px; box-shadow: rgba(15,15,15,0.2) 0 9px 24px; z-index: 20; }
.empty { color: var(--faint); padding: 16px 0; }
.row { cursor: pointer; }
.tg-grey { background: #e3e2e0; } .tg-blue { background: #d3e5ef; } .tg-orange { background: #fadec9; }
.tg-green { background: #dbeddb; } .tg-brown { background: #eee0da; } .tg-red { background: #ffe2dd; } .tg-yellow { background: #fdecc8; }
@media (prefers-color-scheme: dark) {
  .tg-grey { background: #454b4e; } .tg-blue { background: #28456c; } .tg-orange { background: #5c3b23; }
  .tg-green { background: #2b593f; } .tg-brown { background: #603b2c; } .tg-red { background: #5d2b2b; } .tg-yellow { background: #56452f; }
}
.vtag { display: inline-block; font-size: 14px; line-height: 20px; padding: 0 6px; border-radius: 3px; margin: 0 6px 4px 0; color: var(--text); }
.peekbg { position: fixed; inset: 0; z-index: 30; }
.peek { position: fixed; top: 0; right: 0; bottom: 0; width: 45vw; min-width: 420px; z-index: 31; background: var(--bg); box-shadow: rgba(15,15,15,0.1) 0 0 0 1px, rgba(15,15,15,0.2) 0 3px 6px, rgba(15,15,15,0.3) 0 9px 24px; overflow-y: auto; transform: translateX(100%); transition: transform .18s ease-out; }
.peek.in { transform: none; }
.pbar { position: sticky; top: 0; z-index: 2; display: flex; align-items: center; gap: 8px; height: 44px; padding: 0 10px; background: var(--bg); border-bottom: 1px solid var(--line); }
.pbar a { color: var(--muted); text-decoration: none; font-size: 14px; padding: 2px 8px; border-radius: 4px; }
.pbar a:hover, .pbar button:hover { background: var(--hover); }
.pbar .sp { flex: 1; }
.pclose { width: 28px; height: 28px; border-radius: 4px; color: var(--muted); font-size: 16px; }
.pbody { padding: 24px 48px 80px; }
.ptitle { display: flex; gap: 10px; align-items: flex-start; margin: 8px 0 18px; }
.ptitle .picon { width: 40px; height: 40px; flex: none; color: var(--faint); margin-top: 6px; }
.ptitle .picon svg { width: 40px; height: 40px; fill: none; stroke: currentColor; stroke-width: 1; stroke-linejoin: round; stroke-linecap: round; }
.ptitle h2 { margin: 0; font-size: 36px; line-height: 1.2; font-weight: 700; overflow-wrap: anywhere; }
.ptitle h2 .pn { color: var(--faint); font-weight: 600; margin-right: 8px; }
.props { display: flex; flex-direction: column; gap: 2px; margin-bottom: 18px; }
.prop { display: flex; gap: 8px; min-height: 34px; align-items: flex-start; padding: 4px 0; }
.pk { width: 160px; flex: none; display: flex; gap: 8px; align-items: center; color: var(--muted); font-size: 14px; height: 26px; }
.pk svg { width: 16px; height: 16px; fill: none; stroke: currentColor; stroke-width: 1.4; stroke-linecap: round; stroke-linejoin: round; flex: none; }
.pv { flex: 1; min-width: 0; font-size: 14px; line-height: 26px; overflow-wrap: anywhere; }
.pv.pre { white-space: pre-wrap; line-height: 1.5; padding-top: 2px; }
.av { display: inline-flex; align-items: center; justify-content: center; width: 20px; height: 20px; border-radius: 50%; background: var(--s-ns); font-size: 11px; margin-right: 6px; vertical-align: middle; }
.phr { border: 0; border-top: 1px solid var(--line); margin: 0 0 18px; }
.mdb { font-size: 16px; line-height: 1.5; }
.mdb p { margin: 0; padding: 3px 2px 3px 6px; min-height: 30px; }
.mdb p.e { min-height: 30px; }
.mdb h1, .mdb h2, .mdb h3 { font-weight: 600; margin: 0; padding: 3px 2px 3px 6px; }
.mdb h1 { font-size: 1.875em; line-height: 1.3; margin-top: 2em; margin-bottom: 1px; }
.mdb h2 { font-size: 1.5em; line-height: 1.3; margin-top: 1.4em; margin-bottom: 1px; }
.mdb h3 { font-size: 1.25em; line-height: 1.3; margin-top: 1em; margin-bottom: 1px; }
.mdb > h1:first-child, .mdb > h2:first-child, .mdb > h3:first-child { margin-top: 0; }
.mdb .nr { display: flex; padding: 3px 2px; }
.mdb summary.nr { list-style: none; cursor: pointer; }
.mdb summary.nr::-webkit-details-marker { display: none; }
.mdb .mk { width: 35px; flex: none; text-align: center; user-select: none; }
.mdb .mk.td { display: flex; align-items: flex-start; justify-content: flex-start; padding: 4px 9px 0 10px; width: 35px; text-align: left; }
.mdb .mk.num { color: inherit; }
.mdb .mk.bl { display: flex; align-items: flex-start; justify-content: center; padding-top: 9px; }
.mdb .bd0 { width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
.mdb .bd1 { width: 6px; height: 6px; border-radius: 50%; border: 1.3px solid currentColor; }
.mdb .bd2 { width: 5px; height: 5px; background: currentColor; margin-top: 1px; }
.mdb .nt { flex: 1; min-width: 0; overflow-wrap: anywhere; white-space: pre-wrap; }
.mdb .kids { margin-left: 32px; }
.mdb .cb { width: 16px; height: 16px; flex: none; box-sizing: border-box; border: 1.5px solid var(--text); border-radius: 2px; display: flex; align-items: center; justify-content: center; }
.mdb .cb svg { width: 14px; height: 14px; fill: none; stroke: #fff; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
.mdb .cb.on { background: var(--blue); border-color: var(--blue); }
.mdb .nt.done { text-decoration: line-through; color: var(--muted); }
.mdb .tri { display: flex; align-items: flex-start; justify-content: center; padding-top: 5px; color: var(--muted); }
.mdb .tri svg { width: 14px; height: 14px; fill: currentColor; transition: transform .1s; }
.mdb details[open] > summary .tri svg { transform: rotate(90deg); }
.mdb summary:hover .tri { background: var(--hover); border-radius: 3px; }
.mdb .qb { padding: 8px 2px 8px 8px; }
.mdb .qt { border-left: 3px solid currentColor; padding-left: 14px; }
.mdb .qt p { padding-left: 7px; }
.mdb .cob { background: var(--callout); border-radius: 4px; padding: 12px 14px; margin: 4px 0; }
.mdb pre.code { background: #f7f6f3; border-radius: 4px; padding: 34px 16px 32px 32px; overflow-x: auto; font: 85%/1.5 SFMono-Regular, Menlo, Consolas, "PT Mono", "Liberation Mono", Courier, monospace; margin: 4px 0; white-space: pre; tab-size: 2; }
@media (prefers-color-scheme: dark) { .mdb pre.code { background: #2f2f2f; } }
.mdb code { background: rgba(135,131,120,0.15); color: #eb5757; border-radius: 4px; padding: .2em .4em; font: 85% SFMono-Regular, Menlo, Consolas, "PT Mono", "Liberation Mono", Courier, monospace; }
.mdb a { color: inherit; text-decoration: underline; text-decoration-color: var(--faint); }
.mdb a.mn { text-decoration: none; border-bottom: .05em solid var(--faint); font-weight: 500; }
.mdb a.mn .mi { color: var(--faint); margin-right: 3px; font-size: .85em; }
.mdb .imgb { padding: 4px 2px; }
.mdb .img { display: flex; align-items: center; justify-content: center; gap: 8px; min-height: 120px; background: var(--callout); border-radius: 4px; color: var(--muted); font-size: 14px; }
.mdb .img svg { width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 1.2; stroke-linejoin: round; }
.mdb .cap { color: var(--muted); font-size: 14px; padding: 6px 2px 0; }
.mdb hr { border: 0; border-top: 1px solid var(--line); margin: 10px 0; }
.nobody { color: var(--faint); font-size: 14px; }
@media (max-width: 720px) {
  .peek { width: 100vw; min-width: 0; }
  .pbody { padding: 16px 16px 80px; }
  .ptitle h2 { font-size: 28px; }
  .pk { width: 110px; }
}
@media (max-width: 720px) {
  .page { padding: 0 16px 120px; }
  h1 { font-size: 30px; margin-top: 24px; }
  .callout { font-size: 15px; }
  .row { flex-wrap: wrap; padding-left: calc(20px + var(--d, 0) * 16px); }
  .handle { left: calc(var(--d, 0) * 16px); width: 16px; }
  .row.d-before::before, .row.d-after::after { left: calc(20px + var(--d, 0) * 16px); }
  .pop { left: 16px; right: 16px; }
  .spacer { display: none; }
  .tool { display: none; }
}

:root { --side: #f7f7f5; }
@media (prefers-color-scheme: dark) { :root { --side: #202020; } }
.app { display: flex; align-items: flex-start; }
.main { flex: 1; min-width: 0; }
.side { width: 240px; flex: none; position: sticky; top: 0; height: 100vh; overflow-y: auto; background: var(--side); box-shadow: inset -1px 0 0 var(--line); padding: 8px 6px; }
.app.noside .side { display: none; }
.shead { display: flex; align-items: center; height: 34px; padding: 0 6px; font-weight: 600; color: var(--muted); }
.shead .sp { flex: 1; }
.sitem { display: flex; align-items: center; gap: 8px; width: 100%; text-align: left; padding: 4px 8px; border-radius: 4px; color: var(--muted); font-size: 14px; min-height: 28px; }
.sitem:hover { background: var(--hover); }
.sitem.active { background: rgba(55,53,47,0.08); color: var(--text); font-weight: 500; }
.sitem svg { width: 16px; height: 16px; fill: currentColor; flex: none; }
.slab { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.scnt { font-size: 11px; color: var(--faint); white-space: nowrap; }
.sres { font-size: 11px; white-space: nowrap; }
.sdot { width: 7px; height: 7px; border-radius: 50%; flex: none; background: #cb912f; }
.sdot.unread { background: var(--blue); }
#sopen { display: none; }
.app.noside #sopen { display: flex; }
.tabs { display: none; }
.app.noside .tabs { display: flex; }
.tabsrow { flex-wrap: wrap; padding: 2px 0; }
.tools { flex-wrap: wrap; margin-left: auto; row-gap: 4px; justify-content: flex-end; }
@media (max-width: 1300px) { .stat { display: none; } }
@media (max-width: 900px) { .side { display: none; } .tabs { display: flex; } #sopen { display: none !important; } .stat { display: none; } }
.sbox { display: flex; align-items: center; }
.sbox input { width: 0; opacity: 0; padding: 0; border: 0; outline: none; background: var(--input); color: var(--text); font: inherit; font-size: 13px; height: 26px; border-radius: 4px; transition: width .15s; }
.sbox.open input { width: 170px; opacity: 1; padding: 0 8px; box-shadow: inset 0 0 0 1px var(--line); }
.tool.on { background: var(--blue-hl); color: var(--blue); }
.cbtn { width: auto; padding: 0 6px; gap: 3px; position: relative; font-size: 12px; }
.cdot { display: none; position: absolute; top: 3px; right: 3px; width: 7px; height: 7px; border-radius: 50%; background: var(--blue); }
.stat { font-size: 12px; color: var(--faint); white-space: nowrap; margin: 0 6px; }
.seg { margin-left: 4px; }
#mbtn { font-size: 16px; }
.legend { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 10px; font-size: 12px; color: var(--muted); padding: 6px 0 2px; }
.legend .lg { display: inline-flex; align-items: center; gap: 4px; }
.legend .sw { width: 10px; height: 10px; border-radius: 2px; }
.legend .fresh { margin-left: auto; color: var(--faint); }
.look { background: var(--callout); border-radius: 4px; padding: 10px 16px; margin: 0 0 12px; border-left: 3px solid #cb912f; }
.look summary { cursor: pointer; font-weight: 600; }
.look ol { margin: 6px 0 0; padding-left: 22px; }
.look li { margin: 3px 0; }
.look a { color: var(--text); text-decoration: underline; text-decoration-color: var(--faint); cursor: pointer; }
.notes { background: var(--callout); border-radius: 4px; padding: 12px 16px; margin: 0 0 16px; border-left: 3px solid #d9730d; }
.nlabel { font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: var(--muted); margin-bottom: 6px; display: flex; align-items: center; gap: 6px; }
.notes textarea, .nrep textarea { width: 100%; font: inherit; font-size: 15px; color: var(--text); background: var(--bg); border: 0; border-radius: 4px; padding: 8px 10px; resize: vertical; outline: none; box-shadow: inset 0 0 0 1px var(--line); }
.notes textarea:focus, .nrep textarea:focus { box-shadow: inset 0 0 0 2px rgba(35,131,226,.57); }
.nrep { margin-top: 8px; }
.nrep .msg { margin-bottom: 8px; }
.row.dim { opacity: .3; }
.row.flash { animation: rflash 1.6s ease-out; }
@keyframes rflash { 0%, 55% { background: rgba(255,212,0,0.4); } 100% { } }
mark.sm { background: rgba(255,212,0,0.45); color: inherit; border-radius: 2px; }
.page.wide { max-width: none; padding: 0 24px 24px; }
.sptab iframe { display: block; width: 100%; height: calc(100vh - 150px); min-height: 480px; border: 1px solid var(--line); border-radius: 6px; margin-top: 8px; background: var(--bg); }
.sptab .spmsg { background: var(--s-or); border-radius: 4px; padding: 6px 12px; margin: 8px 0 0; font-size: 13px; }
.banner { background: var(--s-dn); border-radius: 4px; padding: 6px 12px; margin: 8px 0; font-size: 13px; }
a.tag { text-decoration: none; color: inherit; }
.cpanel .chips { display: flex; flex-wrap: wrap; gap: 6px; padding: 10px 16px 4px; }
.chip { font-size: 13px; padding: 2px 10px; border-radius: 12px; background: var(--seg); color: var(--muted); }
.chip.on { background: var(--blue); color: #fff; }
.cpanel .pbody { padding: 8px 16px 60px; }
.cgrp { font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: var(--faint); margin: 16px 0 4px; }
.ctask { font-weight: 600; margin: 10px 0 4px; cursor: pointer; }
.ctask:hover { text-decoration: underline; }
.ccard { padding: 8px 10px; border-radius: 6px; cursor: pointer; margin-bottom: 4px; box-shadow: inset 0 0 0 1px var(--line); }
.ccard:hover { background: var(--hover); }
.ccard .cm2 { font-size: 13px; overflow-wrap: anywhere; }
.ccard .cm2 b { font-weight: 600; margin-right: 4px; }
.cpanel details summary { cursor: pointer; color: var(--muted); margin-top: 16px; }
.mopt.mi2 { gap: 8px; justify-content: flex-start; }
.ambsec, .msgsec { margin: 0 0 20px; }
.sech { font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: var(--muted); margin: 0 0 8px; }
.amb { background: var(--callout); border-radius: 4px; padding: 12px 16px; margin: 0 0 10px; border-left: 3px solid #cb912f; }
.ambh { display: flex; gap: 10px; align-items: flex-start; }
.ambl { flex: none; width: 24px; height: 24px; border-radius: 50%; background: var(--s-or); display: flex; align-items: center; justify-content: center; font-weight: 600; font-size: 13px; }
.ambt { font-size: 15px; font-weight: 500; overflow-wrap: anywhere; }
.ambs { font-size: 14px; color: var(--muted); margin: 6px 0 0 34px; overflow-wrap: anywhere; }
.ambs a { color: var(--text); text-decoration: underline; text-decoration-color: var(--faint); cursor: pointer; margin-right: 8px; }
.amb .tbx { margin: 8px 0 0 34px; }
.msgbox { box-shadow: inset 0 0 0 1px var(--line); border-radius: 6px; padding: 12px 16px; margin: 0 0 10px; }
.msgh { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 6px; }
.msgh b { font-weight: 600; }
.chan { font-size: 12px; line-height: 20px; padding: 0 6px; border-radius: 3px; background: var(--s-ip); }
.msgwhy { color: var(--muted); font-size: 13px; margin-bottom: 6px; }
.mtext { width: 100%; min-height: 96px; font: inherit; font-size: 14px; color: var(--text); background: var(--bg); border: 0; border-radius: 4px; padding: 8px 10px; resize: vertical; outline: none; box-shadow: inset 0 0 0 1px var(--line); margin-bottom: 6px; }
.mtext:focus { box-shadow: inset 0 0 0 2px rgba(35,131,226,.57); }
.msgbox.rej .mtext { opacity: .45; }
.tbx { margin-top: 6px; }
.rosec { margin: 0 0 8px; }
.rosec summary { cursor: pointer; color: var(--muted); padding: 4px 0; }
.rosec ul { margin: 4px 0 8px; padding-left: 22px; }
.rosec li { margin: 2px 0; overflow-wrap: anywhere; }
.unread-src p { margin: 0 0 2px; font-size: 14px; }
.pper { display: inline-flex; align-items: center; margin-right: 10px; }
</style>
</head>
<body>
<div class="app" id="app">
<aside class="side" id="side"><div class="shead"><span class="sbrand">BAISH</span><span class="sp"></span><button class="tool" id="sclose" title="Ocultar barra lateral">«</button></div><div class="snav" id="snav"></div></aside>
<div class="main">
<div class="crumb"><button class="tool" id="sopen" title="Mostrar barra lateral">☰</button><span>BAISH</span><span>/</span><span id="crumb0">Template Cursos</span><span>/</span><span class="cur" id="crumb"></span></div>
<div class="page">
  <h1 id="ptitle"></h1>
  <div id="infoslot"></div>
  <div class="tabsrow"><div class="tabs" id="tabs"></div>
    <div class="tools">
      <button class="tool" id="fbtn" title="Solo tareas con comentarios o cambios"><svg viewBox="0 0 16 16"><path d="M2 3h12L9.5 8.5V13l-3-1.5V8.5z"/></svg></button>
      <span class="sbox" id="sbox"><input id="sq" type="search" placeholder="Buscar en esta pestaña"><button class="tool" id="sbtn" title="Buscar"><svg viewBox="0 0 16 16"><circle cx="7" cy="7" r="4.5"/><path d="M10.5 10.5L14 14"/></svg></button></span>
      <button class="tool cbtn" id="cbtn" title="Comentarios"><svg viewBox="0 0 16 16"><path d="M2.5 3.5a1 1 0 0 1 1-1h9a1 1 0 0 1 1 1v6.5a1 1 0 0 1-1 1H7l-3 2.5V11h-.5a1 1 0 0 1-1-1z"/></svg><span id="ccount"></span><i class="cdot" id="cdot"></i></button>
      <button class="tool" id="mbtn" title="Más opciones">⋯</button>
      <span class="stat" id="stat"></span>
      <span class="acc seg" id="vseg"><button data-v="antes">Antes</button><button data-v="despues" class="on">Después</button></span>
      <a href="#" class="discard" id="discard">Descartar cambios</a>
      <button class="sendc" id="sendc">Enviar comentarios</button>
      <button class="go" id="go">Listo</button>
    </div>
  </div>
  <div class="legend" id="legend"></div>
  <div id="content"></div>
  <div id="sptab" class="sptab" hidden></div>
</div>
</div>
</div>
<div id="peekroot"></div>
<script type="application/json" id="data">__DATA__</script>
<script>
const D = JSON.parse(document.getElementById('data').textContent);
const TOKEN = new URLSearchParams(location.search).get('t') || '';
const $ = (s) => document.querySelector(s);
let readonly = false, finished = false, active = 0, drag = null;
const state = { trees: [] };
const SVG = {
  tri: '<svg viewBox="0 0 10 10"><path d="M2.5 0.5L8.5 5L2.5 9.5z"/></svg>',
  doc: '<svg viewBox="0 0 18 18"><path d="M4.5 2h6l3.5 3.5V15a1 1 0 0 1-1 1h-8.5a1 1 0 0 1-1-1V3a1 1 0 0 1 1-1z"/><path d="M10.5 2v3.5H14M6.5 9h5M6.5 12h5"/></svg>',
  cm: '<svg viewBox="0 0 16 16"><path d="M2.5 3.5a1 1 0 0 1 1-1h9a1 1 0 0 1 1 1v6.5a1 1 0 0 1-1 1H7l-3 2.5V11h-.5a1 1 0 0 1-1-1z"/></svg>',
  list: '<svg viewBox="0 0 16 16"><path d="M2 3.5h12v1.4H2zM2 7.3h12v1.4H2zM2 11.1h12v1.4H2z"/></svg>',
};

function prep(nodes) {
  nodes.forEach((n) => {
    n.children = n.children || [];
    n.collapsed = false;
    n.origTitle = n.title;
    if (!n.threads) n.threads = legacyThreads(n.id, n.comment, n.inlineComments);
    delete n.comment; delete n.inlineComments;
    n.propEdits = n.propEdits || {};
    if (n.bodyEdit === undefined) n.bodyEdit = null;
    if (n.change && n.change.accepted === undefined) n.change.accepted = true;
    const first = n.children.find((c) => c.number !== null && c.number !== undefined);
    n.zero = !!(first && /\.0\.?$/.test(first.number));
    prep(n.children);
  });
}
function load(trees) {
  state.trees = JSON.parse(JSON.stringify(trees));
  state.trees.forEach((t) => {
    prep(t.nodes);
    const first = t.nodes.find((c) => c.number !== null && c.number !== undefined);
    t.zero = !!(first && /^0/.test(first.number));
  });
}
function archived(n) { return n.change && n.change.type === 'archive' && n.change.accepted; }
function assign(list, prefix, zero) {
  let k = zero ? 0 : 1;
  list.forEach((n) => {
    if (n.number === null || n.number === undefined || archived(n)) {
      n._num = null; assign(n.children, '', n.zero);
    } else {
      n._num = prefix + k + '.'; k++; assign(n.children, n._num, n.zero);
    }
  });
}
function assignT(tr) {
  if (tr.numbering === false) { walkNodes(tr.nodes, (n) => { n._num = null; }); return; }
  assign(tr.nodes, '', tr.zero);
}
function locate(list, id, parent) {
  for (let i = 0; i < list.length; i++) {
    if (list[i].id === id) return { list, i, parent };
    const r = locate(list[i].children, id, list[i]);
    if (r) return r;
  }
  return null;
}
function inside(n, id) { return n.id === id || n.children.some((c) => inside(c, id)); }

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}
function svg(cls, markup) { const s = el('span', cls); s.innerHTML = markup; return s; }
const TYPE = { new: 'Nueva', archive: 'Se archiva', rename: 'Renombrada', edit: 'Cambia el cuerpo' };
function tagText(n) {
  const c = n.change;
  if (c.label) return c.label;
  if (c.type === 'edit' && typeof (ORIG[n.id] || n).proposedBody !== 'string') return 'Cambia';
  return TYPE[c.type] || c.type;
}
function pillClass(s) {
  const x = (s || '').toLowerCase();
  if (/done|hecho|complet/.test(x)) return 'dn';
  if (/progress|curso/.test(x)) return 'ip';
  if (/rolling/.test(x)) return 'pu';
  if (/paused|pausa/.test(x)) return 'or';
  if (/block|bloque/.test(x)) return 'rd';
  return '';
}

function renderNode(tree, n, depth, host) {
  if (filterOn && !relevantDeep(n)) return;
  const wrap = el('div', 'node');
  const row = el('div', 'row' + (depth === 0 ? ' top' : '') + (n.change && n.change.type === 'new' && !n.change.accepted ? ' rejected-new' : ''));
  row.style.setProperty('--d', depth);
  row.dataset.id = n.id;
  const canEdit = tree.editable && !readonly;
  if (canEdit) row.append(el('span', 'handle', '⋮⋮'));
  const arrow = svg('arrow' + (n.children.length ? (n.collapsed ? '' : ' open') : ' leaf'), SVG.tri);
  arrow.onclick = () => { n.collapsed = !n.collapsed; render(); };
  row.append(arrow, svg('icon', SVG.doc));
  const cur = readonly ? n._saved : n._num;
  if (cur) row.append(el('span', 'num', cur));
  if (!readonly && n.number && cur !== n.number && !(n.change && n.change.type === 'new')) row.append(el('span', 'old', n.number));
  const ch = n.change && n.change.accepted ? n.change.type : null;
  if (ch === 'new' || ch === 'archive' || ch === 'rename' || ch === 'edit') row.classList.add('c-' + ch);
  else if ((n.number && cur && cur !== n.number) || hasPropEdits(n) || n.bodyEdit !== null && n.bodyEdit !== undefined) row.classList.add('c-num');
  const title = titleEl(n);
  if (sQuery && !matchNode(n)) row.classList.add('dim');
  if (canEdit) title.ondblclick = () => startEdit(title, n);
  row.append(title);
  row.append(el('span', 'spacer'));
  const stv = n.propEdits && n.propEdits.Status ? n.propEdits.Status.to : n.status;
  if (stv) {
    const p = el('span', 'pill pc-' + optColor(tree, 'Status', stv));
    p.append(el('i'), document.createTextNode(stv));
    row.append(p);
  }
  if (n.change) {
    const c = n.change;
    const b = el('span', 'tag ' + c.type, tagText(n));
    b.title = (c.why || '') + ((c.type === 'rename' || c.type === 'edit') && c.from ? '  (antes: ' + c.from + ')' : '');
    row.append(b);
    const acc = el('span', 'acc');
    const a = el('button', c.accepted ? 'on' : '', 'Aceptar');
    const r = el('button', !c.accepted ? 'on' : '', 'Rechazar');
    if (!readonly) { a.onclick = () => { c.accepted = true; render(); }; r.onclick = () => { c.accepted = false; render(); }; }
    else { a.disabled = r.disabled = true; }
    acc.append(a, r);
    row.append(acc);
  }
  if (n.bodyEdit !== null && n.bodyEdit !== undefined) row.append(el('span', 'tag bedit', 'Cuerpo editado'));
  const rt = resTag(tree.key, n); if (rt) row.append(rt);
  const cm = svg('cm' + (cmCount(n) ? ' has' : '') + (hasUnread(n) ? ' unread' : ''), SVG.cm);
  if (cmCount(n)) cm.append(el('span', 'cn', String(cmCount(n))));
  cm.title = 'Comentario';
  cm.onclick = (e) => { e.stopPropagation(); openRowThread(n, cm.getBoundingClientRect()); };
  row.append(cm);
  if (n.change && n.change.why) row.title = n.change.why;
  row.onclick = (e) => {
    if (e.target.closest('.handle,.arrow,.cm,.acc') || title.isContentEditable) return;
    openPeek(n, readonly ? n._saved : n._num, false, tree);
  };

  if (canEdit) {
    row.draggable = true;
    row.ondragstart = (e) => { drag = n.id; row.classList.add('dragging'); e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', n.id); };
    row.ondragend = () => { drag = null; clearDrop(); render(); };
    row.ondragover = (e) => {
      if (!drag) return;
      const src = locate(tree.nodes, drag);
      if (!src || inside(src.list[src.i], n.id)) { clearDrop(); return; }
      e.preventDefault();
      const rc = row.getBoundingClientRect(), y = (e.clientY - rc.top) / rc.height;
      const zone = y < 1 / 3 ? 'before' : y > 2 / 3 ? 'after' : 'into';
      clearDrop(); row.classList.add('d-' + zone); row.dataset.zone = zone;
    };
    row.ondragleave = () => { row.classList.remove('d-before', 'd-after', 'd-into'); };
    row.ondrop = (e) => {
      e.preventDefault();
      const zone = row.dataset.zone;
      if (drag && zone) moveNode(tree, drag, n.id, zone);
      drag = null; render();
    };
  }
  wrap.append(row);
  host.append(wrap);
  if (!n.collapsed) n.children.forEach((c) => renderNode(tree, c, depth + 1, host));
}
function clearDrop() { document.querySelectorAll('.d-before,.d-after,.d-into').forEach((e) => e.classList.remove('d-before', 'd-after', 'd-into')); }

function moveNode(tree, id, targetId, zone) {
  if (id === targetId) return;
  const src = locate(tree.nodes, id);
  const node = src.list[src.i];
  if (inside(node, targetId)) return;
  src.list.splice(src.i, 1);
  const t = locate(tree.nodes, targetId);
  if (zone === 'into') { t.list[t.i].children.push(node); t.list[t.i].collapsed = false; }
  else t.list.splice(t.i + (zone === 'after' ? 1 : 0), 0, node);
}

function startEdit(span, n) {
  const before = n.title;
  span.contentEditable = 'true';
  span.focus();
  const rg = document.createRange(); rg.selectNodeContents(span);
  const sel = getSelection(); sel.removeAllRanges(); sel.addRange(rg);
  let closed = false;
  const end = (save) => {
    if (closed) return; closed = true;
    const v = span.textContent.replace(/\s+/g, ' ').trim();
    n.title = save && v ? v : before;
    render();
  };
  span.onkeydown = (e) => {
    if (e.key === 'Enter') { e.preventDefault(); end(true); }
    else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); end(false); }
  };
  span.onblur = () => end(true);
}

/*MD-START*/
const ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
function esc(s) { return String(s).replace(/[&<>"']/g, (c) => ESC[c]); }
function safeUrl(u) { u = (u || '').trim(); return /^(https?:\/\/|mailto:|slack:\/\/)/i.test(u) ? u : '#'; }
function tagAttr(tag, name) { const m = new RegExp('\\b' + name + '="([^"]*)"').exec(tag); return m ? m[1] : ''; }
function inl(s) {
  const ph = [];
  const put = (h) => { ph.push(h); return '\u0000' + (ph.length - 1) + '\u0001'; };
  s = String(s);
  s = s.replace(/\\([\\\[\]|.*_`#()<>~\-!+{}$])/g, (m, c) => put(esc(c)));
  s = s.replace(/<(mention|page|ref|database)\b([^>]*?)(?:\/>|>([\s\S]*?)<\/\1>)/g, (m, t, a, txt) => {
    const u = safeUrl(tagAttr(a, 'url') || tagAttr(a, 'href'));
    const title = (txt || '').replace(/<[^>]*>/g, '').trim() || tagAttr(a, 'title') || 'Página';
    return put('<a class="mn" href="' + esc(u) + '" target="_blank" rel="noopener"><span class="mi">↗</span>' + esc(title) + '</a>');
  });
  s = s.replace(/<br\s*\/?>/gi, () => put('<br>'));
  s = s.replace(/<(\/?)(b|strong|i|em|code|u|s|del)>/gi, (m, c, t) => {
    t = t.toLowerCase(); t = { strong: 'b', em: 'i', del: 's' }[t] || t; return put('<' + c + t + '>');
  });
  s = s.replace(/<\/?span\b[^>]*>/gi, '');
  s = s.replace(/`([^`\n]+)`/g, (m, c) => put('<code>' + esc(c) + '</code>'));
  s = s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (m, t, u) => put('<a href="' + esc(safeUrl(u)) + '" target="_blank" rel="noopener">' + esc(t) + '</a>'));
  s = esc(s);
  s = s.replace(/\*\*([^*]+?)\*\*/g, '<b>$1</b>').replace(/(^|[^*\w])\*([^*\s][^*]*?)\*(?!\w)/g, '$1<i>$2</i>');
  let prev;
  do { prev = s; s = s.replace(/\u0000(\d+)\u0001/g, (m, i) => ph[+i]); } while (s !== prev);
  return s;
}
function indentOf(l) { return /^[ \t]*/.exec(l)[0].replace(/\t/g, '  ').length; }
function dedent(lines) {
  let m = 1e9;
  lines.forEach((l) => { if (l.trim()) m = Math.min(m, indentOf(l)); });
  if (m === 1e9) m = 0;
  return lines.map((l) => { let i = 0, w = 0; while (i < l.length && w < m && (l[i] === ' ' || l[i] === '\t')) { w += l[i] === '\t' ? 2 : 1; i++; } return l.slice(i); });
}
function findClose(lines, i, tag) {
  let depth = 0;
  const ro = new RegExp('<' + tag + '(\\s[^>]*)?>', 'g'), rc = new RegExp('</' + tag + '>', 'g');
  for (let j = i; j < lines.length; j++) {
    depth += (lines[j].match(ro) || []).length - (lines[j].match(rc) || []).length;
    if (depth <= 0) return j;
  }
  return lines.length - 1;
}
function splitTag(lines, i, tag) {
  const j = findClose(lines, i, tag);
  let txt = lines.slice(i, j + 1).join('\n');
  const om = new RegExp('^\\s*<' + tag + '(\\s[^>]*)?>').exec(txt);
  const attrs = om ? (om[1] || '') : '';
  txt = txt.replace(new RegExp('^\\s*<' + tag + '(\\s[^>]*)?>'), '').replace(new RegExp('</' + tag + '>\\s*$'), '');
  return { attrs, lines: txt.split('\n'), end: j };
}
function firstAndRest(ls) {
  let k = 0; while (k < ls.length && !ls[k].trim()) k++;
  return { first: (ls[k] || '').trim(), rest: ls.slice(k + 1) };
}
function parse(lines, ol) {
  const out = [];
  let i = 0, m;
  while (i < lines.length) {
    const raw = lines[i], t = raw.trim();
    if (!t) { i++; continue; }
    if (/^```/.test(t)) {
      const code = []; i++;
      while (i < lines.length && !/^```/.test(lines[i].trim())) { code.push(lines[i]); i++; }
      out.push({ k: 'code', text: dedent(code).join('\n') }); i++; continue;
    }
    if ((m = /^<(toggle|details)\b/.exec(t))) {
      const s = splitTag(lines, i, m[1]); i = s.end + 1;
      let sum, rest;
      const sm = /<summary>([\s\S]*?)<\/summary>/.exec(s.lines.join('\n'));
      if (sm) { sum = sm[1].trim(); rest = s.lines.join('\n').replace(sm[0], '').split('\n'); }
      else { const f = firstAndRest(s.lines); sum = f.first; rest = f.rest; }
      out.push({ k: 'tg', h: inl(sum), kids: parse(dedent(rest)) }); continue;
    }
    if (/^<todo\b/.test(t)) {
      const s = splitTag(lines, i, 'todo'); i = s.end + 1;
      const f = firstAndRest(s.lines);
      out.push({ k: 'todo', h: inl(f.first), checked: /checked="true"/.test(s.attrs), kids: parse(dedent(f.rest)) }); continue;
    }
    if ((m = /^<(quote|callout)\b/.exec(t))) {
      const s = splitTag(lines, i, m[1]); i = s.end + 1;
      const kids = parse(dedent(s.lines));
      while (kids.length && kids[0].k === 'empty') kids.shift();
      out.push({ k: m[1] === 'quote' ? 'quote' : 'co', kids }); continue;
    }
    if ((m = /^<(ul|ol)\b/.exec(t))) {
      const s = splitTag(lines, i, m[1]); i = s.end + 1;
      parse(dedent(s.lines), m[1] === 'ol').forEach((x) => out.push(x)); continue;
    }
    if (/^(<\/(ul|ol|li|toggle|details|todo|quote|callout|p|image)>|<\/?(columns?|table|tr|td|colgroup|col)\b[^>]*>)$/.test(t)) { i++; continue; }
    if (/^<li\b/.test(t)) {
      const s = splitTag(lines, i, 'li'); i = s.end + 1;
      const f = firstAndRest(s.lines);
      out.push({ k: ol ? 'num' : 'bul', h: inl(f.first), kids: parse(dedent(f.rest)) }); continue;
    }
    if (/^<p\s*\/>$/.test(t)) { out.push({ k: 'empty' }); i++; continue; }
    if (/^<p\b[^>]*>/.test(t)) {
      const s = splitTag(lines, i, 'p'); i = s.end + 1;
      const f = firstAndRest(s.lines);
      out.push({ k: 'p', h: inl(f.first), kids: parse(dedent(f.rest)) }); continue;
    }
    if (/^<image\b/.test(t)) {
      let cap = '';
      if (/\/>\s*$/.test(t)) i++;
      else { const s = splitTag(lines, i, 'image'); i = s.end + 1; cap = s.lines.join(' ').trim(); }
      out.push({ k: 'img', h: cap ? inl(cap) : '' }); continue;
    }
    if (/^(---+|\*\*\*+)$/.test(t)) { out.push({ k: 'hr' }); i++; continue; }
    if ((m = /^(#{1,6})\s+(.*)$/.exec(t))) { out.push({ k: 'h', n: Math.min(3, m[1].length), h: inl(m[2]) }); i++; continue; }
    if (/^>/.test(t)) {
      const q = [];
      while (i < lines.length && /^\s*>/.test(lines[i])) { q.push(lines[i].trim().replace(/^>\s?/, '')); i++; }
      out.push({ k: 'quote', kids: parse(q) }); continue;
    }
    const li = /^([ \t]*)([-*+]|\d+[.)])\s+(.*)$/.exec(raw);
    if (li) {
      const ind = indentOf(raw);
      let j = i + 1;
      while (j < lines.length && (!lines[j].trim() || indentOf(lines[j]) > ind)) j++;
      const kids = parse(dedent(lines.slice(i + 1, j)));
      const tm = /^\[( |x|X)\]\s*([\s\S]*)$/.exec(li[3]);
      if (tm) out.push({ k: 'todo', h: inl(tm[2]), checked: tm[1] !== ' ', kids });
      else out.push({ k: /^\d/.test(li[2]) ? 'num' : 'bul', h: inl(li[3]), kids });
      i = j; continue;
    }
    out.push({ k: 'p', h: inl(t), kids: [] }); i++;
  }
  return out;
}
function alpha(n) { let s = ''; while (n > 0) { n--; s = String.fromCharCode(97 + (n % 26)) + s; n = Math.floor(n / 26); } return s; }
function roman(n) { const r = [[10, 'x'], [9, 'ix'], [5, 'v'], [4, 'iv'], [1, 'i']]; let s = ''; r.forEach(([v, c]) => { while (n >= v) { s += c; n -= v; } }); return s; }
function renderNodes(ns, bd, nd) {
  let run = 0;
  return ns.map((n) => { run = n.k === 'num' ? run + 1 : 0; return renderNode1(n, bd, nd, run); }).join('');
}
function kidsHtml(n, bd, nd) { return n.kids && n.kids.length ? '<div class="kids">' + renderNodes(n.kids, bd, nd) + '</div>' : ''; }
function renderNode1(n, bd, nd, run) {
  switch (n.k) {
    case 'bul': return '<div class="nb"><div class="nr"><span class="mk bl"><span class="bd' + (bd % 3) + '"></span></span><span class="nt">' + n.h + '</span></div>' + kidsHtml(n, bd + 1, nd) + '</div>';
    case 'num': {
      const lab = nd % 3 === 0 ? run + '.' : nd % 3 === 1 ? alpha(run) + '.' : roman(run) + '.';
      return '<div class="nb"><div class="nr"><span class="mk num">' + lab + '</span><span class="nt">' + n.h + '</span></div>' + kidsHtml(n, bd, nd + 1) + '</div>';
    }
    case 'todo': return '<div class="nb"><div class="nr"><span class="mk td"><span class="cb' + (n.checked ? ' on' : '') + '">' + (n.checked ? '<svg viewBox="0 0 14 14"><path d="M3 7.4l2.7 2.7L11 4.6"/></svg>' : '') + '</span></span><span class="nt' + (n.checked ? ' done' : '') + '">' + n.h + '</span></div>' + kidsHtml(n, bd, nd) + '</div>';
    case 'tg': return '<details class="nb tgl"><summary class="nr"><span class="mk tri"><svg viewBox="0 0 10 10"><path d="M2.5 1l5 4-5 4z"/></svg></span><span class="nt">' + n.h + '</span></summary>' + kidsHtml(n, bd, nd) + '</details>';
    case 'quote': return '<div class="qb"><div class="qt">' + renderNodes(n.kids, bd, nd) + '</div></div>';
    case 'co': return '<div class="cob">' + renderNodes(n.kids, bd, nd) + '</div>';
    case 'p': return '<div class="nb"><p>' + n.h + '</p>' + kidsHtml(n, bd, nd) + '</div>';
    case 'empty': return '<p class="e"></p>';
    case 'h': return '<h' + n.n + '>' + n.h + '</h' + n.n + '>';
    case 'code': return '<pre class="code">' + esc(n.text) + '</pre>';
    case 'img': return '<div class="imgb"><div class="img"><svg viewBox="0 0 16 16"><rect x="2" y="3" width="12" height="10" rx="1.5"/><circle cx="6" cy="7" r="1.2"/><path d="M2.5 12l3.5-3.5 2.5 2.5 2-2 3 3"/></svg>Imagen</div>' + (n.h ? '<div class="cap">' + n.h + '</div>' : '') + '</div>';
    case 'hr': return '<hr>';
  }
  return '';
}
function md(text) {
  return renderNodes(parse(String(text || '').replace(/\r/g, '').split('\n')), 0, 0);
}
function diffLines(a, b) {
  const A = String(a || '').split('\n'), B = String(b || '').split('\n');
  const n = A.length, m = B.length;
  const L = Array.from({ length: n + 1 }, () => new Int32Array(m + 1));
  for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) L[i][j] = A[i].trimEnd() === B[j].trimEnd() ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
  const ops = []; let i = 0, j = 0;
  while (i < n && j < m) {
    if (A[i].trimEnd() === B[j].trimEnd()) { ops.push(['=', B[j]]); i++; j++; }
    else if (L[i + 1][j] >= L[i][j + 1]) { ops.push(['-', A[i]]); i++; }
    else { ops.push(['+', B[j]]); j++; }
  }
  while (i < n) ops.push(['-', A[i++]]);
  while (j < m) ops.push(['+', B[j++]]);
  return ops;
}
function diffHtml(a, b) {
  const chunks = [];
  diffLines(a, b).forEach(([t, l]) => {
    const last = chunks[chunks.length - 1];
    if (!l.trim() && last) { last.lines.push(l); return; }
    if (last && last.t === t) last.lines.push(l); else chunks.push({ t, lines: [l] });
  });
  return chunks.map((c) => {
    const h = md(c.lines.join('\n'));
    return h ? '<div class="dchunk ' + (c.t === '-' ? 'del' : c.t === '+' ? 'add' : 'same') + '">' + h + '</div>' : '';
  }).join('');
}
/*MD-END*/

const PICON = {
  text: '<svg viewBox="0 0 16 16"><path d="M2.5 4h11M2.5 8h11M2.5 12h7"/></svg>',
  status: '<svg viewBox="0 0 16 16"><circle cx="8" cy="8" r="5.5"/><path d="M8 5v3.2l2 1.3"/></svg>',
  select: '<svg viewBox="0 0 16 16"><circle cx="8" cy="8" r="5.5"/><path d="M5.8 7l2.2 2.4L10.2 7"/></svg>',
  multi: '<svg viewBox="0 0 16 16"><path d="M5.5 4h8M5.5 8h8M5.5 12h8M2.5 4h.1M2.5 8h.1M2.5 12h.1"/></svg>',
  date: '<svg viewBox="0 0 16 16"><rect x="2.5" y="3.5" width="11" height="10" rx="1.5"/><path d="M2.5 6.5h11M5.5 2v3M10.5 2v3"/></svg>',
  person: '<svg viewBox="0 0 16 16"><circle cx="8" cy="5.8" r="2.5"/><path d="M3 13.5c.6-2.4 2.5-3.5 5-3.5s4.4 1.1 5 3.5"/></svg>',
};
const CARRIL = { transversal: 'grey', captación: 'blue', captacion: 'blue', logística: 'orange', logistica: 'orange', cursada: 'green', cierre: 'brown', feriados: 'red' };
const PRIO = { high: 'red', medium: 'orange', low: 'grey' };
const ORIG = {};
(function indexOrig(list) { list.forEach((n) => { ORIG[n.id] = n; indexOrig(n.children || []); }); })([].concat(...(D.trees || []).map((t) => t.nodes || [])));
let peekOpen = false;
const STEM = __STEM__;
function djb(s) { let h = 5381; for (let i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) | 0; return (h >>> 0).toString(36); }
const DHASH = djb(JSON.stringify(D.trees || []) + (D.ambiguities || D.messages ? JSON.stringify([D.ambiguities || null, D.messages || null]) : ''));
const SKEY = 'vt:' + STEM + ':' + DHASH, SLAST = 'vt:' + STEM + ':last';
function snapshot() {
  return state.trees.map((t) => {
    const nodes = [];
    (function walk(list, parentId) {
      list.forEach((n, i) => {
        nodes.push({ id: n.id, parentId, order: i, title: n.title, orig: n.origTitle, accepted: n.change ? !!n.change.accepted : null, ct: n.change ? n.change.type : null, th: JSON.parse(JSON.stringify(thr(n))), pe: n.propEdits || {}, be: n.bodyEdit === undefined ? null : n.bodyEdit });
        walk(n.children, n.id);
      });
    })(t.nodes, null);
    return { key: t.key, nodes };
  });
}
function persist() {
  if (readonly || finished) return;
  try {
    const s = JSON.stringify(Object.assign({ hash: DHASH, trees: snapshot(), gen: state.general || null }, extraSnap()));
    localStorage.setItem(SKEY, s); localStorage.setItem(SLAST, s);
    setStatus('Guardado ✓');
  } catch (e) { /* sin almacenamiento */ }
}
function restore() {
  let saved = null;
  try {
    const raw = localStorage.getItem(SKEY) || localStorage.getItem(SLAST);
    saved = raw ? JSON.parse(raw) : null;
  } catch (e) { saved = null; }
  if (!saved || !Array.isArray(saved.trees)) return;
  if (saved.gen && saved.gen.messages) state.general = saved.gen;
  extraRestore(saved);
  state.trees.forEach((t) => {
    const st = saved.trees.find((x) => x.key === t.key);
    if (!st || !t.editable) { if (st) applyLight(t, st); return; }
    const all = {}, origParent = {};
    (function walk(list, pid) { list.forEach((n) => { all[n.id] = n; origParent[n.id] = pid; walk(n.children, n); }); })(t.nodes, null);
    const sv = {};
    st.nodes.forEach((s) => { if (all[s.id]) sv[s.id] = s; });
    Object.keys(all).forEach((id) => { all[id].children = []; });
    const parentOf = {};
    const wantParent = (id) => {
      const s = sv[id];
      let p = s ? s.parentId : origParent[id] && origParent[id].id;
      if (p !== null && p !== undefined && !all[p]) p = origParent[id] ? origParent[id].id : null;
      return p === undefined ? null : p;
    };
    const order = Object.keys(all).sort((a, b) => (sv[a] ? sv[a].order : 1e6) - (sv[b] ? sv[b].order : 1e6));
    const roots = [];
    order.forEach((id) => {
      let p = wantParent(id);
      for (let q = p, g = 0; q !== null && q !== undefined && g < 1000; q = parentOf[q], g++) { if (q === id) { p = origParent[id] ? origParent[id].id : null; break; } }
      parentOf[id] = p;
      if (p === null || p === undefined) roots.push(all[id]); else all[p].children.push(all[id]);
    });
    t.nodes = roots;
    applyLight(t, st);
  });
}
function applyLight(t, st) {
  const sv = {}; st.nodes.forEach((s) => { sv[s.id] = s; });
  (function walk(list) {
    list.forEach((n) => {
      const s = sv[n.id];
      if (s) {
        if (s.title !== s.orig && s.title) n.title = s.title;
        if (s.th && s.th.length) n.threads = JSON.parse(JSON.stringify(s.th));
        else if (s.comment || (s.ic && s.ic.length)) n.threads = legacyThreads(n.id, s.comment, s.ic);
        if (typeof s.be === 'string' && t.editable) n.bodyEdit = s.be;
        if (s.pe && t.editable) Object.keys(s.pe).forEach((nm) => { const from = origProp(n, nm), to = s.pe[nm].to; if (!sameVal(from, to)) n.propEdits[nm] = { from: isEmptyVal(from) ? null : from, to }; });
        if (n.change && s.accepted !== null && s.ct === n.change.type) n.change.accepted = s.accepted;
      }
      walk(n.children);
    });
  })(t.nodes);
}
function discard() {
  if (!confirm('¿Descartar los cambios guardados en este navegador?')) return;
  try { localStorage.removeItem(SKEY); localStorage.removeItem(SLAST); } catch (e) { /* nada */ }
  load(D.trees || []); state.general = null; extraInit(); ambEls = {}; msgEls = {}; roEls = []; render();
}

let menuEl = null, menuKeep = null, curTree = null;
function eq(a, b) { return String(a).toLowerCase() === String(b).toLowerCase(); }
function isEmptyVal(v) { return v === null || v === undefined || v === '' || (Array.isArray(v) && !v.length); }
function sameVal(a, b) {
  if (isEmptyVal(a) && isEmptyVal(b)) return true;
  if (Array.isArray(a) || Array.isArray(b)) return JSON.stringify([].concat(a || [])) === JSON.stringify([].concat(b || []));
  return String(a) === String(b);
}
function plain(v) { return isEmptyVal(v) ? '' : Array.isArray(v) ? v.join(', ') : String(v); }
function origProp(n, name) { const p = ((ORIG[n.id] || n).props || []).find((x) => x.name === name); return p ? p.value : null; }
function effProp(n, name) { const pe = n.propEdits && n.propEdits[name]; return pe ? pe.to : origProp(n, name); }
function hasPropEdits(n) { return !!(n.propEdits && Object.keys(n.propEdits).length); }
function setProp(n, name, val) {
  const from = origProp(n, name);
  const e = n.propEdits = n.propEdits || {};
  if (sameVal(from, val)) delete e[name]; else e[name] = { from: isEmptyVal(from) ? null : from, to: isEmptyVal(val) ? null : val };
  persist(); refreshPeek();
}
const COLS = { default: 'gray', grey: 'gray', gray: 'gray' };
function optColor(tree, name, val) {
  const s = ((tree && tree.schema) || []).find((x) => x.name === name);
  const o = s && (s.options || []).find((x) => eq(x.name, val));
  if (o && o.color) return COLS[o.color] || o.color;
  const k = String(val).toLowerCase();
  if (name === 'Carril') return COLS[CARRIL[k]] || CARRIL[k] || 'gray';
  if (name === 'Priority') return COLS[PRIO[k]] || PRIO[k] || 'gray';
  return { '': 'gray', ip: 'blue', dn: 'green', pu: 'purple', or: 'orange', rd: 'red' }[pillClass(val)] || 'gray';
}
function optsFor(tree, name) {
  const s = ((tree && tree.schema) || []).find((x) => x.name === name);
  if (s && s.options && s.options.length) return s.options;
  const seen = [];
  (function walk(list) { list.forEach((x) => { const v = origProp(x, name); [].concat(v === null ? [] : v).forEach((y) => { if (!seen.some((z) => eq(z, y))) seen.push(y); }); walk(x.children || []); }); })(tree ? tree.nodes : []);
  return seen.map((v) => ({ name: v, color: null }));
}
function mkPill(tree, name, type, val) {
  if (type === 'person') { const w = el('span', 'pper'); w.append(el('span', 'av', (String(val)[0] || '?').toUpperCase()), document.createTextNode(val)); return w; }
  const c = optColor(tree, name, val);
  if (type === 'status') { const s = el('span', 'pill pc-' + c); s.append(el('i'), document.createTextNode(val)); return s; }
  return el('span', 'vtag tg-' + c, val);
}
function hideMenu() { if (menuEl) { menuEl.remove(); menuEl = null; } }
function openMenu(anchor, tree, p, cur, multi, onPick) {
  hideMenu();
  const m = el('div', 'pmenu'); menuEl = m;
  const inp = el('input'); inp.placeholder = 'Buscar una opción…'; m.append(inp);
  const list = el('div', 'mlist'); m.append(list);
  const opts = optsFor(tree, p.name);
  const draw = () => {
    list.textContent = '';
    const q = inp.value.toLowerCase();
    opts.filter((o) => o.name.toLowerCase().includes(q)).forEach((o) => {
      const it = el('div', 'mopt');
      it.append(mkPill(tree, p.name, p.type, o.name));
      if (cur.some((c) => eq(c, o.name))) it.append(el('span', 'tick', '✓'));
      it.onclick = () => onPick(o.name);
      list.append(it);
    });
    if (!multi && (p.type === 'select' || p.type === 'person') && cur.length) { const c = el('div', 'mopt clr', 'Quitar valor'); c.onclick = () => onPick(null); list.append(c); }
  };
  inp.oninput = draw;
  inp.onkeydown = (e) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); hideMenu(); } };
  draw();
  placePop(m, anchor.getBoundingClientRect());
  inp.focus();
}
const MESES = MES_LIST();
function MES_LIST() { return 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(' '); }
function fmtDate(iso) { const [y, m, d] = iso.split('-'); return +d + ' de ' + MESES[+m - 1] + ' de ' + y; }
function parseDates(s) {
  const out = [];
  String(s || '').split('→').forEach((part) => {
    const m = /(\d{1,2}) de (\S+) de (\d{4})/.exec(part);
    if (m && MESES.indexOf(m[2]) >= 0) out.push(m[3] + '-' + String(MESES.indexOf(m[2]) + 1).padStart(2, '0') + '-' + m[1].padStart(2, '0'));
  });
  return out;
}
function openDate(anchor, n, p, cur) {
  hideMenu();
  const m = el('div', 'pmenu pdate'); menuEl = m;
  const [s0, e0] = parseDates(cur);
  const mk = (lab, v) => { const r = el('label', 'drow'); r.append(el('span', '', lab)); const i = el('input'); i.type = 'date'; i.value = v || ''; r.append(i); m.append(r); return i; };
  const i1 = mk('Inicio', s0), i2 = mk('Fin', e0);
  const apply = () => {
    let v = null;
    if (i1.value) v = fmtDate(i1.value) + (i2.value && i2.value >= i1.value ? ' → ' + fmtDate(i2.value) : '');
    menuKeep = p.name; setProp(n, p.name, v);
  };
  i1.onchange = apply; i2.onchange = apply;
  const b = el('button', 'icbtn', 'Borrar'); b.onclick = () => { menuKeep = null; setProp(n, p.name, null); };
  m.append(b);
  m.onkeydown = (e) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); hideMenu(); } };
  placePop(m, anchor.getBoundingClientRect());
}
function editText(v, n, p, cur) {
  const ta = el('textarea', 'ptxt'); ta.value = cur || '';
  v.textContent = ''; v.append(ta); ta.focus();
  ta.style.height = Math.max(56, ta.scrollHeight) + 'px';
  let done = false;
  const fin = (save) => { if (done) return; done = true; if (save) setProp(n, p.name, ta.value.trim() ? ta.value.trim() : null); else refreshPeek(); };
  ta.onkeydown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); fin(true); }
    else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); fin(false); }
  };
  ta.onblur = () => fin(true);
}
function plist(n, tree) {
  const info = ORIG[n.id] || n;
  const base = (info.props || []).map((p) => ({ name: p.name, type: p.type }));
  const schema = (tree && tree.schema) || [];
  if (tree && tree.editable && !readonly) schema.forEach((s) => { if (!base.some((p) => p.name === s.name)) base.push({ name: s.name, type: s.type }); });
  if (schema.length) { const ix = (nm) => { const i = schema.findIndex((s) => s.name === nm); return i < 0 ? 999 : i; }; base.sort((a, b) => ix(a.name) - ix(b.name)); }
  return base;
}
function propRow(n, tree, p, editable) {
  const val = effProp(n, p.name), pe = n.propEdits && n.propEdits[p.name];
  const empty = isEmptyVal(val);
  if (empty && !editable) return null;
  const r = el('div', 'prop' + (pe ? ' chg' : ''));
  const k = el('div', 'pk'); k.append(svg('', PICON[p.type] || PICON.text), document.createTextNode(p.name));
  const wrap = el('div', 'pvwrap');
  const v = el('div', 'pv'); v.dataset.prop = p.name;
  const sch = ((tree && tree.schema) || []).find((x) => x.name === p.name);
  const personOk = p.type === 'person' && !!(sch && sch.options && sch.options.length);
  const can = editable && (['status', 'select', 'multi', 'date', 'text'].indexOf(p.type) >= 0 || personOk);
  if (can) v.classList.add('ed');
  if (empty) v.append(el('span', 'vacio', 'Vacío'));
  else if (p.type === 'status' || p.type === 'select') v.append(mkPill(tree, p.name, p.type, val));
  else if (p.type === 'multi') {
    [].concat(val).forEach((x) => {
      const t = mkPill(tree, p.name, p.type, x);
      if (can) { const rm = el('span', 'rmx', '×'); rm.onclick = (e) => { e.stopPropagation(); menuKeep = null; setProp(n, p.name, [].concat(val).filter((y) => y !== x)); }; t.append(rm); }
      v.append(t);
    });
  } else if (p.type === 'person') {
    String(val).split(', ').forEach((x) => { const w = el('span', ''); w.style.marginRight = '10px'; w.append(el('span', 'av', (x[0] || '?').toUpperCase()), document.createTextNode(x)); v.append(w); });
  } else if (p.type === 'date') v.textContent = val;
  else { v.classList.add('pre'); v.dataset.field = p.name; v.innerHTML = inl(val); }
  if (can) {
    v.onclick = (e) => {
      if (p.type === 'text') {
        if (e.target.closest('a') || (getSelection() && !getSelection().isCollapsed)) return;
        editText(v, n, p, plain(val)); return;
      }
      if (p.type === 'date') { openDate(v, n, p, plain(val)); return; }
      const multi = p.type === 'multi', cur = [].concat(isEmptyVal(val) ? [] : val);
      openMenu(v, tree, p, cur, multi, (name) => {
        if (name === null) { menuKeep = null; setProp(n, p.name, null); return; }
        if (multi) { const has = cur.some((c) => eq(c, name)); menuKeep = p.name; setProp(n, p.name, has ? cur.filter((c) => !eq(c, name)) : cur.concat(name)); }
        else { menuKeep = null; setProp(n, p.name, name); }
      });
    };
  }
  wrap.append(v);
  if (pe) wrap.append(el('div', 'pold', plain(pe.from) || 'Vacío'));
  r.append(k, wrap);
  if (pe && editable) { const rs = el('button', 'prst', '↺'); rs.title = 'Restaurar el valor original'; rs.onclick = () => { delete n.propEdits[p.name]; persist(); refreshPeek(); }; r.append(rs); }
  return r;
}
function closePeek() {
  const root = $('#peekroot'); peekOpen = false; panelOpen = false; hidePop(); hideBtn(); hideMenu();
  root.textContent = '';
}
function openPeek(n, num, keep, tree) {
  panelOpen = false;
  const info = ORIG[n.id] || n;
  const root = $('#peekroot');
  curNode = n; curNum = num || ''; if (tree) curTree = tree;
  const editable = !!(curTree && curTree.editable && !readonly);
  const prevTop = keep && root.querySelector('.peek') ? root.querySelector('.peek').scrollTop : 0;
  hidePop(); hideBtn(); hideMenu();
  root.textContent = '';
  const bg = el('div', 'peekbg'); bg.onclick = closePeek;
  const pk = el('div', 'peek');
  const bar = el('div', 'pbar');
  if (info.url) { const a = el('a', '', 'Abrir en Notion'); a.href = safeUrl(info.url); a.target = '_blank'; a.rel = 'noopener'; bar.append(a); }
  bar.append(el('span', 'sp'));
  if (n.change) {
    const c = n.change, acc = el('span', 'acc');
    const a = el('button', c.accepted ? 'on' : '', 'Aceptar'), r = el('button', !c.accepted ? 'on' : '', 'Rechazar');
    if (editable) { a.onclick = () => { c.accepted = true; refreshPeek(); }; r.onclick = () => { c.accepted = false; refreshPeek(); }; }
    else { a.disabled = r.disabled = true; }
    acc.append(a, r); bar.append(acc);
  }
  const x = el('button', 'pclose', '✕'); x.title = 'Cerrar'; x.onclick = closePeek; bar.append(x);
  const body = el('div', 'pbody');
  const head = el('div', 'ptitle');
  head.append(svg('picon', SVG.doc.replace('viewBox="0 0 18 18"', 'viewBox="0 0 18 18"')));
  const h = el('h2');
  if (num) h.append(el('span', 'pn', num));
  const tt = el('span', 'ptt' + (editable ? ' ed' : ''), n.title);
  if (editable) { tt.title = 'Clic para editar el título'; tt.onclick = () => startEditPeek(tt, n); }
  h.append(tt);
  head.append(h);
  body.append(head);
  const props = el('div', 'props');
  plist(n, curTree).forEach((p) => { const r = propRow(n, curTree, p, editable); if (r) props.append(r); });
  body.append(props, el('hr', 'phr'));
  const mdb = bodyBlock(n, info, editable);
  body.append(mdb);
  pk.append(bar, body);
  const anchored = {};
  inlineThreads(n).forEach((t) => { anchored[t.id] = anchorOne(pk, t); });
  const cs = buildCsec(n, anchored);
  if (cs) body.append(cs);
  pk.addEventListener('click', (e) => { const m = e.target.closest('mark.ic'); if (m) { clearTimeout(hideT); showThread(n, m.dataset.cid, m.getBoundingClientRect()); } });
  pk.addEventListener('mouseover', (e) => { const m = e.target.closest('mark.ic'); if (m && !(popEl && popEl.dataset.pin)) { clearTimeout(hideT); showThread(n, m.dataset.cid, m.getBoundingClientRect()); } });
  pk.addEventListener('mouseout', (e) => { if (e.target.closest('mark.ic') && popEl && !popEl.dataset.pin) hideT = setTimeout(hidePop, 300); });
  root.append(bg, pk);
  peekOpen = true;
  if (menuKeep) { const c = pk.querySelector('.pv[data-prop="' + menuKeep + '"]'); menuKeep = null; if (c) c.click(); }
  if (keep) { pk.classList.add('in'); pk.scrollTop = prevTop; } else requestAnimationFrame(() => pk.classList.add('in'));
}
/* hilos de comentarios (usuario y Claude) */
/*TH-START*/
function newId(p) { return p + Date.now().toString(36) + Math.random().toString(36).slice(2, 6); }
function legacyThreads(nodeId, comment, ics) {
  const out = [], now = new Date().toISOString();
  if (comment) out.push({ id: 'th-' + String(nodeId).slice(-8) + '-row', nodeId, messages: [{ by: 'user', text: comment, at: now }], resolved: false });
  (ics || []).forEach((c) => out.push({ id: c.id, nodeId, field: c.field, quote: c.quote, prefix: c.prefix, suffix: c.suffix, messages: [{ by: 'user', text: c.text, at: c.at || now }], resolved: false }));
  return out;
}
function applyReplies(threads, data) {
  let changed = false;
  const by = {}; threads.forEach((t) => { by[t.id] = t; });
  ((data && data.replies) || []).forEach((r) => {
    const t = by[r.threadId];
    if (!t || !r.text) return;
    if (t.messages.some((m) => m.by === 'claude' && (r.at ? m.at === r.at : m.text === r.text))) return;
    t.messages.push({ by: 'claude', text: r.text, at: r.at || new Date().toISOString() });
    t.unread = true; changed = true;
  });
  ((data && data.resolve) || []).forEach((id) => { const t = by[id]; if (t && !t.resolved) { t.resolved = true; changed = true; } });
  return changed;
}
/*TH-END*/
let curNode = null, curNum = '', pending = null, popEl = null, btnEl = null, hideT = null, sendT = null;
function thr(n) { n.threads = n.threads || []; return n.threads; }
function rowThread(n) { return thr(n).find((t) => !t.field); }
function inlineThreads(n) { return thr(n).filter((t) => t.field); }
function cmCount(n) { return thr(n).filter((t) => !t.resolved).length; }
function hasUnread(n) { return thr(n).some((t) => t.unread); }
function walkNodes(list, fn) { list.forEach((n) => { fn(n); walkNodes(n.children, fn); }); }
function allThreads() { const out = []; T().forEach((t) => walkNodes(t.nodes, (n) => thr(n).forEach((x) => out.push(x)))); if (state.general) out.push(state.general); extraThreads().forEach((x) => out.push(x.t)); return out; }
function cleanThread(n, t) {
  const o = { id: t.id, nodeId: n.id };
  if (t.field) { o.field = t.field; o.quote = t.quote; o.prefix = t.prefix; o.suffix = t.suffix; }
  o.messages = t.messages.map((m) => ({ by: m.by, text: m.text, at: m.at }));
  o.resolved = !!t.resolved;
  return o;
}
function cleanGeneral() { const g = state.general; return { id: 'general', nodeId: null, messages: g.messages.map((m) => ({ by: m.by, text: m.text, at: m.at })), resolved: !!g.resolved }; }
function threadsPayload() {
  const out = [];
  T().forEach((tr) => walkNodes(tr.nodes, (n) => thr(n).forEach((t) => out.push(Object.assign(cleanThread(n, t), { treeKey: tr.key, nodeTitle: n.title })))));
  if (state.general && state.general.messages.length) out.push(cleanGeneral());
  extraThreads().forEach((x) => out.push(Object.assign(cleanX(x.t), { label: x.label })));
  return out;
}
function flash(msg) { const t = el('div', 'toast flash', msg); document.body.append(t); setTimeout(() => t.remove(), 2500); }
async function sendComments(auto) {
  try {
    const r = await fetch('/api/comments?t=' + encodeURIComponent(TOKEN), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ threads: threadsPayload() }) });
    if (!r.ok) throw new Error(r.status);
    setStatus('Comentarios enviados ✓ ' + hhmm(), 6000);
    if (!auto) flash('Comentarios enviados');
  } catch (e) { if (!auto) flash('No se pudieron enviar los comentarios'); }
}
function scheduleSend() { clearTimeout(sendT); sendT = setTimeout(() => sendComments(true), 2000); }
async function pollReplies() {
  if (viewBefore) return;
  try {
    const r = await fetch('/api/replies?t=' + encodeURIComponent(TOKEN));
    if (!r.ok) return;
    const d = await r.json();
    if (applyReplies(allThreads(), d)) {
      setStatus('Respuesta de Claude ' + hhmm(), 8000);
      render();
      const ae = document.activeElement;
      if (peekOpen && curNode && !popEl && !(ae && /TEXTAREA|INPUT/.test(ae.tagName))) openPeek(curNode, curNum, true, curTree);
    }
  } catch (e) { /* sin servidor */ }
}
function threadsChanged(n) {
  render();
  if (peekOpen && curNode && curNode.id === n.id) openPeek(curNode, curNum, true, curTree);
}
function textNodes(c) {
  const w = document.createTreeWalker(c, NodeFilter.SHOW_TEXT), out = [];
  let o = 0, t;
  while ((t = w.nextNode())) { out.push({ node: t, start: o, end: o + t.data.length }); o += t.data.length; }
  return { list: out, full: out.map((x) => x.node.data).join('') };
}
function wrapRange(c, start, end, cid) {
  const segs = [];
  textNodes(c).list.forEach((x) => {
    const s = Math.max(start, x.start), e = Math.min(end, x.end);
    if (e > s) segs.push([x.node, s - x.start, e - x.start]);
  });
  segs.reverse().forEach(([node, s, e]) => {
    const rg = document.createRange(); rg.setStart(node, s); rg.setEnd(node, e);
    const m = document.createElement('mark'); m.className = 'ic'; m.dataset.cid = cid;
    rg.surroundContents(m);
  });
  return segs.length > 0;
}
function anchorOne(pk, t) {
  const c = [...pk.querySelectorAll('[data-field]')].find((x) => x.dataset.field === t.field);
  if (!c || !t.quote) return false;
  const full = textNodes(c).full;
  const i = full.indexOf((t.prefix || '') + t.quote + (t.suffix || ''));
  const start = i >= 0 ? i + (t.prefix || '').length : full.indexOf(t.quote);
  if (start < 0) return false;
  const ok = wrapRange(c, start, start + t.quote.length, t.id);
  if (ok) c.querySelectorAll('mark.ic').forEach((m) => { if (m.dataset.cid === t.id) { if (t.resolved) m.classList.add('resolved'); if (t.unread) m.classList.add('unread'); } });
  return ok;
}
function hideBtn() { if (btnEl) { btnEl.remove(); btnEl = null; } }
function hidePop() { clearTimeout(hideT); if (popEl) { popEl.remove(); popEl = null; } }
function placePop(p, rect) {
  document.body.append(p);
  const w = p.offsetWidth, h = p.offsetHeight;
  p.style.left = Math.max(8, Math.min(innerWidth - w - 8, rect.left)) + 'px';
  const below = rect.bottom + 6;
  p.style.top = (below + h > innerHeight - 8 ? Math.max(8, rect.top - h - 6) : below) + 'px';
}
function newPop() { hidePop(); popEl = el('div', 'icpop'); return popEl; }
function sbtn(txt) { return el('button', 'icbtn', txt); }
function fmtAt(at) { try { return new Date(at).toLocaleString('es-AR', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }); } catch (e) { return ''; } }
function openNew(n, base, rect) {
  const pop = newPop();
  if (base.quote) pop.append(el('div', 'icq', base.quote.length > 140 ? base.quote.slice(0, 140) + '…' : base.quote));
  const ta = el('textarea'); ta.placeholder = 'Escribí un comentario…'; pop.append(ta);
  const row = el('div', 'icb'), cancel = sbtn('Cancelar'), ok = sbtn('Comentar'); ok.classList.add('main');
  cancel.onclick = hidePop;
  const send = () => {
    const text = ta.value.trim(); if (!text) return;
    const t = { id: newId('th-'), nodeId: n.id, messages: [{ by: 'user', text, at: new Date().toISOString() }], resolved: false };
    if (base.field) { t.field = base.field; t.quote = base.quote; t.prefix = base.prefix; t.suffix = base.suffix; }
    thr(n).push(t); hidePop(); threadsChanged(n); scheduleSend();
  };
  ok.onclick = send;
  ta.onkeydown = (e) => {
    if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); hidePop(); }
    else if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); }
  };
  row.append(cancel, ok); pop.append(row);
  placePop(pop, rect); ta.focus();
}
function showThread(n, tid, rect) {
  const t = thr(n).find((x) => x.id === tid); if (!t) return;
  if (popEl && popEl.dataset.cid === tid) return;
  const wasUnread = t.unread;
  if (wasUnread) { t.unread = false; render(); }
  const pop = newPop(); pop.dataset.cid = tid; pop.classList.add('thread');
  if (t.quote) pop.append(el('div', 'icq', t.quote.length > 140 ? t.quote.slice(0, 140) + '…' : t.quote));
  if (t.resolved) pop.append(el('div', 'resbanner', 'Resuelto'));
  t.messages.forEach((m) => {
    const box = el('div', 'msg ' + m.by), h = el('div', 'mh');
    h.append(el('span', 'av2', m.by === 'claude' ? 'C' : 'V'), el('b', '', m.by === 'claude' ? 'Claude' : 'Vos'), el('span', '', fmtAt(m.at)));
    box.append(h, el('div', 'ict', m.text)); pop.append(box);
  });
  pop.onmouseenter = () => clearTimeout(hideT);
  pop.onmouseleave = () => { if (!pop.dataset.pin) hideT = setTimeout(hidePop, 300); };
  pop.onfocusin = () => { pop.dataset.pin = '1'; };
  if (!readonly) {
    const ta = el('textarea'); ta.placeholder = 'Responder…'; ta.rows = 2; pop.append(ta);
    const row = el('div', 'icb'), del = sbtn('Eliminar'), res = sbtn(t.resolved ? 'Reabrir' : 'Resolver'), rep = sbtn('Responder'); rep.classList.add('main');
    const reply = () => {
      const text = ta.value.trim(); if (!text) return;
      t.messages.push({ by: 'user', text, at: new Date().toISOString() }); t.resolved = false;
      hidePop(); threadsChanged(n); scheduleSend();
      setTimeout(() => showThread(n, tid, rect), 0);
    };
    rep.onclick = reply;
    ta.onkeydown = (e) => {
      if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); hidePop(); }
      else if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); reply(); }
    };
    res.onclick = () => { t.resolved = !t.resolved; hidePop(); threadsChanged(n); scheduleSend(); };
    del.onclick = () => { const l = thr(n); l.splice(l.indexOf(t), 1); hidePop(); threadsChanged(n); scheduleSend(); };
    row.append(del, res, rep); pop.append(row);
  }
  placePop(pop, rect);
}
function openRowThread(n, rect) {
  curNode = n.id === (curNode && curNode.id) ? curNode : curNode;
  const rt = rowThread(n);
  if (rt) showThread(n, rt.id, rect); else if (!readonly) openNew(n, {}, rect);
}
let bodyEditing = false, diffView = false, bodyEditFor = null;
function acceptedProposal(info, n) { return typeof info.proposedBody === 'string' && n.change && n.change.type === 'edit' && n.change.accepted; }
function defaultBody(info, n) { return acceptedProposal(info, n) ? info.proposedBody : (info.body || ''); }
function shownBody(info, n) { return n.bodyEdit !== null && n.bodyEdit !== undefined ? n.bodyEdit : defaultBody(info, n); }
function bodyBlock(n, info, editable) {
  const wrap = el('div', 'bwrap');
  if (bodyEditFor !== n.id) { bodyEditing = false; diffView = false; bodyEditFor = n.id; }
  const hasEdit = n.bodyEdit !== null && n.bodyEdit !== undefined;
  const finalText = shownBody(info, n);
  const canDiff = (acceptedProposal(info, n) || hasEdit) && finalText.trim() !== (info.body || '').trim();
  if (!canDiff) diffView = false;
  if (bodyEditing && editable) {
    const ta = el('textarea', 'bmono'); ta.value = shownBody(info, n); ta.spellcheck = false;
    const prev = el('div', 'mdb bprev'); prev.innerHTML = md(ta.value);
    ta.oninput = () => { prev.innerHTML = md(ta.value); };
    const row = el('div', 'icb'), c = el('button', 'icbtn', 'Cancelar'), s = el('button', 'icbtn main', 'Guardar');
    c.onclick = () => { bodyEditing = false; refreshPeek(); };
    s.onclick = () => {
      const v = ta.value;
      if (v.trim() === defaultBody(info, n).trim()) delete n.bodyEdit; else n.bodyEdit = v;
      bodyEditing = false; persist(); refreshPeek();
    };
    ta.onkeydown = (e) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); bodyEditing = false; refreshPeek(); } };
    row.append(c, s);
    wrap.append(el('div', 'blabel', 'Markdown'), ta, row, el('div', 'blabel', 'Vista previa'), prev);
    setTimeout(() => ta.focus(), 0);
    return wrap;
  }
  const tb = el('div', 'btool');
  if (canDiff && !hasEdit) tb.append(el('span', 'bnote', 'Cuerpo propuesto'));
  if (hasEdit) tb.append(el('span', 'bnote bed', 'Cuerpo editado'));
  tb.append(el('span', 'sp'));
  if (canDiff) { const d = el('button', 'icbtn' + (diffView ? ' main' : ''), diffView ? 'Ver resultado' : 'Ver cambios'); d.onclick = () => { diffView = !diffView; refreshPeek(); }; tb.append(d); }
  if (hasEdit && editable) { const r = el('button', 'icbtn', '↺ Restaurar'); r.onclick = () => { delete n.bodyEdit; persist(); refreshPeek(); }; tb.append(r); }
  if (editable) { const e = el('button', 'icbtn', 'Editar'); e.onclick = () => { bodyEditing = true; refreshPeek(); }; tb.append(e); }
  wrap.append(tb);
  const mdb = el('div', 'mdb');
  const text = shownBody(info, n);
  if (diffView) { mdb.classList.add('diff'); mdb.innerHTML = diffHtml(info.body || '', finalText); }
  else {
    mdb.dataset.field = 'body';
    if (text && text.trim()) mdb.innerHTML = md(text); else mdb.append(el('div', 'nobody', n.children && n.children.length ? 'Sin contenido: el detalle está en sus sub-tareas' : 'Vacío'));
  }
  wrap.append(mdb);
  return wrap;
}
function startEditPeek(span, n) {
  const before = n.title;
  span.contentEditable = 'true'; span.focus();
  const rg = document.createRange(); rg.selectNodeContents(span);
  const sl = getSelection(); sl.removeAllRanges(); sl.addRange(rg);
  let closed = false;
  const end = (save) => {
    if (closed) return; closed = true;
    const v = span.textContent.replace(/\s+/g, ' ').trim();
    n.title = save && v ? v : before;
    refreshPeek();
  };
  span.onkeydown = (e) => {
    if (e.key === 'Enter') { e.preventDefault(); end(true); }
    else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); end(false); }
  };
  span.onblur = () => end(true);
}
function refreshPeek() {
  const n = curNode;
  render();
  if (n && peekOpen) openPeek(n, curNum, true, curTree);
}
function buildCsec(n, anchored) {
  const list = thr(n);
  if (!list.length) return null;
  const sec = el('div', 'csec');
  sec.append(el('h3', '', 'Comentarios'));
  list.forEach((t) => {
    const it = el('div', 'cit' + (t.resolved ? ' resolved' : ''));
    const q = el('div', 'icq', t.field ? t.quote + (t.field === 'body' ? '' : '  · ' + t.field) : 'Comentario de la tarea');
    if (t.unread) q.append(el('span', 'udot'));
    if (t.field && !anchored[t.id]) q.append(el('span', 'sinubicar', 'sin ubicar'));
    if (t.resolved) q.append(el('span', 'sinubicar', 'resuelto'));
    const last = t.messages[t.messages.length - 1] || { by: 'user', text: '' };
    it.append(q, el('div', 'ict', (last.by === 'claude' ? 'Claude: ' : '') + last.text), el('div', 'cnt', t.messages.length + (t.messages.length === 1 ? ' mensaje' : ' mensajes')));
    it.dataset.tid = t.id;
    it.onclick = () => showThread(n, t.id, it.getBoundingClientRect());
    sec.append(it);
  });
  return sec;
}
function onSelect() {
  if (!peekOpen || readonly) return;
  const s = getSelection();
  if (!s || !s.rangeCount || s.isCollapsed) { hideBtn(); return; }
  const r = s.getRangeAt(0);
  const near = (nd) => { const e = nd.nodeType === 1 ? nd : nd.parentElement; return e ? e.closest('[data-field]') : null; };
  const c = near(r.startContainer);
  if (!c || c !== near(r.endContainer) || !c.closest('.peek')) { hideBtn(); return; }
  const raw = r.toString(), q = raw.trim();
  if (!q) { hideBtn(); return; }
  const r2 = document.createRange(); r2.selectNodeContents(c); r2.setEnd(r.startContainer, r.startOffset);
  const start = r2.toString().length + (raw.length - raw.trimStart().length);
  const full = textNodes(c).full;
  const rect = r.getBoundingClientRect();
  pending = { field: c.dataset.field, quote: q, prefix: full.slice(Math.max(0, start - 30), start), suffix: full.slice(start + q.length, start + q.length + 30), rect: { left: rect.left, top: rect.top, bottom: rect.bottom } };
  hideBtn();
  btnEl = el('button', 'cmtbtn'); btnEl.innerHTML = SVG.cm + 'Comentar';
  btnEl.onmousedown = (e) => e.preventDefault();
  btnEl.onclick = () => { const p = pending; hideBtn(); getSelection().removeAllRanges(); openNew(curNode, p, p.rect); };
  document.body.append(btnEl);
  btnEl.style.left = Math.max(8, Math.min(innerWidth - 120, rect.left + rect.width / 2 - 50)) + 'px';
  btnEl.style.top = Math.max(8, rect.top - 40) + 'px';
}
document.addEventListener('mouseup', () => setTimeout(onSelect, 0));
document.addEventListener('keyup', (e) => { if (e.key.startsWith('Arrow') || e.key === 'Shift') onSelect(); });
document.addEventListener('mousedown', (e) => { if (btnEl && !btnEl.contains(e.target)) hideBtn(); if (popEl && !popEl.contains(e.target) && !e.target.closest('mark.ic')) hidePop(); if (menuEl && !menuEl.contains(e.target) && !e.target.closest('.pv.ed')) hideMenu(); });
setInterval(pollReplies, 10000);
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && peekOpen) { e.preventDefault(); closePeek(); } });


/* ---- vista: antes/despues, barra lateral, filtros, busqueda, panel de comentarios ---- */
let viewBefore = false, afterTrees = null, baseReadonly = false, filterOn = false, sQuery = '', panelOpen = false, cfilter = 'all', notesEl = null, RES = {}, RESAT = null, RESJ = '', statPin = 0, lookOpen = true;
const T = () => (viewBefore && afterTrees ? afterTrees : state.trees);
function hhmm(d) { return (d || new Date()).toLocaleTimeString('es-AR', { hour: '2-digit', minute: '2-digit' }); }
function setStatus(msg, pin) {
  const e = $('#stat'); if (!e) return;
  if (!pin && Date.now() < statPin) return;
  if (pin) statPin = Date.now() + pin;
  e.textContent = msg;
}
function buildBefore() {
  const trees = JSON.parse(JSON.stringify(D.trees || []));
  trees.forEach((t) => {
    t.editable = false; t.zero = false;
    const clean = (list) => list.filter((n) => !String(n.id).startsWith('new-')).map((n) => { n.children = clean(n.children || []); n.change = null; return n; });
    t.nodes = clean(t.nodes);
    prep(t.nodes);
    walkNodes(t.nodes, (n) => { n._saved = n.number; n.origTitle = n.title; });
  });
  return trees;
}
function setView(b) {
  if (b === viewBefore) return;
  closePeek(); hidePop(); hideMenu();
  if (b) { baseReadonly = readonly; afterTrees = state.trees; state.trees = buildBefore(); readonly = true; viewBefore = true; }
  else { state.trees = afterTrees; afterTrees = null; readonly = baseReadonly; viewBefore = false; }
  render();
}
function relevantSelf(n) {
  return thr(n).length > 0 || !!n.change || hasPropEdits(n) || (n.bodyEdit !== null && n.bodyEdit !== undefined) ||
    (n.origTitle !== undefined && n.title !== n.origTitle) || !!(n.number && n._num && n._num !== n.number);
}
function relevantDeep(n) { return relevantSelf(n) || n.children.some(relevantDeep); }
function nodeText(n) {
  const i = ORIG[n.id] || n;
  return (n.title + '\n' + (n.bodyEdit || i.proposedBody || '') + '\n' + (i.body || '')).toLowerCase();
}
function matchNode(n) { return !sQuery || nodeText(n).includes(sQuery); }
function titleEl(n) {
  const t = el('span', 'title');
  if (!sQuery) { t.textContent = n.title; return t; }
  const low = n.title.toLowerCase(); let i = 0, k;
  while ((k = low.indexOf(sQuery, i)) >= 0) {
    t.append(document.createTextNode(n.title.slice(i, k)));
    t.append(el('mark', 'sm', n.title.slice(k, k + sQuery.length)));
    i = k + sQuery.length;
  }
  t.append(document.createTextNode(n.title.slice(i)));
  return t;
}
function resKey(k, id) { return (k || '*') + '|' + id; }
function resItem(treeKey, id) { return RES[resKey(treeKey, id)] || RES[resKey('*', id)]; }
function resTag(treeKey, n) {
  const it = resItem(treeKey, n.id); if (!it) return null;
  const a = it.url ? el('a') : el('span');
  a.className = 'tag ' + (it.ok ? 'new' : 'archive');
  a.textContent = it.ok ? '✓ aplicado' : '✗ no se aplicó';
  if (it.why) a.title = it.why;
  if (it.url) { a.href = safeUrl(it.url); a.target = '_blank'; a.rel = 'noopener'; a.onclick = (e) => e.stopPropagation(); }
  return a;
}
function resCounts(key) {
  let ok = 0, bad = 0;
  Object.keys(RES).forEach((k) => { const it = RES[k]; if (key === null || it._tree === key) { if (it.ok) ok++; else bad++; } });
  return [ok, bad];
}
async function pollResults() {
  try {
    const r = await fetch('/api/results?t=' + encodeURIComponent(TOKEN));
    if (!r.ok) return;
    const d = await r.json();
    const j = JSON.stringify(d || {});
    const ms = Array.isArray(d && d.messages) ? d.messages : [];
    if (!d || !Array.isArray(d.items) || !(d.items.length || ms.length) || j === RESJ) return;
    RESJ = j; RES = {}; RESAT = d.at || null; RESM = {};
    ms.forEach((x) => { if (x && x.id !== undefined) RESM[x.id] = x; });
    d.items.forEach((it) => {
      const f = findNode(it.treeKey, it.nodeId);
      RES[resKey(it.treeKey || (f && T()[f.ti].key), it.nodeId)] = Object.assign({}, it, { _tree: it.treeKey || (f ? T()[f.ti].key : null) });
    });
    render();
    setStatus('Resultados de Claude ' + hhmm(), 8000);
  } catch (e) { /* sin servidor */ }
}
function findNode(treeKey, nodeId) {
  const trees = T();
  for (let i = 0; i < trees.length; i++) {
    if (treeKey && trees[i].key !== treeKey) continue;
    let f = null; walkNodes(trees[i].nodes, (n) => { if (!f && n.id === nodeId) f = n; });
    if (f) return { ti: i, n: f };
  }
  return null;
}
function expandTo(list, id) {
  for (const n of list) { if (n.id === id) return true; if (expandTo(n.children, id)) { n.collapsed = false; return true; } }
  return false;
}
function focusThread(n, t) {
  const pk = $('.peek'); if (!pk) return;
  const target = pk.querySelector('mark.ic[data-cid="' + t.id + '"]') || [...pk.querySelectorAll('.cit')].find((x) => x.dataset.tid === t.id);
  if (!target) return;
  target.scrollIntoView({ block: 'center' });
  showThread(n, t.id, target.getBoundingClientRect());
}
function gotoNode(ti, n, thread) {
  if (viewBefore) setView(false);
  active = ti; filterOn = false; $('#fbtn').classList.remove('on');
  expandTo(state.trees[ti].nodes, n.id);
  render();
  setTimeout(() => {
    const row = document.querySelector('.row[data-id="' + n.id + '"]');
    if (row) { row.scrollIntoView({ block: 'center', behavior: 'smooth' }); row.classList.add('flash'); setTimeout(() => row.classList.remove('flash'), 1700); }
    setTimeout(() => {
      openPeek(n, readonly ? n._saved : n._num, false, state.trees[ti]);
      if (thread) setTimeout(() => focusThread(n, thread), 380);
    }, 350);
  }, 60);
}
function lookBox() {
  const d = el('details', 'look'); d.open = lookOpen;
  d.ontoggle = () => { lookOpen = d.open; };
  d.append(el('summary', '', 'Qué mirar'));
  const ol = el('ol');
  D.look.forEach((it) => {
    const li = el('li');
    const f = it.nodeId ? findNode(it.treeKey, it.nodeId) : null;
    if (f) { const a = el('a', '', it.text); a.onclick = () => gotoNode(f.ti, f.n); li.append(a); }
    else li.textContent = it.text;
    ol.append(li);
  });
  d.append(ol);
  return d;
}
function buildNotes() {
  const box = el('div', 'notes');
  const lab = el('div', 'nlabel'); lab.append(document.createTextNode('Notas para Claude'), el('span', 'udot nd'));
  const ta = el('textarea'); ta.rows = 3; ta.placeholder = 'Escribí lo que quieras: preguntas, qué mover, ideas…';
  ta.oninput = () => {
    const v = ta.value; let g = state.general;
    if (!g) { if (!v.trim()) return; g = state.general = { id: 'general', nodeId: null, messages: [], resolved: false }; }
    if (g.messages[0] && g.messages[0].by === 'user') g.messages[0].text = v;
    else g.messages.unshift({ by: 'user', text: v, at: new Date().toISOString() });
    if (!v.trim() && g.messages.length === 1) state.general = null;
    persist(); updateTop();
  };
  const rep = el('div', 'nrep');
  box.append(lab, ta, rep);
  box._ta = ta; box._rep = rep; box._lab = lab;
  box.onfocusin = () => { const g = state.general; if (g && g.unread) { g.unread = false; persist(); updateNotes(); updateTop(); } };
  return box;
}
function updateNotes() {
  const b = notesEl, g = state.general;
  const first = g && g.messages[0] && g.messages[0].by === 'user' ? g.messages[0].text : '';
  if (document.activeElement !== b._ta) b._ta.value = first;
  b._ta.disabled = readonly;
  b._lab.querySelector('.nd').style.display = g && g.unread ? 'inline-block' : 'none';
  if (b._rep.contains(document.activeElement)) return;
  b._rep.textContent = '';
  if (!g) return;
  g.messages.slice(1).forEach((m) => {
    const box = el('div', 'msg ' + m.by), h = el('div', 'mh');
    h.append(el('span', 'av2', m.by === 'claude' ? 'C' : 'V'), el('b', '', m.by === 'claude' ? 'Claude' : 'Vos'), el('span', '', fmtAt(m.at)));
    box.append(h, el('div', 'ict', m.text)); b._rep.append(box);
  });
  if (g.messages.length > 1 && !readonly) {
    const ta = el('textarea'); ta.rows = 2; ta.placeholder = 'Responder…';
    const row = el('div', 'icb'), ok = sbtn('Responder'); ok.classList.add('main');
    const send = () => { const t = ta.value.trim(); if (!t) return; g.messages.push({ by: 'user', text: t, at: new Date().toISOString() }); persist(); scheduleSend(); updateNotes(); };
    ok.onclick = send;
    ta.onkeydown = (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); } else if (e.key === 'Escape') { e.stopPropagation(); } };
    row.append(ok); b._rep.append(ta, row);
  }
}
/* ---- reuniones: ambiguedades, mensajes y listas de solo lectura ---- */
let ambEls = {}, msgEls = {}, roEls = [], ambSecEl = null, msgSecEl = null, RESM = {};
function extraInit() {
  state.amb = {}; state.msgs = {};
  (D.ambiguities || []).forEach((a) => { state.amb[a.id] = { thread: null }; });
  (D.messages || []).forEach((m) => { state.msgs[m.id] = { accepted: m.accepted !== false, text: m.text || '', thread: null }; });
}
function ambThread(id) { return state.amb[id] ? state.amb[id].thread : null; }
function msgThread(id) { return state.msgs[id] ? state.msgs[id].thread : null; }
function extraThreads() {
  const out = [];
  (D.ambiguities || []).forEach((a) => { const t = ambThread(a.id); if (t && t.messages.length) out.push({ label: 'Ambigüedad ' + (a.letter || ''), t, el: () => ambEls[a.id] }); });
  (D.messages || []).forEach((m) => { const t = msgThread(m.id); if (t && t.messages.length) out.push({ label: 'Mensaje para ' + (m.to || ''), t, el: () => msgEls[m.id] }); });
  return out;
}
function cleanX(t) {
  return { id: t.id, nodeId: null, ambId: t.ambId, msgId: t.msgId, messages: t.messages.map((m) => ({ by: m.by, text: m.text, at: m.at })), resolved: !!t.resolved };
}
function ambPayload() {
  return (D.ambiguities || []).map((a) => {
    const t = ambThread(a.id), us = t ? t.messages.filter((m) => m.by === 'user') : [];
    return { id: a.id, answer: us.length ? us[us.length - 1].text : '', thread: t && t.messages.length ? cleanX(t) : null };
  });
}
function msgPayload() {
  return (D.messages || []).map((m) => {
    const st = state.msgs[m.id], t = st.thread;
    return { id: m.id, to: m.to || '', channel: m.channel || '', accepted: !!st.accepted, text: st.text, thread: t && t.messages.length ? cleanX(t) : null };
  });
}
function extraFromPrior(p) {
  (p.ambiguities || []).forEach((x) => {
    if (!state.amb[x.id]) return;
    state.amb[x.id].thread = x.thread || (x.answer ? { id: 'amb-' + x.id, nodeId: null, ambId: x.id, messages: [{ by: 'user', text: x.answer, at: '' }], resolved: false } : null);
  });
  (p.messages || []).forEach((x) => {
    const s = state.msgs[x.id]; if (!s) return;
    s.accepted = x.accepted !== false;
    if (typeof x.text === 'string') s.text = x.text;
    s.thread = x.thread || null;
  });
}
function extraSnap() {
  const amb = {}, msgs = {};
  (D.ambiguities || []).forEach((a) => { const t = ambThread(a.id); if (t) amb[a.id] = JSON.parse(JSON.stringify(t)); });
  (D.messages || []).forEach((m) => { const st = state.msgs[m.id]; msgs[m.id] = { a: !!st.accepted, x: st.text, o: djb(String(m.text || '')), th: st.thread ? JSON.parse(JSON.stringify(st.thread)) : null }; });
  return { amb, msgs };
}
function extraRestore(saved) {
  if (saved.amb) Object.keys(state.amb).forEach((id) => { const t = saved.amb[id]; if (t && Array.isArray(t.messages)) state.amb[id].thread = t; });
  if (saved.msgs) (D.messages || []).forEach((m) => {
    const s = saved.msgs[m.id]; if (!s) return;
    if (s.o === djb(String(m.text || ''))) { state.msgs[m.id].accepted = s.a !== false; if (typeof s.x === 'string') state.msgs[m.id].text = s.x; }
    if (s.th && Array.isArray(s.th.messages)) state.msgs[m.id].thread = s.th;
  });
}
function tbCreate(getT, make, ph, rows, label) {
  const wrap = el('div', 'nrep tbx');
  const lab = el('div', 'nlabel'); lab.append(document.createTextNode(label), el('span', 'udot nd'));
  const ta = el('textarea'); ta.rows = rows; ta.placeholder = ph;
  const rep = el('div', 'nrep');
  ta.oninput = () => {
    const v = ta.value; let g = getT();
    if (!g) { if (!v.trim()) return; g = make(); }
    if (g.messages[0] && g.messages[0].by === 'user') g.messages[0].text = v;
    else g.messages.unshift({ by: 'user', text: v, at: new Date().toISOString() });
    if (!v.trim() && g.messages.length === 1) g.messages = [];
    persist(); updateTop();
  };
  ta.onblur = () => { const g = getT(); if (g && g.messages.length) scheduleSend(); };
  wrap.onfocusin = () => { const g = getT(); if (g && g.unread) { g.unread = false; persist(); tbUpdate(wrap); updateTop(); } };
  wrap.append(lab, ta, rep);
  wrap._ta = ta; wrap._rep = rep; wrap._lab = lab; wrap._get = getT;
  return wrap;
}
function tbUpdate(b) {
  const g = b._get();
  const first = g && g.messages[0] && g.messages[0].by === 'user' ? g.messages[0].text : '';
  if (document.activeElement !== b._ta) b._ta.value = first;
  b._ta.disabled = readonly;
  b._lab.querySelector('.nd').style.display = g && g.unread ? 'inline-block' : 'none';
  if (b._rep.contains(document.activeElement)) return;
  b._rep.textContent = '';
  if (!g) return;
  g.messages.slice(1).forEach((m) => {
    const box = el('div', 'msg ' + m.by), h = el('div', 'mh');
    h.append(el('span', 'av2', m.by === 'claude' ? 'C' : 'V'), el('b', '', m.by === 'claude' ? 'Claude' : 'Vos'), el('span', '', fmtAt(m.at)));
    box.append(h, el('div', 'ict', m.text)); b._rep.append(box);
  });
  if (g.messages.length > 1 && !readonly) {
    const ta = el('textarea'); ta.rows = 2; ta.placeholder = 'Responder…';
    const row = el('div', 'icb'), ok = sbtn('Responder'); ok.classList.add('main');
    const send = () => { const t = ta.value.trim(); if (!t) return; g.messages.push({ by: 'user', text: t, at: new Date().toISOString() }); persist(); scheduleSend(); tbUpdate(b); updateTop(); };
    ok.onclick = send;
    ta.onkeydown = (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); } else if (e.key === 'Escape') { e.stopPropagation(); } };
    row.append(ok); b._rep.append(ta, row);
  }
}
function buildAmb(a) {
  const box = el('div', 'amb');
  const h = el('div', 'ambh'); h.append(el('span', 'ambl', a.letter || '?'), el('div', 'ambt', a.text || ''));
  box.append(h);
  if (a.assumed) box.append(el('div', 'ambs', 'Supuse: ' + a.assumed));
  const aff = el('div', 'ambs'); box.append(aff);
  const tb = tbCreate(() => ambThread(a.id), () => (state.amb[a.id].thread = { id: 'amb-' + a.id, nodeId: null, ambId: a.id, messages: [], resolved: false }),
    'Tu respuesta, o lo que quieras preguntarle a Claude…', 2, 'Tu respuesta');
  box.append(tb);
  box._a = a; box._aff = aff; box._tb = tb;
  return box;
}
function updateAmb(box) {
  const a = box._a, aff = box._aff; aff.textContent = '';
  const ids = a.affects || [];
  aff.style.display = ids.length ? '' : 'none';
  if (ids.length) {
    aff.append(document.createTextNode('De esto depende: '));
    ids.forEach((id) => {
      const f = findNode(null, id);
      if (f) { const x = el('a', '', f.n.title); x.onclick = () => gotoNode(f.ti, f.n); aff.append(x); }
      else aff.append(el('span', '', String(id) + ' '));
    });
    aff.append(document.createTextNode('(no se carga hasta que esto esté respondido)'));
  }
  tbUpdate(box._tb);
}
function buildMsg(m) {
  const box = el('div', 'msgbox');
  const h = el('div', 'msgh');
  const rs = el('span', 'resm');
  h.append(el('b', '', 'Para ' + (m.to || '')), el('span', 'chan', m.channel || ''), rs, el('span', 'spacer'));
  const acc = el('span', 'acc'), ba = el('button', '', 'Aceptar'), br = el('button', '', 'Rechazar');
  const cp = el('button', 'icbtn', 'Copiar');
  cp.onclick = () => { const t = state.msgs[m.id].text; const done = () => flash('Texto copiado'); if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t).then(done, () => { fallbackCopy(t); done(); }); else { fallbackCopy(t); done(); } };
  acc.append(ba, br); h.append(cp); if (!m.noAccept) h.append(acc); box.append(h);
  if (m.why) box.append(el('div', 'msgwhy', m.why));
  const ta = el('textarea', 'mtext');
  ta.oninput = () => { state.msgs[m.id].text = ta.value; persist(); };
  ba.onclick = () => { state.msgs[m.id].accepted = true; render(); };
  br.onclick = () => { state.msgs[m.id].accepted = false; render(); };
  const tb = tbCreate(() => msgThread(m.id), () => (state.msgs[m.id].thread = { id: 'msg-' + m.id, nodeId: null, msgId: m.id, messages: [], resolved: false }),
    'Comentario para Claude sobre este mensaje…', 2, 'Comentarios');
  box.append(ta, tb);
  box._m = m; box._ta = ta; box._ba = ba; box._br = br; box._tb = tb; box._rs = rs;
  return box;
}
function updateMsg(box) {
  const st = state.msgs[box._m.id];
  if (document.activeElement !== box._ta) box._ta.value = st.text;
  box._ta.disabled = readonly;
  box._ba.className = st.accepted ? 'on' : ''; box._br.className = st.accepted ? '' : 'on';
  box._ba.disabled = box._br.disabled = readonly;
  box.classList.toggle('rej', !st.accepted);
  const r = RESM[box._m.id], rs = box._rs;
  rs.textContent = '';
  if (r) {
    const a = r.url ? el('a') : el('span');
    a.className = 'tag ' + (r.ok ? 'new' : 'archive');
    a.textContent = r.ok ? '✓ enviado' : '✗ no se envió';
    if (r.why) a.title = r.why;
    if (r.url) {
      a.href = safeUrl(r.url); a.target = '_blank'; a.rel = 'noopener';
      if (/^slack:\/\//i.test(r.url)) a.onclick = (e) => { e.preventDefault(); const go = () => { window.location.href = r.url; }; fetch('/api/open?t=' + encodeURIComponent(TOKEN), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ url: r.url }) }).then((x) => { if (!x.ok) go(); }).catch(go); };
    }
    rs.append(a);
  }
  tbUpdate(box._tb);
}
function renderUnread(slot) {
  const us = D.unreadSources || [];
  if (!us.length) return;
  const box = el('div', 'callout unread-src');
  box.append(el('span', 'em', '⚠️'));
  const col = el('div'); col.append(el('div', 'nlabel', 'Fuentes que no se pudieron leer'));
  us.forEach((l) => col.append(el('p', '', l)));
  box.append(col); slot.append(box);
}
function renderAmbs(slot) {
  const as = D.ambiguities || [];
  if (!as.length) return;
  const sec = el('div', 'ambsec'); ambSecEl = sec;
  sec.append(el('div', 'sech', 'Ambigüedades'));
  sec.append(el('p', 'hint', 'Lo que depende de una ambigüedad sin respuesta no se carga.'));
  as.forEach((a) => { let b = ambEls[a.id]; if (!b) b = ambEls[a.id] = buildAmb(a); updateAmb(b); sec.append(b); });
  slot.append(sec);
}
function renderExtras(c) {
  const ms = D.messages || [];
  if (ms.length) {
    const sec = el('div', 'msgsec'); msgSecEl = sec;
    sec.append(el('div', 'sech', 'Mensajes'));
    sec.append(el('p', 'hint', 'Editá el texto de cada mensaje. Rechazar lo saca del envío.'));
    ms.forEach((m) => { let b = msgEls[m.id]; if (!b) b = msgEls[m.id] = buildMsg(m); updateMsg(b); sec.append(b); });
    c.append(sec);
  }
  (D.readonly || []).forEach((g, i) => {
    let d = roEls[i];
    if (!d) {
      d = roEls[i] = el('details', 'rosec');
      d.append(el('summary', '', (g.label || '') + ' (' + (g.items || []).length + ')'));
      const ul = el('ul'); (g.items || []).forEach((t) => ul.append(el('li', '', t))); d.append(ul);
    }
    c.append(d);
  });
}
function jumpItem(nav, label, cnt, get) {
  const b = el('button', 'sitem');
  b.append(svg('', SVG.cm), el('span', 'slab', label), el('span', 'scnt', String(cnt)));
  b.onclick = () => { const e = get(); if (e) e.scrollIntoView({ block: 'start', behavior: 'smooth' }); };
  nav.append(b);
}
function panelItems() {
  const out = [];
  T().forEach((tr, ti) => { assignT(tr); walkNodes(tr.nodes, (n) => thr(n).forEach((t) => out.push({ tr, ti, n, t }))); });
  return out;
}
function updateTop() {
  const items = panelItems();
  const xt = extraThreads();
  const open = items.filter((x) => !x.t.resolved).length + (state.general && !state.general.resolved ? 1 : 0) + xt.filter((x) => !x.t.resolved).length;
  $('#ccount').textContent = open ? String(open) : '';
  $('#cdot').style.display = items.some((x) => x.t.unread) || (state.general && state.general.unread) || xt.some((x) => x.t.unread) ? 'block' : 'none';
  $('#cbtn').classList.toggle('on', panelOpen);
  $('#vseg').querySelectorAll('button').forEach((b) => b.classList.toggle('on', (b.dataset.v === 'antes') === viewBefore));
  $('#fbtn').classList.toggle('on', filterOn);
}
function cardEl(it, label, onclick) {
  const c = el('div', 'ccard');
  const t = it.t;
  if (t.quote) { const q = el('div', 'icq', t.quote.length > 120 ? t.quote.slice(0, 120) + '…' : t.quote); if (t.unread) q.append(el('span', 'udot')); c.append(q); }
  else if (t.unread) c.append(el('span', 'udot'));
  t.messages.slice(-2).forEach((m) => {
    const d = el('div', 'cm2'); d.append(el('b', '', m.by === 'claude' ? 'Claude' : 'Vos'), document.createTextNode(m.text.length > 160 ? m.text.slice(0, 160) + '…' : m.text));
    c.append(d);
  });
  c.onclick = onclick;
  return c;
}
function buildPanel(keep) {
  const root = $('#peekroot');
  const prev = keep && root.querySelector('.peek') ? root.querySelector('.peek').scrollTop : 0;
  root.textContent = ''; peekOpen = false; panelOpen = true;
  const bg = el('div', 'peekbg'); bg.onclick = closePeek;
  const pk = el('div', 'peek in cpanel');
  const bar = el('div', 'pbar');
  bar.append(el('b', '', 'Comentarios'), el('span', 'sp'));
  const cp = el('button', 'icbtn', 'Copiar notas'); cp.onclick = copyNotes; bar.append(cp);
  const x = el('button', 'pclose', '✕'); x.onclick = closePeek; bar.append(x);
  const chips = el('div', 'chips');
  [['all', 'Todos'], ['unread', 'Sin leer'], ['open', 'Abiertos'], ['resolved', 'Resueltos']].forEach(([k, l]) => {
    const c = el('button', 'chip' + (cfilter === k ? ' on' : ''), l); c.onclick = () => { cfilter = k; buildPanel(false); }; chips.append(c);
  });
  const body = el('div', 'pbody');
  const items = panelItems();
  const pass = (t) => cfilter === 'unread' ? !!t.unread : cfilter === 'resolved' ? !!t.resolved : !t.resolved;
  const g = state.general;
  if (g && g.messages.length && (cfilter === 'resolved' ? g.resolved : cfilter === 'unread' ? g.unread : !g.resolved)) {
    body.append(el('div', 'cgrp', 'General'));
    body.append(cardEl({ t: g }, '', () => { closePeek(); if (notesEl) { notesEl.scrollIntoView({ block: 'center', behavior: 'smooth' }); notesEl._ta.focus(); } }));
  }
  const xt = extraThreads().filter((x) => pass(x.t));
  if (xt.length) {
    body.append(el('div', 'cgrp', 'Ambigüedades y mensajes'));
    xt.forEach((x) => {
      body.append(el('div', 'ctask', x.label));
      body.append(cardEl({ t: x.t }, '', () => { closePeek(); const e = x.el(); if (e) { e.scrollIntoView({ block: 'center', behavior: 'smooth' }); const ta = e.querySelector('textarea'); if (ta) ta.focus(); } }));
    });
  }
  const groups = (list, host) => {
    let lastTree = null, lastNode = null;
    list.forEach((it) => {
      if (it.ti !== lastTree) { host.append(el('div', 'cgrp', it.tr.label || it.tr.key)); lastTree = it.ti; lastNode = null; }
      if (it.n !== lastNode) {
        const h = el('div', 'ctask', (it.n._num ? it.n._num + ' ' : '') + it.n.title);
        h.onclick = () => gotoNode(it.ti, it.n); host.append(h); lastNode = it.n;
      }
      host.append(cardEl(it, '', () => gotoNode(it.ti, it.n, it.t)));
    });
  };
  const main = items.filter((x) => pass(x.t));
  groups(main, body);
  if (!main.length && !xt.length && !(g && g.messages.length)) body.append(el('div', 'nobody', 'No hay comentarios.'));
  if (cfilter === 'all') {
    const res = items.filter((x) => x.t.resolved);
    if (res.length) {
      const d = el('details'); d.append(el('summary', '', 'Resueltos (' + res.length + ')'));
      groups(res, d); body.append(d);
    }
  }
  pk.append(bar, chips, body);
  root.append(bg, pk);
  pk.scrollTop = prev;
}
function openPanel() { closePeek(); hidePop(); buildPanel(false); updateTop(); }
function copyNotes() {
  const L = [], g = state.general;
  const who = (m) => (m.by === 'claude' ? 'Claude: ' : 'Vos: ') + m.text;
  if (g && g.messages.length && !g.resolved) { L.push('Notas para Claude:'); g.messages.forEach((m) => L.push(who(m))); L.push(''); }
  extraThreads().filter((x) => !x.t.resolved).forEach((x) => { L.push('[' + x.label + ']'); x.t.messages.forEach((m) => L.push('  ' + who(m))); L.push(''); });
  panelItems().filter((x) => !x.t.resolved).forEach((x) => {
    L.push('[' + (x.tr.label || x.tr.key) + '] ' + (x.n._num ? x.n._num + ' ' : '') + x.n.title);
    if (x.t.quote) L.push('  «' + x.t.quote + '»');
    x.t.messages.forEach((m) => L.push('  ' + who(m)));
    L.push('');
  });
  const txt = L.join('\n').trim();
  const done = () => flash('Notas copiadas');
  if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).then(done, () => { fallbackCopy(txt); done(); });
  else { fallbackCopy(txt); done(); }
}
function fallbackCopy(txt) { const ta = document.createElement('textarea'); ta.value = txt; document.body.append(ta); ta.select(); try { document.execCommand('copy'); } catch (e) { /* nada */ } ta.remove(); }
function countNum(list, ro) { let c = 0; walkNodes(list, (n) => { if (ro ? n._saved : n._num) c++; }); return c; }
function renderSide() {
  const nav = $('#snav'); nav.textContent = '';
  const trees = state.trees, ro = viewBefore ? baseReadonly : readonly;
  trees.forEach((t, i) => {
    const tr = T()[i]; assignT(tr);
    const orig = (D.trees || [])[i];
    let before = 0; if (orig) walkNodes(orig.nodes, (n) => { if (n.number !== null && n.number !== undefined && !String(n.id).startsWith('new-')) before++; });
    const after = countNum(tr.nodes, ro);
    const b = el('button', 'sitem' + (i === active ? ' active' : ''));
    const nonum = tr.numbering === false;
    let acc = 0; walkNodes(tr.nodes, (n) => { if (!n.change || n.change.accepted) acc++; });
    b.append(svg('', SVG.list), el('span', 'slab', t.label || t.key), el('span', 'scnt', nonum ? String(acc) : before + ' → ' + after));
    let unread = false, changed = false;
    walkNodes(tr.nodes, (n) => { if (thr(n).some((x) => x.unread)) unread = true; if (n.change || hasPropEdits(n) || thr(n).length || (n.bodyEdit !== null && n.bodyEdit !== undefined)) changed = true; });
    const [ok, bad] = resCounts(t.key);
    if (ok + bad) { const r = el('span', 'sres'); r.textContent = (ok ? '✓' + ok : '') + (bad ? ' ✗' + bad : ''); r.style.color = bad ? '#d44c47' : '#448361'; b.append(r); }
    if (unread || changed) b.append(el('i', 'sdot' + (unread ? ' unread' : '')));
    b.onclick = () => { active = i; render(); };
    nav.append(b);
  });
  if (SPT) {
    const b = el('button', 'sitem' + (active === 'sp' ? ' active' : ''));
    b.append(svg('', SVG.list), el('span', 'slab', SPT.label || 'Tus tareas (SP)'), el('span', 'scnt', spState && spState.answered ? '✓' : ''));
    b.onclick = () => { active = 'sp'; render(); };
    nav.append(b);
  }
  if ((D.ambiguities || []).length) jumpItem(nav, 'Ambigüedades', D.ambiguities.length, () => ambSecEl);
  if ((D.messages || []).length) jumpItem(nav, 'Mensajes', D.messages.length, () => msgSecEl);
}
function legendHtml(c) {
  c.textContent = '';
  [['#448361', 'Nueva'], ['#d44c47', 'Se archiva'], ['#2383e2', 'Renombrada / cambia el cuerpo'], ['#cb912f', 'Número o edición propia']].forEach(([col, t]) => {
    const s = el('span', 'lg'); const sw = el('span', 'sw'); sw.style.background = col; s.append(sw, document.createTextNode(t)); c.append(s);
  });
  if (D.readAt) {
    const d = new Date(D.readAt);
    if (!isNaN(d)) c.append(el('span', 'fresh', 'Datos de Notion leídos el ' + d.toLocaleDateString('es-AR', { day: '2-digit', month: '2-digit' }) + ' a las ' + hhmm(d)));
  }
}
function setSide(open) {
  $('#app').classList.toggle('noside', !open);
  try { localStorage.setItem('vt:side', open ? '1' : '0'); } catch (e) { /* nada */ }
}
function allCollapse(flag) {
  const tr = state.trees[active]; if (!tr) return;
  walkNodes(tr.nodes, (n) => { if (n.children.length) n.collapsed = flag; });
  render();
}
function openMore(anchor) {
  hideMenu();
  const m = el('div', 'pmenu'); menuEl = m;
  [['Expandir todo', () => allCollapse(false)], ['Contraer todo', () => allCollapse(true)]].forEach(([l, f]) => {
    const it = el('div', 'mopt mi2', l); it.onclick = () => { hideMenu(); f(); }; m.append(it);
  });
  placePop(m, anchor.getBoundingClientRect());
}

function render() {
  persist();
  const slot = $('#infoslot');
  slot.textContent = '';
  if (D.info && D.info.length) {
    const box = el('div', 'callout');
    box.append(el('span', 'em', '💡'));
    const col = el('div');
    D.info.forEach((l) => col.append(el('p', '', l)));
    box.append(col);
    slot.append(box);
  }
  renderUnread(slot);
  renderAmbs(slot);
  if (D.look && D.look.length) slot.append(lookBox());
  if (!notesEl) notesEl = buildNotes();
  if (!readonly || state.general) { slot.append(notesEl); updateNotes(); }
  renderSide();
  legendHtml($('#legend'));
  const tabs = $('#tabs');
  tabs.textContent = '';
  state.trees.forEach((t, i) => {
    const b = el('button', 'tab' + (i === active ? ' active' : ''));
    b.append(svg('', SVG.list), document.createTextNode(t.label || t.key));
    b.onclick = () => { active = i; render(); };
    tabs.append(b);
  });
  if (SPT) {
    const b = el('button', 'tab' + (active === 'sp' ? ' active' : ''));
    b.append(svg('', SVG.list), document.createTextNode(SPT.label || 'Tus tareas (SP)'));
    b.onclick = () => { active = 'sp'; render(); };
    tabs.append(b);
  }
  const c = $('#content');
  c.textContent = '';
  const tree = state.trees[active];
  const spOn = active === 'sp';
  $('#vseg').style.display = spOn || (state.trees.length && state.trees.every((t) => t.numbering === false)) ? 'none' : '';
  $('#go').style.display = (readonly || finished) ? 'none' : '';
  $('#discard').style.display = (readonly || finished || spOn) ? 'none' : '';
  $('#sendc').style.display = (readonly || finished || spOn) ? 'none' : '';
  ['#fbtn', '#sbox', '#mbtn', '#legend'].forEach((q) => { $(q).style.display = spOn ? 'none' : ''; });
  document.querySelector('.page').classList.toggle('wide', spOn);
  c.hidden = spOn; $('#sptab').hidden = !spOn;
  if (spOn) { showSp(); updateTop(); return; }
  if (readonly && !finished && !viewBefore) c.append(el('div', 'note', 'Esta revisión ya se respondió. Se muestra de solo lectura.'));
  if (!tree) { renderExtras(c); updateTop(); return; }
  assignT(tree);
  if (RESAT || Object.keys(RES).length) {
    const [ok, bad] = resCounts(null);
    const when = RESAT && !isNaN(new Date(RESAT)) ? ' a las ' + hhmm(new Date(RESAT)) : '';
    c.append(el('div', 'banner', 'Aplicado' + when + ': ' + ok + ' ✓, ' + bad + ' ✗'));
  }
  c.append(el('p', 'hint', viewBefore ? 'Así estaba antes (solo lectura).' : tree.editable && !readonly && tree.numbering === false
    ? 'Arrastrá una fila para cambiarla de lugar o meterla dentro de otra tarea. Doble clic en el título para editarlo. Rechazar saca la tarea de lo que se carga.'
    : tree.editable && !readonly
    ? 'Arrastrá una fila: al tercio de arriba o de abajo la deja como hermana, al del medio la mete como última hija. Doble clic en el título para editarlo.'
    : 'Esta pestaña es de solo lectura.'));
  const host = el('div', 'tree');
  if (!tree.nodes.length) host.append(el('div', 'empty', 'Sin filas'));
  tree.nodes.forEach((n) => renderNode(tree, n, 0, host));
  c.append(host);
  renderExtras(c);
  updateTop();
  if (panelOpen) buildPanel(true);
  const old = $('.toast:not(.flash)'); if (old) old.remove();
  if (finished) c.append(el('div', 'toast', 'Listo, ya podés cerrar esta pestaña'));
}

function withIds(tree, edits) {
  const pe = JSON.parse(JSON.stringify(edits || {}));
  Object.keys(pe).forEach((k) => {
    const sc = (tree.schema || []).find((x) => x.name === k);
    if (sc && sc.type === 'person' && pe[k].to) { const o = (sc.options || []).find((x) => eq(x.name, pe[k].to)); if (o && o.id) pe[k].toId = o.id; }
  });
  return pe;
}
function flatten(tree) {
  assignT(tree);
  const out = [];
  (function walk(list, parentId) {
    list.forEach((n, i) => {
      out.push({
        id: n.id, title: n.title, number: n._num, oldNumber: n.number === undefined ? null : n.number,
        status: n.status || null, parentId, order: i,
        change: n.change ? Object.assign({ type: n.change.type, why: n.change.why || '', from: n.change.from || null, accepted: !!n.change.accepted }, n.change.label ? { label: n.change.label } : {}) : null,
        comment: ((rowThread(n) || { messages: [] }).messages[0] || { text: '' }).text,
        threads: thr(n).map((t) => cleanThread(n, t)),
        propEdits: withIds(tree, n.propEdits),
        bodyEdit: n.bodyEdit === undefined ? null : n.bodyEdit,
        inlineComments: inlineThreads(n).map((t) => ({ id: t.id, field: t.field, quote: t.quote, prefix: t.prefix, suffix: t.suffix, text: (t.messages[0] || {}).text || '', at: (t.messages[0] || {}).at })),
      });
      walk(n.children, n.id);
    });
  })(tree.nodes, null);
  const res = { key: tree.key, label: tree.label, nodes: out };
  if (tree.numbering === false) res.numbering = false;
  return res;
}
function rebuild(answer) {
  return answer.trees.map((t) => {
    const by = {}, roots = [];
    t.nodes.forEach((n) => { by[n.id] = { id: n.id, title: n.title, number: n.oldNumber, _saved: n.number, status: n.status, change: n.change, threads: n.threads || legacyThreads(n.id, n.comment, n.inlineComments), propEdits: n.propEdits || {}, bodyEdit: n.bodyEdit === undefined ? null : n.bodyEdit, children: [], _open: false, _o: n.order }; });
    t.nodes.forEach((n) => (n.parentId && by[n.parentId] ? by[n.parentId].children : roots).push(by[n.id]));
    const sort = (l) => { l.sort((a, b) => a._o - b._o); l.forEach((x) => sort(x.children)); };
    sort(roots);
    return { key: t.key, label: t.label, editable: false, numbering: t.numbering, nodes: roots };
  });
}

$('#sendc').onclick = () => sendComments(false);
$('#fbtn').onclick = () => { filterOn = !filterOn; render(); };
$('#sbtn').onclick = () => {
  const b = $('#sbox'); b.classList.toggle('open');
  if (b.classList.contains('open')) $('#sq').focus(); else { sQuery = ''; $('#sq').value = ''; render(); }
};
$('#sq').oninput = () => { sQuery = $('#sq').value.trim().toLowerCase(); render(); };
$('#sq').onkeydown = (e) => { if (e.key === 'Escape') { e.stopPropagation(); e.preventDefault(); $('#sq').value = ''; sQuery = ''; $('#sbox').classList.remove('open'); render(); } };
$('#cbtn').onclick = () => { if (panelOpen) closePeek(); else openPanel(); };
$('#mbtn').onclick = (e) => { e.stopPropagation(); openMore($('#mbtn')); };
$('#vseg').querySelectorAll('button').forEach((b) => { b.onclick = () => setView(b.dataset.v === 'antes'); });
$('#sclose').onclick = () => setSide(false);
$('#sopen').onclick = () => setSide(true);
$('#discard').onclick = (e) => { e.preventDefault(); discard(); };
function answerBody() {
  const body = { trees: state.trees.map(flatten), general: state.general && state.general.messages.length ? cleanGeneral() : null };
  if (D.ambiguities) body.ambiguities = ambPayload();
  if (D.messages) body.messages = msgPayload();
  return body;
}
const SPT = D.spTab || null;
let spState = null, spFrame = null, spNote = null, spLoading = false, spMsg = '';
async function spStatus() {
  try { spState = await (await fetch('/api/sptab?t=' + encodeURIComponent(TOKEN))).json(); }
  catch (e) { spState = { error: 'el servidor de la vista no responde' }; }
  return spState;
}
const SP_ASK = 'Falta responder esta pestaña: «Crear» (o «No crear nada») y después «Listo».';
async function showSp() {
  const box = $('#sptab');
  if (spFrame) { spNote.textContent = spMsg; spNote.hidden = !spMsg; return; }
  if (spLoading) return;
  spLoading = true;
  box.textContent = '';
  box.append(el('div', 'note', 'Abriendo «Tus tareas»…'));
  for (let i = 0; i < 60; i++) {
    const s = await spStatus();
    if (s.url || s.error) break;
    await new Promise((r) => setTimeout(r, 500));
  }
  box.textContent = '';
  spLoading = false;
  if (!spState || !spState.url) {
    box.append(el('div', 'note', 'No se pudo abrir «Tus tareas»: ' + ((spState && spState.error) || 'sin respuesta') + '. Volvé a abrir la página desde la plaquita.'));
    return;
  }
  spNote = el('div', 'spmsg', spMsg); spNote.hidden = !spMsg;
  spFrame = document.createElement('iframe');
  spFrame.title = SPT.label || 'Tus tareas (SP)';
  spFrame.src = spState.url;
  box.append(spNote, spFrame);
}
function askSp() { spMsg = SP_ASK; active = 'sp'; render(); }
$('#go').onclick = async () => {
  const b = $('#go'); b.disabled = true;
  try {
    if (SPT && !(await spStatus()).answered) { b.disabled = false; askSp(); return; }
    const r = await fetch('/api/answer?t=' + encodeURIComponent(TOKEN), {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(answerBody()),
    });
    if (r.status === 409 && SPT) {
      const j = await r.json().catch(() => ({}));
      if (j.needSp) { b.disabled = false; askSp(); return; }
    }
    if (!r.ok) throw new Error(r.status);
    spMsg = ''; finished = true; readonly = true; render();
  } catch (e) { b.disabled = false; alert('No se pudo guardar: ' + e.message); }
};

(async () => {
  $('#ptitle').textContent = D.title || 'Revisión';
  $('#crumb').textContent = D.title || 'Revisión';
  if (D.crumb) $('#crumb0').textContent = D.crumb;
  extraInit();
  let prior = null;
  try { prior = ((await (await fetch('/api/estado?t=' + encodeURIComponent(TOKEN))).json()) || {}).answer; } catch (e) { /* abierta como archivo */ }
  if (prior && prior.trees) { readonly = true; state.trees = rebuild(prior); state.general = prior.general || null; extraFromPrior(prior); }
  else { load(D.trees || []); restore(); }
  if (SPT && !state.trees.length) active = 'sp';
  if (SPT) spStatus().then(() => renderSide());
  try { if (localStorage.getItem('vt:side') === '0') $('#app').classList.add('noside'); } catch (e) { /* nada */ }
  render();
  pollReplies();
  pollResults();
  setInterval(pollResults, 10000);
})();
</script>
</body>
</html>
"""

def build_page(data: dict, stem: str = "") -> str:
    if not isinstance(data, dict) or not isinstance(data.get("trees"), list):
        raise ValueError("el JSON debe tener una lista 'trees'")
    for key in ("ambiguities", "messages"):
        items = data.get(key)
        if items is not None and (not isinstance(items, list) or not all(isinstance(x, dict) and str(x.get("id") or "").strip() for x in items)):
            raise ValueError(f"'{key}' debe ser una lista de objetos con 'id'")
        if items and len({str(x["id"]) for x in items}) != len(items):
            raise ValueError(f"'{key}' tiene ids repetidos")
    for key in ("readonly", "unreadSources"):
        if data.get(key) is not None and not isinstance(data[key], list):
            raise ValueError(f"'{key}' debe ser una lista")
    if data.get("spTab") is not None:
        st = data["spTab"]
        page = st.get("page") if isinstance(st, dict) else None
        if not isinstance(page, str) or not page.endswith(SP_SUFFIX + ".html"):
            raise ValueError(f"'spTab' debe ser {{\"page\": \"<...>{SP_SUFFIX}.html\"}}")
    title = str(data.get("title") or "Revisión")
    blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return PAGE.replace("__TITLE__", html.escape(title)).replace("__DATA__", blob).replace("__STEM__", json.dumps(stem).replace("<", "\\u003c"))


def cmd_page(args) -> int:
    src = Path(args.proposals)
    try:
        data = json.loads(src.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("spTab"), dict) and isinstance(data["spTab"].get("page"), str):
            sp_page = (src.parent / data["spTab"]["page"]).resolve()
            if not sp_page.is_file() or not sp_page.stat().st_size:
                raise ValueError(f"la página de «Tus tareas» no existe o está vacía: {sp_page}")
            data["spTab"] = dict(data["spTab"], page=str(sp_page))
        page = build_page(data, src.stem)
    except (OSError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    out = src.with_suffix(".html")
    out.write_text(page, encoding="utf-8")
    print(out)
    return 0


def load_data(path: Path) -> dict:
    m = DATA_RE.search(path.read_text(encoding="utf-8"))
    if not m:
        raise ValueError(f"{path} no es una página de vista_template.py")
    return json.loads(m.group(1).replace("<\\/", "</"))


def orca(*args, timeout=20):
    cmd = [os.environ.get("ORCA_CLI_COMMAND", "").strip() or "orca", *args, "--json"]
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        reply = json.loads(done.stdout or "{}")
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None
    return reply.get("result") if reply.get("ok") else None


def open_page(url):
    """Pestaña de Orca si corre dentro de Orca; si no, ventana de Chrome; si no, el navegador."""
    worktree = os.environ.get("ORCA_WORKTREE_ID", "").strip()
    if worktree or os.environ.get("TERM_PROGRAM") == "Orca":
        where = ["--worktree", f"id:{worktree}"] if worktree else []
        page_id = (orca("tab", "create", "--url", url, *where, timeout=40) or {}).get("browserPageId")
        if page_id:
            orca("tab", "switch", "--page", page_id, "--focus")
            return "pestaña de Orca", page_id
    if subprocess.run([OPEN_BIN, "-na", "Google Chrome", "--args", f"--app={url}"]).returncode == 0:
        return "ventana de Chrome", None
    subprocess.run([OPEN_BIN, url])
    return "navegador", None


def result_path(src: Path) -> Path:
    return src.with_name(src.stem + "-resultado.json")


def status_path(src: Path) -> Path:
    return src.with_name(src.stem + "-status.json")


def read_result(src: Path):
    p = result_path(src)
    if p.is_file() and p.stat().st_size:
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            return None
    return None


def comments_path(src: Path) -> Path:
    return src.with_name(src.stem + "-comentarios.json")


def replies_path(src: Path) -> Path:
    return src.with_name(src.stem + "-respuestas.json")


def save_comments(src: Path, body: dict) -> dict:
    """Escribe todos los hilos en <stem>-comentarios.json y suma una línea al .log."""
    threads = body.get("threads") if isinstance(body, dict) else None
    if not isinstance(threads, list):
        raise ValueError("falta 'threads'")
    at = datetime.now().astimezone().isoformat(timespec="seconds")
    comments_path(src).write_text(json.dumps({"at": at, "threads": threads}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    msgs = sum(len(t.get("messages") or []) for t in threads if isinstance(t, dict))
    with open(src.with_name(src.stem + "-comentarios.log"), "a", encoding="utf-8") as f:
        f.write(f"{at} threads={len(threads)} messages={msgs}\n")
    return {"ok": True, "at": at, "threads": len(threads)}


def read_replies(src: Path) -> dict:
    p = replies_path(src)
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {"replies": data.get("replies") or [], "resolve": data.get("resolve") or []}
    except (OSError, ValueError):
        pass
    return {"replies": [], "resolve": []}


def results_path(src: Path) -> Path:
    return src.with_name(src.stem + "-aplicado.json")


def read_results(src: Path) -> dict:
    try:
        data = json.loads(results_path(src).read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("items"), list):
            out = {"at": data.get("at"), "items": data["items"]}
            if isinstance(data.get("messages"), list):
                out["messages"] = data["messages"]
            return out
    except (OSError, ValueError):
        pass
    return {"at": None, "items": []}


def save_answer(src: Path, body: dict) -> dict:
    """Valida y escribe resultado + status. Lanza ValueError si el cuerpo no sirve."""
    trees = body.get("trees") if isinstance(body, dict) else None
    if not isinstance(trees, list) or not all(isinstance(t, dict) and isinstance(t.get("nodes"), list) for t in trees):
        raise ValueError("falta 'trees' con nodos")
    result = {"trees": trees}
    if isinstance(body.get("general"), dict):
        result["general"] = body["general"]
    for key in ("ambiguities", "messages"):
        items = body.get(key)
        if isinstance(items, list) and all(isinstance(x, dict) for x in items):
            result[key] = items
    result_path(src).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not result_path(src).stat().st_size:
        raise ValueError("el resultado quedó vacío")
    status = {"ok": True, "at": datetime.now().astimezone().isoformat(timespec="seconds")}
    status_path(src).write_text(json.dumps(status, ensure_ascii=False) + "\n", encoding="utf-8")
    return status


def sp_result_path(sp_page) -> Path:
    p = Path(sp_page)
    return p.with_name(p.stem + "-resultado.json")


def sp_answered(sp_page) -> bool:
    p = sp_result_path(sp_page)
    try:
        return p.is_file() and p.stat().st_size > 0 and isinstance(json.loads(p.read_text(encoding="utf-8")), dict)
    except (OSError, ValueError):
        return False


class SpChild:
    """`compromisos.py serve <page> --no-open` como hijo de la vista. Su primera línea de stdout es
    «Página abierta (sin abrir): <url>»; la URL va al iframe de la pestaña. Si el hijo terminó (después de
    «Crear» se cierra solo a los pocos segundos), se relanza al pedirlo: con la respuesta ya dada, la
    página de compromisos la muestra y no crea dos veces."""

    def __init__(self, page: str):
        self.page, self.proc, self.url, self.error = page, None, None, None
        self.lock = threading.Lock()

    def ensure(self) -> None:
        with self.lock:
            if self.proc is not None and self.proc.poll() is None:
                return
            self.url, self.error = None, None
            if not Path(COMPROMISOS).is_file():
                self.error = f"no está {COMPROMISOS}"
                return
            try:
                self.proc = subprocess.Popen([sys.executable, COMPROMISOS, "serve", self.page, "--no-open"],
                                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                             stderr=subprocess.DEVNULL, text=True, start_new_session=True)
            except OSError as e:
                self.error = str(e)
                return
            threading.Thread(target=self._read, args=(self.proc,), daemon=True).start()

    def _read(self, proc) -> None:
        first = True
        for line in proc.stdout:  # se sigue leyendo para que el caño nunca se llene
            if first:
                first = False
                m = READY_RE.match(line.strip())
                if m:
                    self.url = m.group(1)
                else:
                    self.error = "compromisos.py no dio la URL: " + line.strip()[:160]
        if first and proc is self.proc:
            self.error = f"compromisos.py terminó sin abrir la página (exit {proc.wait()})"

    def state(self) -> dict:
        answered = sp_answered(self.page)
        self.ensure()
        return {"url": self.url, "answered": answered, "error": self.error}

    def stop(self) -> None:
        p = self.proc
        if p is not None and p.poll() is None:
            p.terminate()
            try:
                p.wait(5)
            except subprocess.TimeoutExpired:
                p.kill()


def attach_sp(srv, data: dict) -> None:
    st = data.get("spTab") if isinstance(data, dict) else None
    srv.sp = SpChild(st["page"]) if isinstance(st, dict) and st.get("page") else None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, body, kind="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _auth(self):
        url = urlparse(self.path)
        token = parse_qs(url.query).get("t", [""])[0]
        return url.path, secrets.compare_digest(token, self.server.token)

    def do_GET(self):
        path, ok = self._auth()
        if not ok:
            return self._send(403, {"error": "token inválido"})
        if path == "/":
            return self._send(200, self.server.src.read_bytes(), "text/html; charset=utf-8")
        if path == "/api/estado":
            return self._send(200, {"answer": read_result(self.server.src)})
        if path == "/api/results":
            return self._send(200, read_results(self.server.src))
        if path == "/api/replies":
            return self._send(200, read_replies(self.server.src))
        if path == "/api/sptab":
            sp = getattr(self.server, "sp", None)
            if sp is None:
                return self._send(404, {"error": "esta página no tiene pestaña «Tus tareas»"})
            return self._send(200, sp.state())
        self._send(404, {"error": "no existe"})

    def do_POST(self):
        path, ok = self._auth()
        if not ok:
            return self._send(403, {"error": "token inválido"})
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except ValueError:
            return self._send(400, {"error": "JSON inválido"})
        if path == "/api/comments":
            with self.server.lock:
                try:
                    status = save_comments(self.server.src, body)
                except (ValueError, OSError) as e:
                    return self._send(400, {"error": str(e)})
            return self._send(200, status)
        if path == "/api/answer":
            with self.server.lock:
                if read_result(self.server.src) is not None:
                    return self._send(409, {"error": "ya se respondió"})
                sp = getattr(self.server, "sp", None)
                if sp is not None and not sp_answered(sp.page):
                    return self._send(409, {"error": "falta responder «Tus tareas»", "needSp": True})
                try:
                    status = save_answer(self.server.src, body)
                except (ValueError, OSError) as e:
                    return self._send(400, {"error": str(e)})
                self.server.answered = True
            self._send(200, status)
            self.server.done.set()
            return
        if path == "/api/open":
            # Links a la app de Slack: el navegador embebido puede no pasar slack:// al sistema,
            # así que los abre el servidor con `open`. Solo ese esquema.
            url = str(body.get("url") or "") if isinstance(body, dict) else ""
            if not SLACK_RE.match(url):
                return self._send(400, {"error": "solo links slack://"})
            rc = subprocess.run([OPEN_BIN, url]).returncode
            return self._send(200 if rc == 0 else 500, {"ok": rc == 0})
        self._send(404, {"error": "no existe"})


def make_server(src: Path, port: int = 0) -> ThreadingHTTPServer:
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    srv.src, srv.token = src, secrets.token_urlsafe(16)
    srv.done, srv.lock, srv.answered = threading.Event(), threading.Lock(), False
    srv.sp = None
    return srv


def detach() -> None:
    """Doble fork: el servidor sigue vivo aunque la sesión que lo lanzó termine."""
    if os.fork():
        os._exit(0)
    os.setsid()
    if os.fork():
        os._exit(0)
    devnull = os.open(os.devnull, os.O_RDWR)
    for fd in (0, 1, 2):
        os.dup2(devnull, fd)


def cmd_serve(args) -> int:
    src = Path(args.html).resolve()
    try:
        data = load_data(src)
    except (OSError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    try:
        srv = make_server(src, 20000 + zlib.crc32(src.stem.encode()) % 20000)
    except OSError:
        srv = make_server(src)
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={srv.token}"
    mode, page_id = ("sin abrir", None) if args.no_open else open_page(url)
    print(f"Página abierta ({mode}): {url}", flush=True)
    if args.detach:
        detach()
    attach_sp(srv, data)  # después del fork: el hijo es de este proceso
    if srv.sp is not None:
        srv.sp.ensure()
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        answered = srv.done.wait(args.timeout)
        time.sleep(4 if answered else 0.2)  # que se vea el estado final antes de cerrar la pestaña
        if page_id:
            orca("tab", "close", "--page", page_id)
        srv.shutdown()
        srv.server_close()
    finally:
        if srv.sp is not None:
            srv.sp.stop()
    return 0 if answered else 2


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("page")
    p.add_argument("proposals")
    s = sub.add_parser("serve")
    s.add_argument("html")
    s.add_argument("--timeout", type=int, default=5 * 3600, help="segundos de espera (default 5 h)")
    s.add_argument("--detach", action="store_true", help="seguir en segundo plano y devolver el control")
    s.add_argument("--no-open", action="store_true", help="no abrir la página (pruebas)")
    args = ap.parse_args(argv)
    return {"page": cmd_page, "serve": cmd_serve}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())

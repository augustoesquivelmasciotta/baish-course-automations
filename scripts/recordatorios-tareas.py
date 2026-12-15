#!/usr/bin/env python3
"""Slack DM reminders for the BAISH course tasks tracked in Notion. No AI, no tokens: plain Notion and Slack calls.

Reads the tasks database (course tasks = `Carril` filled), the projects database and the course
template, decides who gets which reminder today (Buenos Aires date, Monday to Friday only) and
sends one DM per person, plus a Monday summary to el coordinador.

    recordatorios-tareas                      dry run: prints every message it would send, sends nothing
    recordatorios-tareas --send               sends the DMs and writes the state
    recordatorios-tareas --test               sends everything to el coordinador only, marked [PRUEBA], own state file
    recordatorios-tareas --date 2026-11-09    act as if today were that date (dry runs and tests)
    recordatorios-tareas --fixture FILE       read tasks, projects and template from a JSON file instead of Notion
                                              (optional key "retros_present": courses that already sent the retro, Thursdays)

On Thursdays the DM of each course owner who has not sent the weekly retro yet also carries a "Retro semanal"
section (the text of `retros-faltantes --morning`, reusing that script's own functions and state). Once this
script is scheduled at 9:00 Monday to Friday, `retros-faltantes --morning` is replaced by it and its LaunchAgent
(com.example.retros-faltantes-manana) must be unloaded at the same time. A real --send records each owner pinged
in `sent_morning` of retros-faltantes' state, so the Friday 16:00 run still pings whoever is still missing. If
the retros cannot be read, the task reminders still go out and the error is reported like any other failure.
Every DM to a person (not el coordinador) closes with who to talk to about any difficulty.

Secrets live in the macOS Keychain, as for `retros-faltantes` (same Notion connection and Slack bot):
`notion-retros-secret`, `notion-retros-oauth`, `slack-retros`. The Notion connection must have the three
databases shared with it. Who is who (Notion user id -> Slack id) is read at runtime from the roster
in cursos/docs/cursos-ops-reference.md. State: ~/.batch-queue/recordatorios-tareas-state.json (written
only by --send). Result of every run: ~/.batch-queue/recordatorios-tareas-status.json (#22), and a
failure also reaches el coordinador by Slack when the Slack token works.
"""
import argparse
import base64
import copy
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, time, timedelta, timezone
from importlib.machinery import SourceFileLoader
from pathlib import Path

ART = timezone(timedelta(hours=-3))  # Buenos Aires, no daylight saving
TASKS_DB = "<NOTION_ID>"
PROJECTS_DB = "<NOTION_ID>"
TEMPLATE_DB = "<NOTION_ID>"
DB_NAMES = {TASKS_DB: "Tasks", PROJECTS_DB: "Projects", TEMPLATE_DB: "Template Curso Tasks V1"}
NOTION_VERSION = "2022-06-28"
COORDINATOR = "<SLACK_USER_ID>"
OWNER_TAIS, OWNER_PROJECTS, OWNER_BIOCUSTODIA = "<SLACK_USER_ID>", "<SLACK_USER_ID>", "<SLACK_USER_ID>"
# Projects `Course` option -> Slack id of the course owner (same idea as OWNERS in retros-faltantes).
OWNERS = {"TAIS": OWNER_TAIS, "Projects": OWNER_PROJECTS, "AGI Strategy": COORDINATOR, "Biosecurity": OWNER_BIOCUSTODIA, "Biocustodia": OWNER_BIOCUSTODIA}
SLACK_CONNECT = {"<SLACK_USER_ID>"}  # la coordinadora del nodo de Córdoba: the bot cannot DM her
# Slack Connect people el coordinador does not manage: skipped silently (a line in the run output, never in his summary).
SKIP_NOTION_IDS = {"<ID>"}  # la coordinadora del nodo de Córdoba
ROSTER = Path("<REPO_ROOT>/docs/cursos-ops-reference.md")
BQ = Path.home() / ".batch-queue"
STATE = BQ / "recordatorios-tareas-state.json"
STATE_TEST = BQ / "recordatorios-tareas-state-test.json"
STATUS = BQ / "recordatorios-tareas-status.json"
LOG = BQ / "recordatorios-tareas.log"
RETROS_SCRIPT = Path(__file__).resolve().parent / "retros-faltantes.py"

RED, YELLOW, WHITE = "red", "yellow", "white"
PRIORITY_LEVEL = {"HIGH": RED, "MED-HIGH": RED, "MEDIUM": YELLOW, "MED-LOW": WHITE, "LOW": WHITE}
CLOSED = {"Done", "Archived"}
DEAD_PROJECT = {"Canceled", "Cancelled", "Done"}
SECTIONS = ["retro", "red", "escal", "session", "yellow", "white"]
HEADERS = {
    "retro": ":memo: *Retro semanal*",
    "red": ":red_circle: *Rojas*",
    "escal": ":rotating_light: *Para destrabar*",
    "session": ":calendar: *Sesiones*",
    "yellow": ":large_yellow_circle: *Amarillas*",
    "white": ":white_circle: *Para esta semana (prioridad baja, vencidas o por vencer en 7 días)*",
}
RESET = {"overdue_reminders_without_reaction": 0, "digests_without_reaction": 0, "ignored_since": None, "last_escalation_at": None}
STATE_FIELDS = {"last_reminder_at": None, "overdue_reminders_without_reaction": 0, "digests_without_reaction": 0, "ignored_since": None,
                "last_stale_check_at": None, "last_escalation_at": None, "last_session_prompt_at": None, "session_prompt_for": None}


class HttpError(RuntimeError):
    def __init__(self, code, host, body):
        super().__init__(f"HTTP {code} from {host}: {body}")
        self.code = code


class AccessError(RuntimeError):
    pass


# --- pure logic ---------------------------------------------------------------------------

def parse_date(s):
    """`YYYY-MM-DD` or an ISO datetime (read in Buenos Aires time) -> date, or None."""
    if not s:
        return None
    if len(s) <= 10:
        return date.fromisoformat(s)
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ART).date()


def parse_dt(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def parse_number(title):
    m = re.match(r"^(\d+(?:\.\d+)*)\.?\s", title or "")
    return m.group(1) if m else None


def is_phase(number):
    return number is not None and "." not in number


def is_session(title):
    return bool(re.match(r"^sesi[oó]n\b", (title or "").strip(), re.I))


def level_from_priority(p):
    return PRIORITY_LEVEL.get(p)


def task_due(t):
    return parse_date(t.get("dates_end")) or parse_date(t.get("dates_start")) or parse_date(t.get("due_date"))


def find_parent(t, by_id):
    for pid in list(t.get("parent_item") or []) + list(t.get("parent_task") or []):
        if pid in by_id:
            return by_id[pid]
    return None


def resolve_level(t, by_id, template, _seen=None):
    """-> (level, flag). flag is "no_template" when a numbered task has no usable template row."""
    if t.get("status") == "Rolling":
        return WHITE, None
    own = level_from_priority(t.get("priority"))
    if own:
        return own, None
    num = parse_number(t["title"])
    if num:
        lvl = level_from_priority(template.get(num))
        return (lvl, None) if lvl else (YELLOW, "no_template")
    seen = (_seen or set()) | {t["id"]}
    parent = find_parent(t, by_id)
    if parent and parent["id"] not in seen:
        return resolve_level(parent, by_id, template, seen)[0], None
    return YELLOW, None


def edition_name(project_name):
    return re.sub(r"^(Curso|Course)\s*\|\s*", "", project_name or "").strip() or "sin proyecto"


def project_info(t, projects):
    """-> dict(edition, owner) or None when every linked project is Canceled or Done."""
    linked = [projects[p] for p in t.get("projects") or [] if p in projects]
    if (t.get("projects") or []) and linked and all(p.get("status") in DEAD_PROJECT for p in linked):
        return None
    live = [p for p in linked if p.get("status") not in DEAD_PROJECT]
    if not live:
        return {"edition": "sin proyecto" if not t.get("projects") else "proyecto desconocido", "owner": COORDINATOR}
    p = live[0]
    owner = OWNERS.get(p.get("course"), COORDINATOR)
    if p.get("place") not in (None, "", "CABA"):
        owner = COORDINATOR
    return {"edition": edition_name(p.get("name")), "owner": owner}


def fmt(d):
    return d.strftime("%d/%m")


def link(t):
    return f"<{t['url']}|{t['title']}>"


def plural(n, one, many):
    return f"{n} {one if n == 1 else many}"


def headsup_day(due):
    """Three days before the due date; a weekend lands on the Friday before it (the script does not run on weekends)."""
    d = due - timedelta(days=3)
    if d.weekday() == 5:
        return d - timedelta(days=1)
    if d.weekday() == 6:
        return d - timedelta(days=2)
    return d


def evaluate(t, level, due, st, now):
    """One task's schedule for today. -> (event, new_state, escalate).

    event: None or dict(kind, days); kind in headsup, due, overdue, stale, digest.
    The state returned is the full new entry; the caller applies it only when the message was sent.
    """
    today = now.date()
    st = {**STATE_FIELDS, **(st or {})}
    last_rem = parse_dt(st["last_reminder_at"])
    if last_rem and t["last_edited"] > last_rem:  # a reaction: the task changed after the last reminder
        st.update(RESET)
    if last_rem and last_rem.astimezone(ART).date() == today and t["last_edited"] <= last_rem:
        return None, st, False  # already reminded today (a second run the same day)
    ignored = st["ignored_since"] is not None
    if ignored and level != RED:
        return None, st, False
    monday = today.weekday() == 0
    days = (due - today).days if due else None
    kind = None
    if days is not None:
        if level == RED:
            if today == headsup_day(due) and days > 0:
                kind = "headsup"
            elif days == 0:
                kind = "due"
            elif days < 0:
                kind = "overdue"
        elif level == YELLOW:
            if days == 0:
                kind = "due"
            elif days < 0 and today.weekday() in (0, 3):
                kind = "overdue"
        elif level == WHITE and monday and days <= 7:
            kind = "digest"
    stale_ok = st["last_stale_check_at"] is None or (today - parse_dt(st["last_stale_check_at"]).astimezone(ART).date()).days >= 14
    if t["status"] == "In Progress" and now - t["last_edited"] > timedelta(days=14) and stale_ok:
        kind = "stale"
    if kind is None:
        return None, st, False
    escalate = False
    before = st["overdue_reminders_without_reaction"]
    if level == RED and days is not None and days < 0:
        if before >= 2:
            le = parse_dt(st["last_escalation_at"])
            if le is None or (monday and le.astimezone(ART).date() < today):
                escalate = True
                st["last_escalation_at"] = now.isoformat(timespec="seconds")
    if kind == "digest":
        st["digests_without_reaction"] += 1
        if st["digests_without_reaction"] >= 3:
            st["ignored_since"] = today.isoformat()
    elif kind != "headsup":
        if level == RED:
            if days is not None and days < 0:
                st["overdue_reminders_without_reaction"] += 1
        else:
            st["overdue_reminders_without_reaction"] += 1
            if level == YELLOW and st["overdue_reminders_without_reaction"] >= 3:
                st["ignored_since"] = today.isoformat()
    if kind == "stale":
        st["last_stale_check_at"] = now.isoformat(timespec="seconds")
    st["last_reminder_at"] = now.isoformat(timespec="seconds")
    return {"kind": kind, "days": days}, st, escalate


def evaluate_session(t, st, now):
    """-> (kind, new_state): kind is "first", "repeat" or None."""
    today = now.date()
    st = {**STATE_FIELDS, **(st or {})}
    sd = parse_date(t.get("dates_start"))
    if not sd:
        return None, st
    last = parse_date(st["last_session_prompt_at"])
    if last == today:
        return None, st
    if sd == today:
        kind = "first"
    elif sd < today and st["session_prompt_for"] == sd.isoformat():
        kind = "repeat"
    else:
        return None, st
    st["last_session_prompt_at"] = now.isoformat(timespec="seconds")
    st["session_prompt_for"] = sd.isoformat()
    return kind, st


SESSION_FIRST = ("¿Se dio hoy la {title} de {edition}? Si se dio, pasala a Done en Notion. Si no se dio, hay que correr esa sesión y las "
                 "siguientes una semana: te conviene pedírselo a Claude Code para moverlas todas juntas y revisar feriados y otros "
                 "eventos (paros, visitas, etc.).")
SESSION_REPEAT = ("¿Se dio la {title} de {edition} del {date}? Si se dio, pasala a Done en Notion. Si no se dio, hay que correr esa sesión y "
                  "las siguientes una semana: te conviene pedírselo a Claude Code para moverlas todas juntas y revisar feriados y otros "
                  "eventos (paros, visitas, etc.).")
def action(boss, pron=None):
    """Overdue/due-today instruction. `boss`: first name of the person one level up, None when there is nobody above.
    `pron`: that person's pronoun from the roster (él / ella / elle); without one the name is repeated, never guessed."""
    if not boss:
        return "Si ya está, pasala a Done; si no, poné una fecha nueva en Dates."
    return f"Si ya está, pasala a Done. Si no, hablalo con {boss}: acuerden una fecha nueva y {pron or boss} la cambia en Notion."


def event_text(ev, t, edition, due, extra="", boss=None, pron=None):
    ln = link(t)
    k = ev["kind"]
    if k == "headsup":
        s = f"• En 3 días vence {ln} ({edition}, {fmt(due)}). Si ya está lista, pasala a Done."
    elif k == "due":
        s = f"• Vence hoy: {ln} ({edition}). {action(boss, pron)}"
    elif k == "overdue":
        n = -ev["days"]
        s = f"• Venció hace {plural(n, 'día', 'días')}: {ln} ({edition}, era del {fmt(due)}). {action(boss, pron)}"
    elif k == "stale":
        trabada = f"; si está trabada, hablalo con {boss}" if boss else ""
        s = f"• {ln} ({edition}) sigue In Progress sin cambios hace dos semanas. ¿Sigue en curso? Si ya está, pasala a Done{trabada}."
    else:  # digest
        when = f"venció {fmt(due)}" if ev["days"] < 0 else f"vence {fmt(due)}"
        s = f"• {ln} ({edition}) · {when}"
    return s + extra


def missing_subtasks_text(subs):
    if not subs:
        return ""
    names = ", ".join(s["title"] for s in subs)
    n = len(subs)
    return f" {'Falta' if n == 1 else 'Faltan'} {plural(n, 'subtarea', 'subtareas')}: {names}."


def escalation_text(t, edition, due, today, assignee_names):
    n = (today - due).days
    return (f"• {link(t)} ({edition}), a cargo de {', '.join(assignee_names)}, venció hace {plural(n, 'día', 'días')} y no hubo cambios "
            f"después de dos recordatorios. ¿Lo podés destrabar?")


class Plan:
    def __init__(self):
        self.recipients = {}   # slack id -> {"name", "items": [{section, text, task_id}]}
        self.unwritable = {}   # name -> [items]
        self.updates = {}      # task id -> new state entry
        self.task_recipients = {}  # task id -> set of slack ids that must receive before the update is saved
        self.summary = {}      # section key -> [lines]
        self.counts = {}       # edition -> open tasks
        self.escalations = 0
        self.slack_name = {}   # slack id -> first name
        self.retro_courses = {}  # slack id -> courses whose retro reminder is in that person's DM

    def add(self, slack, name, section, text, task_id, owner=None):
        """`owner`: slack id of the owner of the course the item belongs to (feeds the closing line of the DM)."""
        if slack is None or slack in SLACK_CONNECT:
            self.unwritable.setdefault(name, []).append({"section": section, "text": text, "task_id": task_id})
            return
        r = self.recipients.setdefault(slack, {"name": name, "items": [], "owners": []})
        r["items"].append({"section": section, "text": text, "task_id": task_id})
        if owner and owner not in r["owners"]:
            r["owners"].append(owner)
        if task_id is not None:
            self.task_recipients.setdefault(task_id, set()).add(slack)


def first_name(full):
    return (full or "").split()[0] if full else "equipo"


def build_plan(tasks, projects, template, roster, state, now):
    """The whole decision for `now`. Pure: reads `state`, never writes it. `roster`: notion id -> {name, slack}."""
    today = now.date()
    monday = today.weekday() == 0
    plan = Plan()
    by_id = {t["id"]: t for t in tasks}
    slack_name = {r["slack"]: first_name(r["name"]) for r in roster.values()}
    slack_pron = {r["slack"]: r["pron"] for r in roster.values() if r.get("pron")}
    plan.slack_name = slack_name
    children = {}
    for t in tasks:
        p = find_parent(t, by_id)
        if p:
            children.setdefault(p["id"], []).append(t)
    S = {k: [] for k in ["red", "unassigned", "yellow", "white", "ignored", "escal", "template", "roster_gap"]}
    gap_people = {}
    unassigned_rest = {}
    gaps = set()

    def person(t, a):
        if a in roster:
            return first_name(roster[a]["name"])
        return t.get("assignee_names", {}).get(a) or "usuario desconocido"

    def who(t):
        return ", ".join(person(t, a) for a in t["assignees"] if a not in SKIP_NOTION_IDS) or "sin responsable"

    def line(t, edition, due):
        when = ""
        if due:
            when = f" · {'venció' if due < today else 'vence'} {fmt(due)}"
        return f"• {link(t)} ({edition}){when} · {who(t)}"

    for t in sorted(tasks, key=lambda x: (x["title"], x["id"])):
        if t["status"] in CLOSED:
            continue
        info = project_info(t, projects)
        if info is None:
            continue
        edition = info["edition"]
        num = parse_number(t["title"])
        if is_phase(num):
            continue
        old = state.get(t["id"], {})
        assignee_slack = [roster[a]["slack"] if a in roster else None for a in t["assignees"]]
        if t["assignees"] and all(a in SKIP_NOTION_IDS for a in t["assignees"]) and not is_session(t["title"]):
            # only people el coordinador does not manage: skipped entirely, never in his summary or counts
            names = ", ".join(person(t, a) for a in t["assignees"])
            plan.unwritable.setdefault(names, []).append({"section": "skipped", "text": f"{t['title']} ({edition})", "task_id": t["id"]})
            continue
        plan.counts[edition] = plan.counts.get(edition, 0) + 1
        for a in t["assignees"]:
            if a not in roster:  # a roster gap must surface, never hide
                gap_people.setdefault((person(t, a), a), []).append(f"{link(t)} ({edition})")
        if is_session(t["title"]):
            kind, new = evaluate_session(t, old, now)
            if kind:
                sd = parse_date(t.get("dates_start"))
                tpl = SESSION_FIRST if kind == "first" else SESSION_REPEAT
                text = "• " + tpl.format(title=t["title"], edition=edition, date=fmt(sd)) + f" <{t['url']}|Abrir en Notion>"
                owner = info["owner"]
                plan.add(owner, slack_name.get(owner, "el coordinador"), "session", text, t["id"], owner=info["owner"])
                plan.updates[t["id"]] = new
            continue
        due = task_due(t)
        if num is None and due is None:
            continue  # a dateless subtask has no reminder of its own: its parent's message names it
        level, flag = resolve_level(t, by_id, template)
        if flag:
            gaps.add(f"• {link(t)} ({edition}): el número {num} no tiene nivel en el template")
        if not t["assignees"]:
            if due and (due - today).days <= 7:
                S["unassigned"].append(line(t, edition, due))
            else:
                unassigned_rest[edition] = unassigned_rest.get(edition, 0) + 1
            continue
        ev, new, escalate = evaluate(t, level, due, old, now)
        eff = new  # evaluate always returns the entry as it stands after today, reaction reset included
        if ev:
            plan.updates[t["id"]] = new
            subs = [c for c in children.get(t["id"], []) if parse_number(c["title"]) is None and task_due(c) is None
                    and not is_session(c["title"]) and c["status"] not in CLOSED]
            up = info["owner"] if info["owner"] not in assignee_slack else COORDINATOR  # one level up, same chain as the escalation
            boss = None if up in assignee_slack else slack_name.get(up, "el coordinador")
            pron = None if boss is None else slack_pron.get(up)
            text = event_text(ev, t, edition, due, missing_subtasks_text(subs), boss, pron)
            for a, s in zip(t["assignees"], assignee_slack):
                plan.add(s, person(t, a), level, text, t["id"], owner=info["owner"])
            if escalate:
                plan.escalations += 1
                target = info["owner"] if info["owner"] not in assignee_slack else COORDINATOR
                if target is None or target in SLACK_CONNECT:
                    target = COORDINATOR
                if target not in assignee_slack:
                    etext = escalation_text(t, edition, due, today, [person(t, a) for a in t["assignees"]])
                    plan.add(target, slack_name.get(target, "el coordinador"), "escal", etext, t["id"], owner=info["owner"])
        # --- Monday summary data, from the state after this run
        ig = eff.get("ignored_since")
        le = parse_dt(eff.get("last_escalation_at"))
        if ig:
            ign_days = (today - parse_date(ig)).days
            suffix = f" · dos semanas sin respuesta: vale una charla con {who(t)}" if ign_days >= 14 else ""
            S["ignored"].append(line(t, edition, due) + suffix)
        elif level == RED and ((due and due < today) or t["status"] == "Blocked"):
            S["red"].append(line(t, edition, due))
        elif level == YELLOW and due and due < today:
            S["yellow"].append(line(t, edition, due))
        elif level == WHITE and due and due < today:
            S["white"].append(line(t, edition, due))
        if le and (today - le.astimezone(ART).date()).days <= 7:
            S["escal"].append(line(t, edition, due))
    if unassigned_rest:
        rest = ", ".join(f"{e} {n}" for e, n in sorted(unassigned_rest.items()))
        S["unassigned"].append(f"Sin responsable y sin vencimiento próximo: {rest}")
    for (name, nid), links in sorted(gap_people.items()):
        who_ = name if name != "usuario desconocido" else f"usuario Notion {nid}"
        S["roster_gap"].append(f"• {who_} ({nid}): {plural(len(links), 'tarea', 'tareas')}, por ejemplo {links[0]}")
    S["template"] = sorted(gaps) + [f"• Fila del template sin Priority: {title}" for _, title in template.get("__empty__", [])]
    plan.summary = {k: v for k, v in S.items() if v}
    return plan


def load_retros():
    """retros-faltantes as a module, so the Thursday retro text, cycle and state are never duplicated here."""
    return SourceFileLoader("retros_faltantes", str(RETROS_SCRIPT)).load_module()


def add_retro_items(plan, missing, already_morning, rf=None):
    """Thursday: add the "Retro semanal" item to each course owner still missing the retro. Pure: `missing` is the list of
    courses without a retro this cycle and `already_morning` the ones already pinged this cycle, both read by the caller."""
    rf = rf or load_retros()
    for course in rf.morning_to_notify(missing, already_morning):
        slack_id = rf.OWNERS[course][1]
        name = plan.slack_name.get(slack_id) or rf.OWNERS[course][0]
        plan.add(slack_id, name, "retro", "• " + rf.morning_text(course), None, owner=COORDINATOR)
        if slack_id not in SLACK_CONNECT:
            plan.retro_courses.setdefault(slack_id, []).append(course)


def closing_line(plan, slack_id):
    """Who to talk to about any difficulty: the person one level up. None for el coordinador."""
    if slack_id == COORDINATOR:
        return None
    if slack_id in set(OWNERS.values()):
        bosses = [COORDINATOR]
    else:
        bosses = [o for o in plan.recipients[slack_id].get("owners", []) if o != slack_id] or [COORDINATOR]
    names = []
    for b in bosses:
        n = plan.slack_name.get(b, "el coordinador")
        if n not in names:
            names.append(n)
    text = " ".join(i["text"] for i in plan.recipients[slack_id]["items"])
    if all(f"hablalo con {n}" in text for n in names):  # already named in a task line: do not repeat the name
        return "Lo mismo si tenés cualquier otra dificultad."
    return f"Si tenés cualquier dificultad, hablalo con {' o '.join(names)}."


# --- rendering ----------------------------------------------------------------------------

def render_dm(name, items, closing=None):
    has_retro = any(i["section"] == "retro" for i in items)
    where = "en cursos" if has_retro else "en las tareas de cursos"
    out = [f"Hola {name}! Esto es lo que hay que mirar hoy {where}:"]
    for sec in SECTIONS:
        lines = [i["text"] for i in items if i["section"] == sec]
        if lines:
            out += ["", HEADERS[sec]] + lines
    if closing:
        out += ["", closing]
    return "\n".join(out)


SUMMARY_TITLES = [
    ("red", "Rojas vencidas o trabadas"),
    ("unassigned", "Sin responsable"),
    ("yellow", "Amarillas vencidas"),
    ("white", "Blancas vencidas"),
    ("ignored", "Sin respuesta a los recordatorios"),
    ("escal", "Escaladas esta semana"),
    ("template", "Template sin nivel"),
    ("roster_gap", "Responsable sin Slack en el roster"),
]


def render_summary(plan):
    out = ["Resumen del lunes de las tareas de cursos"]
    for key, title in SUMMARY_TITLES:
        if key in plan.summary:
            out += ["", f"*{title}*"] + plan.summary[key]
    if plan.counts:
        out += ["", "*Tareas abiertas por edición*", ", ".join(f"{e} {n}" for e, n in sorted(plan.counts.items()))]
    return "\n".join(out)


def messages(plan, today):
    """-> ordered list of (slack id, name, text). On Mondays el coordinador's summary and his own items go in one message."""
    out = []
    monday = today.weekday() == 0
    for slack, r in plan.recipients.items():
        if slack == COORDINATOR and monday:
            continue
        out.append((slack, r["name"], render_dm(r["name"], r["items"], closing_line(plan, slack))))
    if monday:
        text = render_summary(plan)
        mine = plan.recipients.get(COORDINATOR)
        if mine:
            text += "\n\n──────────\n\n" + render_dm(mine["name"], mine["items"])
        out.append((COORDINATOR, "el coordinador", text))
    return out


# --- roster -------------------------------------------------------------------------------

UUID = re.compile(r"`([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})`")
SLACK_ID = re.compile(r"`(U[A-Z0-9]{8,})`")


def parse_roster(text):
    """Notion user id -> {name, slack, pron}, from the tables under "## Roster del equipo (asignables)"."""
    m = re.search(r"^## Roster del equipo \(asignables\)\s*$", text, re.M)
    if not m:
        raise RuntimeError("roster: section '## Roster del equipo (asignables)' not found")
    rest = text[m.end():]
    nxt = re.search(r"^#{2,3} ", rest, re.M)
    body = rest[:nxt.start()] if nxt else rest
    # the second table (other BAISH members) sits before the first "###" heading
    roster = {}
    pron_col = None  # index of the "Pronombre" column in the current table, when it has one
    for ln in body.splitlines():
        if not ln.startswith("|"):
            pron_col = None
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        uid, sid = UUID.search(ln), SLACK_ID.search(ln)
        if uid and sid:
            pron = cells[pron_col] if pron_col is not None and pron_col < len(cells) else ""
            roster[uid.group(1)] = {"name": cells[0], "slack": sid.group(1), "pron": pron or None}
        elif cells and cells[0] == "Nombre":
            pron_col = cells.index("Pronombre") if "Pronombre" in cells else None
    if len(roster) < 5 or COORDINATOR not in {r["slack"] for r in roster.values()}:
        raise RuntimeError(f"roster: could not parse the tables ({len(roster)} rows found)")
    return roster


# --- Notion ---------------------------------------------------------------------------------

def keychain(service):
    r = subprocess.run(["security", "find-generic-password", "-s", service, "-w"], capture_output=True, text=True)
    if r.returncode != 0 or not r.stdout.strip():
        raise RuntimeError(f"no value in the Keychain for {service}")
    return r.stdout.strip()


def keychain_set(service, value):
    r = subprocess.run(["security", "add-generic-password", "-U", "-s", service, "-a", "course-team", "-w", value], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"could not write {service} to the Keychain")


def http_json(url, payload, headers):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        raise HttpError(e.code, url.split("/")[2], e.read().decode(errors="replace")[:200]) from None


def _token_call(client_id, payload):
    basic = "Basic " + base64.b64encode(f"{client_id}:{keychain('notion-retros-secret')}".encode()).decode()
    headers = {"Authorization": basic, "Content-Type": "application/json", "Notion-Version": NOTION_VERSION}
    return http_json("https://api.notion.com/v1/oauth/token", payload, headers)


def _save_tokens(client_id, tok, previous_refresh=None):
    keychain_set("notion-retros-oauth", json.dumps({"client_id": client_id, "access_token": tok["access_token"],
                                                    "refresh_token": tok.get("refresh_token") or previous_refresh}))


def notion_query(db_id, body):
    """Query one database, renewing the access token once when it was rejected. 403/404 -> AccessError naming the database."""
    creds = json.loads(keychain("notion-retros-oauth"))

    def call(access):
        headers = {"Authorization": f"Bearer {access}", "Notion-Version": NOTION_VERSION, "Content-Type": "application/json"}
        return http_json(f"https://api.notion.com/v1/databases/{db_id}/query", body, headers)

    try:
        try:
            return call(creds["access_token"])
        except HttpError as e:
            if e.code != 401 or not creds.get("refresh_token"):
                raise
        tok = _token_call(creds["client_id"], {"grant_type": "refresh_token", "refresh_token": creds["refresh_token"]})
        _save_tokens(creds["client_id"], tok, creds["refresh_token"])
        return call(tok["access_token"])
    except HttpError as e:
        if e.code in (403, 404):
            raise AccessError(f"sin acceso a la base {DB_NAMES.get(db_id, db_id)} ({db_id}): hay que compartirla con la integración en Notion") from None
        raise


def query_all(db_id, body=None):
    body = dict(body or {}, page_size=100)
    pages = []
    while True:
        data = notion_query(db_id, body)
        pages += data["results"]
        if not data.get("has_more"):
            return pages
        body["start_cursor"] = data["next_cursor"]


def _title(p):
    return "".join(x.get("plain_text", "") for x in (p or {}).get("title", [])).strip()


def _sel(p):
    s = (p or {}).get("select") or (p or {}).get("status")
    return s["name"] if s else None


def normalize_task(page):
    p = page["properties"]
    d = (p.get("Dates") or {}).get("date") or {}
    due = (p.get("Due Date") or {}).get("date") or {}

    def rel(n):
        return [r["id"] for r in (p.get(n) or {}).get("relation", [])]

    people = (p.get("Assignee") or {}).get("people", [])
    return {
        "id": page["id"], "url": page.get("url"), "title": _title(p.get("Task name")), "status": _sel(p.get("Status")),
        "assignees": [x["id"] for x in people], "assignee_names": {x["id"]: x.get("name") for x in people},
        "dates_start": d.get("start"), "dates_end": d.get("end"), "due_date": due.get("start"),
        "carril": _sel(p.get("Carril")), "priority": _sel(p.get("Priority")), "projects": rel("Project"),
        "parent_item": rel("Parent item"), "parent_task": rel("Parent task"), "last_edited": parse_dt(page["last_edited_time"]),
    }


def normalize_project(page):
    p = page["properties"]
    place = p.get("Place") or {}
    if place.get("multi_select"):
        place_name = place["multi_select"][0]["name"]
    else:
        place_name = _sel(place)
    return {"id": page["id"], "name": _title(p.get("Project name")), "status": _sel(p.get("Status")), "course": _sel(p.get("Course")), "place": place_name}


def normalize_template(pages):
    """number -> priority (None when empty); "__empty__" lists the rows with no priority."""
    tpl, empty = {}, []
    for page in pages:
        p = page["properties"]
        title = _title(p.get("Task name"))
        num = parse_number(title + " ")
        if not num:
            continue
        pr = _sel(p.get("Priority"))
        tpl[num] = pr
        if not level_from_priority(pr):
            empty.append((num, title))
    tpl["__empty__"] = empty
    return tpl


def fetch(args):
    if args.fixture:
        raw = json.loads(Path(args.fixture).read_text())
        tasks = raw["tasks"]
        for t in tasks:
            t["last_edited"] = parse_dt(t["last_edited"])
        tpl = raw["template"]
        tpl["__empty__"] = [tuple(x) for x in tpl.get("__empty__", [])]
        return tasks, {p["id"]: p for p in raw["projects"]}, tpl
    pages = query_all(TASKS_DB, {"filter": {"property": "Carril", "select": {"is_not_empty": True}}})
    projects = {p["id"]: p for p in map(normalize_project, query_all(PROJECTS_DB))}
    template = normalize_template(query_all(TEMPLATE_DB))
    return [normalize_task(p) for p in pages], projects, template


# --- Slack --------------------------------------------------------------------------------

def slack(token, method, payload):
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=utf-8"}
    data = http_json(f"https://slack.com/api/{method}", payload, headers)
    if not data.get("ok"):
        raise RuntimeError(f"slack {method}: {data.get('error')}")
    return data


def dm(token, user_id, text):
    channel = slack(token, "conversations.open", {"users": user_id})["channel"]["id"]
    slack(token, "chat.postMessage", {"channel": channel, "text": text, "unfurl_links": False})


# --- run ----------------------------------------------------------------------------------

def read_json(path):
    try:
        return json.loads(Path(path).read_text())
    except Exception:
        return {}


def write_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False))


def write_status(mode, today, code, **extra):
    write_json(STATUS, {"at": datetime.now(ART).isoformat(timespec="seconds"), "exit_code": code, "mode": mode, "date": today.isoformat(),
                        "log": str(LOG), **extra})


def apply_updates(state, plan, done):
    """Save a task's new state only when every real recipient of its messages got them."""
    for tid, new in plan.updates.items():
        if plan.task_recipients.get(tid, set()) <= done:
            state[tid] = new


def run(args):
    today = date.fromisoformat(args.date) if args.date else datetime.now(ART).date()
    now = datetime.combine(today, time(9, 0), ART) if args.date else datetime.now(ART)
    mode = "send" if args.send else "test" if args.test else "dry-run"
    if today.weekday() >= 5:
        print(f"{today} is a weekend: nothing to do")
        write_status(mode, today, 0, sent={"dms": 0, "summary": False, "escalations": 0}, note="weekend")
        return
    tasks, projects, template = fetch(args)
    roster = parse_roster(Path(args.roster or ROSTER).read_text())
    state_path = STATE_TEST if args.test else STATE
    state = read_json(state_path)
    if args.test and not state:
        state = read_json(STATE)
    meta = state.setdefault("_meta", {})
    sent_today = set(meta.get("sent", {}).get(today.isoformat(), []))
    plan = build_plan(tasks, projects, template, roster, {k: v for k, v in state.items() if k != "_meta"}, now)
    retro_error = None
    if today.weekday() == 3:  # Thursday: the retro reminder rides in the same DM
        try:
            rf = load_retros()
            start = rf.cycle_start(now)
            if args.fixture:
                present = set(json.loads(Path(args.fixture).read_text()).get("retros_present", []))
            else:
                present = set(rf.retros_since(start))
            already_morning = set(rf.load_status().get("sent_morning", {}).get(start.date().isoformat(), []))
            add_retro_items(plan, rf.missing_courses(present), already_morning, rf)
        except Exception as e:
            retro_error = "retro: " + str(e).splitlines()[0][:150]
    msgs = messages(plan, today)
    live = args.send or args.test
    prefix = "[PRUEBA] " if args.test else ""
    print(f"date {today} ({today.strftime('%A')}) | tasks read: {len(tasks)} | recipients: {len(msgs)} | escalations: {plan.escalations}")
    token = keychain("slack-retros") if live else None
    done, failures, n_sent, summary_sent = set(), [], 0, False
    if retro_error:
        failures.append(retro_error)
        print(f"retro section skipped: {retro_error}")
    for slack_id, name, text in msgs:
        target = COORDINATOR if args.test else slack_id
        shown = prefix + (f"[{name}] " if args.test else "") + text
        label = "el coordinador (prueba)" if args.test else name
        print(f"\n{'send' if live else 'would send'} -> {label}\n{shown}")
        if not live:
            continue
        if slack_id in sent_today and not args.test:
            print("  (already sent today, skipped)")
            done.add(slack_id)
            continue
        try:
            dm(token, target, shown)
            done.add(slack_id)
            n_sent += 1
            summary_sent = summary_sent or (slack_id == COORDINATOR and today.weekday() == 0)
            if args.send and plan.retro_courses.get(slack_id):
                try:  # same record as `retros-faltantes --morning`, so the Friday run is unchanged
                    cycle = rf.cycle_start(now).date().isoformat()
                    rstate = rf.load_status()
                    sent_m = rstate.setdefault("sent_morning", {}).setdefault(cycle, [])
                    sent_m += [c for c in plan.retro_courses[slack_id] if c not in sent_m]
                    rf.write_status(rstate)
                except Exception as e:
                    failures.append(f"retro state: {str(e).splitlines()[0][:100]}")
            if args.send:
                meta.setdefault("sent", {}).setdefault(today.isoformat(), []).append(slack_id)
                apply_updates(state, plan, done)
                write_json(state_path, state)
        except Exception as e:
            failures.append(f"{name}: {str(e).splitlines()[0][:100]}")
    if live:
        meta["sent"] = {d: v for d, v in meta.get("sent", {}).items() if d >= (today - timedelta(days=14)).isoformat()}
        apply_updates(state, plan, done)
        write_json(state_path, state)
    for name, items in plan.unwritable.items():
        for it in items:
            print(f"skipped (the bot cannot DM {name}): {it['text'].lstrip('• ')[:110]}")
    write_status(mode, today, 1 if failures else 0, sent={"dms": n_sent, "summary": summary_sent, "escalations": plan.escalations},
                 error="; ".join(failures) or None)
    if failures:
        raise RuntimeError("no se pudo enviar: " + "; ".join(failures))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--send", action="store_true", help="really send the DMs")
    ap.add_argument("--test", action="store_true", help="send everything to el coordinador only")
    ap.add_argument("--date", help="act as if today were YYYY-MM-DD (dry runs and tests)")
    ap.add_argument("--fixture", help="JSON file with tasks, projects and template instead of Notion (dry runs and tests)")
    ap.add_argument("--roster", help="path to the ops reference holding the roster tables")
    args = ap.parse_args()
    if args.send and args.test:
        ap.error("--send and --test are exclusive")
    try:
        run(args)
    except Exception as e:  # one line, to the status file and to el coordinador when possible
        msg = str(e).splitlines()[0][:300]
        mode = "send" if args.send else "test" if args.test else "dry-run"
        today = date.fromisoformat(args.date) if args.date else datetime.now(ART).date()
        write_status(mode, today, 1, error=msg)
        print("ERROR:", msg, file=sys.stderr)
        if args.send or args.test:
            try:
                dm(keychain("slack-retros"), COORDINATOR, f"Falló el recordatorio de tareas de cursos: {msg}")
            except Exception:
                pass
        sys.exit(1)


if __name__ == "__main__":
    main()

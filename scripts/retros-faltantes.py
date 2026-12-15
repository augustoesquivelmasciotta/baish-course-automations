#!/usr/bin/env python3
"""Friday check of the weekly owner retros. No AI, no tokens: plain Notion and Slack calls.

Reads the master base "Todas las retros", finds the courses with no retro in the current
cycle (Thursday 00:00 to Wednesday, Buenos Aires time, the same cut as the `Semana` formula),
sends each missing owner a Slack DM and sends el coordinador a one-line summary.

    retros-faltantes                      dry run: prints what it would send, sends nothing
    retros-faltantes --send               sends the DMs and the summary
    retros-faltantes --test               sends everything to el coordinador only, marked [PRUEBA]
    retros-faltantes --morning --send     Thursday 09:00 run: DM to each owner still missing, no summary
    retros-faltantes --notion-login ID    one-time Notion OAuth login (ID = the connection's client ID)

Secrets live in the macOS Keychain, never in a file: `notion-retros-secret` (the OAuth client
secret), `notion-retros-oauth` (JSON with the access and refresh tokens, written by the login and
renewed by this script) and `slack-retros` (the Slack bot token). The result of each run goes to
~/.batch-queue/retros-faltantes-status.json (#22), and a failure also reaches el coordinador by Slack
when the Slack token works.
"""
import argparse
import base64
import json
import secrets
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ART = timezone(timedelta(hours=-3))  # Buenos Aires, no daylight saving
DB_ID = "<NOTION_ID>"  # master base "Todas las retros"
FORM = "<NOTION_PAGE_URL>"
COORDINATOR = "<SLACK_USER_ID>"
# Notion `Curso` option -> (owner, Slack user id). IDs from the roster in docs/cursos-ops-reference.md.
OWNERS = {
    "TAIS": ("el owner de TAIS", "<SLACK_USER_ID>"),
    "Projects": ("el owner de Projects", "<SLACK_USER_ID>"),
    # "AGI Strategy": ("el coordinador", COORDINATOR),  # paused 2026-11-06 at el coordinador's request: out of the summary for now
    "Biocustodia": ("el owner de Biocustodia", "<SLACK_USER_ID>"),
}
STATUS = Path.home() / ".batch-queue" / "retros-faltantes-status.json"
REDIRECT = "http://localhost:8788/callback"
NOTION_VERSION = "2022-06-28"


class HttpError(RuntimeError):
    def __init__(self, code, host, body):
        super().__init__(f"HTTP {code} from {host}: {body}")
        self.code = code


def cycle_start(now):
    """Most recent Thursday 00:00 (Buenos Aires) at or before `now`."""
    now = now.astimezone(ART)
    back = (now.weekday() - 3) % 7
    return (now - timedelta(days=back)).replace(hour=0, minute=0, second=0, microsecond=0)


def missing_courses(present):
    return [c for c in OWNERS if c not in present]


def owner_text(course):
    return f"Podés completar hoy la <{FORM}|retro semanal> de {course}, por favor? Todavía no me llegó. Gracias!"


def morning_text(course):
    return f"Podés completar la <{FORM}|retro semanal> de {course} para mañana, por favor? Si llegás a hacerla hoy, mejor. Gracias!"


def morning_to_notify(missing, already_morning):
    """Owners to DM in the morning run: missing, not el coordinador, not already pinged this morning."""
    return [c for c in missing if OWNERS[c][1] != COORDINATOR and c not in already_morning]


def summary_text(missing, notified):
    if not missing:
        return "Retros de esta semana: llegaron las de todos los cursos."
    names = ", ".join(f"{c} ({OWNERS[c][0]})" for c in missing)
    tail = " Ya les mandé el recordatorio." if notified else ""
    return f"Retros de esta semana: faltan {names}.{tail}"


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


# --- Notion OAuth -------------------------------------------------------------------------

def _basic(client_id, secret):
    return "Basic " + base64.b64encode(f"{client_id}:{secret}".encode()).decode()


def _token_call(client_id, payload):
    headers = {"Authorization": _basic(client_id, keychain("notion-retros-secret")), "Content-Type": "application/json", "Notion-Version": NOTION_VERSION}
    return http_json("https://api.notion.com/v1/oauth/token", payload, headers)


def _save_tokens(client_id, tok, previous_refresh=None):
    keychain_set("notion-retros-oauth", json.dumps({"client_id": client_id, "access_token": tok["access_token"], "refresh_token": tok.get("refresh_token") or previous_refresh}))


def notion_login(client_id):
    """One-time login: opens the consent page, catches the redirect on localhost, stores the tokens."""
    state = secrets.token_urlsafe(16)
    url = "https://api.notion.com/v1/oauth/authorize?" + urllib.parse.urlencode({"client_id": client_id, "response_type": "code", "owner": "user", "redirect_uri": REDIRECT, "state": state})
    got = {}

    class Catch(BaseHTTPRequestHandler):
        def do_GET(self):
            got.update({k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).items()})
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write("Listo, ya podés cerrar esta pestaña.".encode())

        def log_message(self, *a):
            pass

    server = HTTPServer(("127.0.0.1", 8788), Catch)
    server.timeout = 300
    print("Opening the Notion consent page. If it does not open, paste this URL in your browser:\n" + url)
    webbrowser.open(url)
    server.handle_request()
    server.server_close()
    if got.get("state") != state or "code" not in got:
        raise RuntimeError("login failed: " + (got.get("error") or "no code received"))
    tok = _token_call(client_id, {"grant_type": "authorization_code", "code": got["code"], "redirect_uri": REDIRECT})
    _save_tokens(client_id, tok)
    print("Notion login saved in the Keychain.", "Workspace:", tok.get("workspace_name"), "| refresh token:", bool(tok.get("refresh_token")))


def notion_query(body):
    """Query the master base, renewing the access token once when it was rejected."""
    creds = json.loads(keychain("notion-retros-oauth"))

    def call(access):
        headers = {"Authorization": f"Bearer {access}", "Notion-Version": NOTION_VERSION, "Content-Type": "application/json"}
        return http_json(f"https://api.notion.com/v1/databases/{DB_ID}/query", body, headers)

    try:
        return call(creds["access_token"])
    except HttpError as e:
        if e.code != 401 or not creds.get("refresh_token"):
            raise
    tok = _token_call(creds["client_id"], {"grant_type": "refresh_token", "refresh_token": creds["refresh_token"]})
    _save_tokens(creds["client_id"], tok, creds["refresh_token"])
    return call(tok["access_token"])


def retros_since(start):
    """`Curso` of every retro created at or after `start`."""
    body = {"page_size": 100, "filter": {"timestamp": "created_time", "created_time": {"on_or_after": start.isoformat()}}}
    courses = []
    while True:
        data = notion_query(body)
        for page in data["results"]:
            sel = (page["properties"].get("Curso") or {}).get("select")
            if sel:
                courses.append(sel["name"])
        if not data.get("has_more"):
            return courses
        body["start_cursor"] = data["next_cursor"]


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

def load_status():
    try:
        return json.loads(STATUS.read_text())
    except Exception:
        return {}


def write_status(state):
    STATUS.parent.mkdir(parents=True, exist_ok=True)
    STATUS.write_text(json.dumps(state, indent=2, ensure_ascii=False))


def run(args):
    now = datetime.fromisoformat(args.now) if args.now else datetime.now(ART)
    start = cycle_start(now)
    state = load_status()
    cycle = start.date().isoformat()
    already = set(state.get("sent", {}).get(cycle, []))

    present = set(retros_since(start))
    missing = missing_courses(present)
    morning = args.morning
    already_morning = set(state.get("sent_morning", {}).get(cycle, []))
    if morning:
        to_notify = morning_to_notify(missing, already_morning)
    else:
        to_notify = [c for c in missing if OWNERS[c][1] != COORDINATOR and c not in already]
    live = args.send or args.test
    prefix = "[PRUEBA] " if args.test else ""

    print(f"cycle from {start.isoformat()} | present: {sorted(present)} | missing: {missing}")
    slack_token = keychain("slack-retros") if live else None
    for c in to_notify:
        target = COORDINATOR if args.test else OWNERS[c][1]
        text = prefix + (f"[{OWNERS[c][0]}] " if args.test else "") + (morning_text(c) if morning else owner_text(c))
        print(("send" if live else "would send"), "->", OWNERS[c][0] if not args.test else "el coordinador", "|", text)
        if live:
            dm(slack_token, target, text)
            if morning and not args.test:
                state.setdefault("sent_morning", {}).setdefault(cycle, []).append(c)
                write_status(state)
    if not morning:
        summary = prefix + summary_text(missing, bool(to_notify))
        print(("send" if live else "would send"), "-> el coordinador |", summary)
        if live:
            dm(slack_token, COORDINATOR, summary)
            if not args.test:
                state.setdefault("sent", {}).setdefault(cycle, []).extend(to_notify)
    mode = "send" if args.send else "test" if args.test else "dry-run"
    if morning:
        mode += "-morning"
    state.update({"at": datetime.now(ART).isoformat(timespec="seconds"), "exit_code": 0, "mode": mode, "cycle": cycle, "missing": missing, "error": None})
    write_status(state)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--send", action="store_true", help="really send the DMs")
    ap.add_argument("--test", action="store_true", help="send everything to el coordinador only")
    ap.add_argument("--morning", action="store_true", help="Friday 10:00 run: DM the owners still missing, no summary")
    ap.add_argument("--now", help="ISO time to act as (tests)")
    ap.add_argument("--notion-login", metavar="CLIENT_ID", help="one-time Notion OAuth login")
    args = ap.parse_args()
    try:
        if args.notion_login:
            notion_login(args.notion_login)
        else:
            run(args)
    except Exception as e:  # one line, to the status file and to el coordinador when possible
        msg = str(e).splitlines()[0][:200]
        if not args.notion_login:
            state = load_status()
            state.update({"at": datetime.now(ART).isoformat(timespec="seconds"), "exit_code": 1, "error": msg})
            write_status(state)
        print("ERROR:", msg, file=sys.stderr)
        if (args.send or args.test) and not args.notion_login:
            try:
                dm(keychain("slack-retros"), COORDINATOR, f"Falló el chequeo de retros: {msg}")
            except Exception:
                pass
        sys.exit(1)


if __name__ == "__main__":
    main()

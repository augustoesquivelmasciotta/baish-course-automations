#!/usr/bin/env python3
"""DM reminder before each weekly. No AI, no tokens: plain Slack calls.

Reads config/weeklies.json (weekday, time, minutes of notice, people) and DMs each person from the
Slack app "Notificaciones de Cursos" `aviso_min` minutes before the weekly starts.

    recordatorio-weekly                       dry run: prints what it would send, sends nothing
    recordatorio-weekly --send                sends the DMs of the weeklies due now
    recordatorio-weekly --test                sends everything to el coordinador only, marked [PRUEBA]
    recordatorio-weekly --now ISO             act as if it were that time
    recordatorio-weekly --install             rewrites the launchd plist from the config and reloads it

The Slack token lives in the macOS Keychain (`slack-retros`). The result of each run goes to
~/.batch-queue/recordatorio-weekly-status.json (#22), and a failure also reaches el coordinador by Slack.
"""
import argparse
import json
import subprocess
import sys
from datetime import datetime, timedelta
from importlib.machinery import SourceFileLoader
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CONFIG = ROOT / "config" / "weeklies.json"
STATUS = Path.home() / ".batch-queue" / "recordatorio-weekly-status.json"
LABEL = "com.example.recordatorio-weekly"
PLIST = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
LOGS = Path.home() / ".batch-queue" / "logs"
WINDOW_MIN = 30  # how late after the reminder time a run still counts (launchd delay after sleep)

# Reuse the Keychain, Slack and time helpers of retros-faltantes.
_rf = SourceFileLoader("rf", str(HERE / "retros-faltantes")).load_module()
ART, COORDINATOR, keychain, dm = _rf.ART, _rf.COORDINATOR, _rf.keychain, _rf.dm


def load_config(path=CONFIG):
    return json.loads(Path(path).read_text())


def reminder_time(weekly):
    """(weekday Monday=0, hour, minute) of the reminder: the weekly's time minus the notice."""
    h, m = map(int, weekly["hora"].split(":"))
    t = datetime(2000, 1, 3, h, m) + timedelta(days=weekly["dia"]) - timedelta(minutes=weekly["aviso_min"])
    return t.weekday(), t.hour, t.minute


def launchd_weekday(py_weekday):
    """launchd counts Sunday as 0 (Monday=1 ... Saturday=6); Python counts Monday as 0."""
    return (py_weekday + 1) % 7


def due_weeklies(weeklies, now, already_sent=()):
    """Weeklies whose reminder time today is within the last WINDOW_MIN minutes of `now`, not sent yet today."""
    now = now.astimezone(ART)
    due = []
    for w in weeklies:
        wd, h, m = reminder_time(w)
        if wd != now.weekday() or w["nombre"] in already_sent:
            continue
        at = now.replace(hour=h, minute=m, second=0, microsecond=0)
        if timedelta(0) <= now - at <= timedelta(minutes=WINDOW_MIN):
            due.append(w)
    return due


def reminder_text(weekly):
    return f"En {weekly['aviso_min']} minutos tenemos la weekly. Si no llegás a sumarte, avisale al coordinador por favor. Gracias!"


def plist_xml(weeklies, script=None):
    script = script or str(HERE / "recordatorio-weekly")
    entries = ""
    for w in weeklies:
        wd, h, m = reminder_time(w)
        entries += (
            "        <dict>\n"
            f"            <key>Weekday</key><integer>{launchd_weekday(wd)}</integer>\n"
            f"            <key>Hour</key><integer>{h}</integer>\n"
            f"            <key>Minute</key><integer>{m}</integer>\n"
            "        </dict>\n"
        )
    home = str(Path.home())
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>{LABEL}</string>

    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/env</string>
        <string>python3</string>
        <string>-I</string>
        <string>{script}</string>
        <string>--send</string>
    </array>

    <!-- One entry per weekly, at (time - notice). Written by `recordatorio-weekly --install` from config/weeklies.json. If the Mac was asleep, launchd runs it once on wake and the script accepts a {WINDOW_MIN} minute delay. -->
    <key>StartCalendarInterval</key>
    <array>
{entries}    </array>

    <key>StandardOutPath</key>
    <string>{home}/.batch-queue/logs/recordatorio-weekly.log</string>
    <key>StandardErrorPath</key>
    <string>{home}/.batch-queue/logs/recordatorio-weekly.err.log</string>

    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key>
        <string>{home}/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string>
        <key>HOME</key>
        <string>{home}</string>
    </dict>
</dict>
</plist>
"""


def install():
    weeklies = load_config()
    LOGS.mkdir(parents=True, exist_ok=True)
    PLIST.write_text(plist_xml(weeklies))
    domain = f"gui/{subprocess.run(['id', '-u'], capture_output=True, text=True).stdout.strip()}"
    subprocess.run(["launchctl", "bootout", f"{domain}/{LABEL}"], capture_output=True)  # not loaded yet is fine
    r = subprocess.run(["launchctl", "bootstrap", domain, str(PLIST)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"launchctl bootstrap failed: {r.stderr.strip()}")
    for w in weeklies:
        wd, h, m = reminder_time(w)
        print(f"{w['nombre']}: reminder at {h:02d}:{m:02d} (launchd Weekday {launchd_weekday(wd)})")
    print("installed", PLIST)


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
    today = now.astimezone(ART).date().isoformat()
    state = load_status()
    already = state.get("sent", {}).get(today, [])
    due = due_weeklies(load_config(), now, already)
    live = args.send or args.test
    prefix = "[PRUEBA] " if args.test else ""
    print(f"{now.astimezone(ART).isoformat(timespec='minutes')} | due: {[w['nombre'] for w in due]}")
    token = keychain("slack-retros") if live and due else None
    for w in due:
        for p in w["personas"]:
            target = COORDINATOR if args.test else p["slack"]
            text = prefix + (f"[{w['nombre']}] " if args.test else "") + reminder_text(w)
            print(("send" if live else "would send"), "->", "el coordinador" if args.test else p["nombre"], "|", text)
            if live:
                dm(token, target, text)
        if args.send:
            state.setdefault("sent", {}).setdefault(today, []).append(w["nombre"])
            write_status(state)
    state["sent"] = {d: v for d, v in state.get("sent", {}).items() if d >= (now.astimezone(ART).date() - timedelta(days=14)).isoformat()}
    mode = "send" if args.send else "test" if args.test else "dry-run"
    state.update({"at": datetime.now(ART).isoformat(timespec="seconds"), "exit_code": 0, "mode": mode, "due": [w["nombre"] for w in due], "error": None})
    write_status(state)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--send", action="store_true", help="really send the DMs")
    ap.add_argument("--test", action="store_true", help="send everything to el coordinador only")
    ap.add_argument("--now", help="ISO time to act as")
    ap.add_argument("--install", action="store_true", help="rewrite the launchd plist from the config and reload it")
    args = ap.parse_args()
    try:
        install() if args.install else run(args)
    except Exception as e:
        msg = str(e).splitlines()[0][:200]
        state = load_status()
        state.update({"at": datetime.now(ART).isoformat(timespec="seconds"), "exit_code": 1, "error": msg})
        write_status(state)
        print("ERROR:", msg, file=sys.stderr)
        if (args.send or args.test) and not args.install:
            try:
                dm(keychain("slack-retros"), COORDINATOR, f"Falló el recordatorio de la weekly: {msg}")
            except Exception:
                pass
        sys.exit(1)


if __name__ == "__main__":
    main()

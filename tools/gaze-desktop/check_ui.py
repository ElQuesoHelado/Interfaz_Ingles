#!/usr/bin/env python3
"""Live Niri smoke test, camera OFF. Only captures this app's own window."""
import argparse
import json
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--screenshot", default="/tmp/lingua-gaze-desktop.png")
parser.add_argument("--page",choices=("tracking","interview","diagnostic"),default="tracking")
parser.add_argument("--geometry",action="store_true",help="Show measured screen fields, camera still OFF")
args = parser.parse_args()


def windows():
    return [w for w in json.loads(subprocess.check_output(["niri", "msg", "--json", "windows"]))
            if w.get("app_id") == "pe.edu.ihc.LinguaGaze.Test"]


if windows():
    raise SystemExit("Ya hay una instancia de prueba de Lingua Mirada abierta.")
with subprocess.Popen(["bash", str(HERE / "run.sh"), "--smoke-seconds", "9", "--self-check-ui","--check-page",args.page]+(["--check-geometry"] if args.geometry else []),
                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as process:
    captured = False
    until = time.monotonic() + 7
    while time.monotonic() < until and process.poll() is None:
        found = windows()
        if found:
            time.sleep(2.5)
            subprocess.run(["niri", "msg", "action", "screenshot-window", "--id", str(found[0]["id"]),
                            "--path", str(Path(args.screenshot).resolve())], check=True)
            captured = True
            break
        time.sleep(.1)
    out, err = process.communicate(timeout=15)
    reports = [json.loads(line) for line in out.splitlines() if line.startswith('{"ok":')]
    if process.returncode or not reports or not reports[-1]["ok"] or not captured:
        raise SystemExit(f"Falló la prueba: {out}\n{err}")
    print(json.dumps(dict(checks=len(reports[-1]["checks"]), screenshot=args.screenshot, camera_opened=False)))

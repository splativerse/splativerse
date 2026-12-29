"""Run column inspections through the isolated application terminal."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def columns(seed, commands):
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, SPLATIVERSE_SETTINGS=tmp, SPLATIVERSE_OUTPUT=tmp,
                   SPLATIVERSE_PLATES=tmp, PYTHONDONTWRITEBYTECODE="1", QT_QPA_PLATFORM="offscreen")
        run = subprocess.run([ROOT/"splat", str(seed), "--terminal", "--json", "--no-session",
                              "--no-prefetch", "--socket", tmp+"/s"], cwd=ROOT, env=env, text=True,
                             check=True, timeout=90, stdout=subprocess.PIPE, input="\n".join(commands)+"\n")
    results = [e["entry"] for e in map(json.loads, run.stdout.splitlines()) if e.get("entry", {}).get("done")]
    assert [e["command"] for e in results] == commands
    return [e["details"] for e in results if e["command"].startswith("site ")]

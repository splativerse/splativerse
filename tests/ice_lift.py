"""Exercise a shared hypothetical dry ascent through ordinary application commands."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def survey(seed, body, level, mass, low, high):
    site = f"site {body} column"
    settings = [*level, "temperature-min 240 K", "temperature-max 250 K",
                f"water-fraction-min {low}", f"water-fraction-max {high}", f"molar-mass {mass} g/mol"]
    commands = ["clock set 36000", site]
    commands.extend(f"state {body}.level-{v}" for v in settings)
    commands.extend([site, f"state {body}.level-dry-exponent 0.28", site,
                     f"state {body}.level-water-fraction-min 0", site,
                     f"state {body}.level-water-fraction-max 0", site,
                     f"state {body}.level-water-fraction-max {high}", f"state {body}.level-water-fraction-min {low}",
                     site, "quit"])
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, SPLATIVERSE_SETTINGS=tmp, SPLATIVERSE_OUTPUT=tmp,
                   SPLATIVERSE_PLATES=tmp, PYTHONDONTWRITEBYTECODE="1", QT_QPA_PLATFORM="offscreen")
        run = subprocess.run([ROOT/"splat", str(seed), "--terminal", "--json", "--no-session",
                              "--no-prefetch", "--socket", tmp+"/s"], cwd=ROOT, env=env, text=True,
                             check=True, timeout=90, stdout=subprocess.PIPE, input="\n".join(commands)+"\n")
    results = [e["entry"] for e in map(json.loads, run.stdout.splitlines()) if e.get("entry", {}).get("done")]
    assert [e["command"] for e in results] == commands
    columns = [e["details"]["column"] for e in results if e["command"] == site]
    assert all(c["frame"] == body and c["system"] == str(seed) and c["seconds"] == 36000 for c in columns)
    records = [c["fields"]["bodies.column-ice-lift"] for c in columns]
    assert all(r["status"] == "unknown" and "levels" not in r for r in records[:2])
    assert [r["value"] for r in records[2:]] == ["above", "possible", "dry", "above"]
    assert records[2] == records[-1]
    fields = columns[2]["fields"]
    levels = records[2]["levels"]
    assert len(levels) == 9 and levels[0]["iceRatio"] == fields["bodies.column-ice-ratio"]["value"]
    assert levels[0]["iceRatio"][1] < 1 < levels[-1]["iceRatio"][0]
    assert levels[-1]["pressurePa"] == 0.5*fields["bodies.column-pressure"]["value"]
    print(f"{seed}/{body}  {levels[0]['pressurePa']:.2f} Pa  "
          f"first level entirely above saturation {next(i for i, x in enumerate(levels) if x['iceRatio'][0] > 1)}/8")
    return columns[2]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write both successful column observations as JSON")
    args = parser.parse_args()
    giant = survey(5775, "p5", ["pressure 100000 Pa", "radius 65650000 m"], 2.3, 0.0001, 0.0002)
    retained = survey(276, "p1", [], 28, 0.001, 0.002)
    if args.output:
        args.output.write_text(json.dumps([giant, retained], indent=2)+"\n")

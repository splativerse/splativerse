"""Select generator parts across the terminal and point provider without Ray."""
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile

app = Path(__file__).resolve().parents[1]
parts = Path(os.environ.get("SPLATIVERSE_PARTS", app.parent))


def run(home, commands, *options, reject=False):
    env = dict(os.environ, SPLATIVERSE_SETTINGS=str(home), RAY=str(home / "absent"),
               SCENES=str(parts / "bodies/looks/scenes"), DISPLAY="", WAYLAND_DISPLAY="")
    result = subprocess.run([app / "splat", "406", "--terminal", "--json", "--socket", home / "commands",
                             "--no-session", *options], input=commands, text=True, capture_output=True,
                            timeout=30, env=env)
    if reject:
        assert result.returncode and "no part" in result.stderr, result
        return
    assert result.returncode == 0, (result.stderr, result.stdout[-600:])
    return [json.loads(line) for line in result.stdout.splitlines()]


def changes(events, key):
    return [event["to"] for event in events if event.get("changed") == key]


with tempfile.TemporaryDirectory() as folder:
    home = Path(folder)
    script = "at s1\nclock set 7500\nsite p1.m1 5 12\nseed 109\nseed 406\nat s1\n"
    events = run(home, script, "--with", "companions")
    assert changes(events, "at").count("s1") == 2
    catalogs = changes(events, "bodies")
    assert all("companion-candidates" in system[0] for system in catalogs)
    selected = [next(b for b in system if b["id"] == "s1") for system in (catalogs[0], catalogs[-1])]
    assert all(row["parent"] == "star" and row["kind"] == "star" for row in selected)
    assert all({"place", "to-nearest", "ahead"} <= row.keys() for row in selected)
    assert selected[0]["place"]["value"] != selected[1]["place"]["value"]
    site, = [d["site"] for e in events if "site" in (d := e.get("entry", {}).get("details", {}))]
    assert site["systemParts"] == ["companions"] and site["sample"]["seconds"] == 7500
    assert [r["id"] for r in site["sample"]["targets"]] == ["p1.m1"]
    lights = {r["id"]: r for r in changes(events, "illumination")[-1]["p1.m1"]}
    assert set(lights) == {"star", "s1"} == {r["id"] for r in site["sources"]}
    for row in site["sources"]:
        light, flux = lights[row["id"]], row["bodies.irradiance"]
        assert light["epochSeconds"] == 7500 and flux["unit"] == "W/m2" and flux["value"] > 0
        # The selected surface point differs slightly from the body's centre.
        assert math.isclose(flux["value"], light["irradianceWm2"], rel_tol=1e-5)
    plain = run(home, "graph resolve cornell\n")
    assert all(row["id"] != "s1" for row in changes(plain, "bodies")[0])
    assert changes(plain, "graph")[-1]["result"]["source"]["value"] == "showcase/cornell"
    run(home, "", "--with", "missing-provider-part", reject=True)

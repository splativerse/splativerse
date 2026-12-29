"""Two independent coast charts and site observations from the normal terminal."""
import argparse
import collections
import csv
import json
import math
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Chart centres and the bearings that reach shore in the 8 m outlet survey.
WORLDS = [(5158, "p3", 22.6957669, -151.4135428, set()),
          (17305, "p2", 39.2745271, -70.9218431, {5, 6, 7})]


def query(seed, body, sites, life=True):
    commands = [f"site {body} {lat:.12f} {lon:.12f} within {r} filter 2 landscape" for lat, lon, r in sites]
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, SPLATIVERSE_SETTINGS=tmp, SPLATIVERSE_OUTPUT=tmp,
                   SPLATIVERSE_PLATES=tmp, PYTHONDONTWRITEBYTECODE="1", QT_QPA_PLATFORM="offscreen")
        args = [ROOT/"splat", str(seed), "--terminal", "--json", "--no-prefetch", "--no-session",
                "--socket", tmp+"/s"]
        if life:
            args += ["--with", "biosphere"]
        run = subprocess.run(args, cwd=ROOT, env=env, text=True, check=True, timeout=120,
                             stdout=subprocess.PIPE, input="\n".join(["clock set 36000", *commands, "quit", ""]))
    entries = [json.loads(line).get("entry", {}) for line in run.stdout.splitlines()]
    done = [e for e in entries if e.get("done") and e["command"].startswith("site ")]
    assert [e["command"] for e in done] == commands
    rows = []
    for e in done:
        if "site" not in e.get("details", {}):
            raise ValueError(str(e)[:500])
        site = e["details"]["site"]
        s = site["sample"]
        assert site["system"] == str(seed) and site["body"] == body and s["seconds"] == 36000
        assert s["resolutionM"] == 2 and ("biosphere" in site.get("systemParts", [])) == life
        rows.append(s)
    return rows


def trace(chart):
    t = chart["targets"][0]
    step = t["bodies.landscape-spacing"]
    g = step["grid"]
    assert g["order"] == "east then north from southwest" and step["unit"] == "m"
    n, h, sea = g["side"], g["groundM"], g["seaLevelM"]
    route = t["bodies.catchment-area"]["route"]
    receivers = route["receivers"]
    assert len(receivers) == len(h) == n*n

    def inset(i):
        x, y = divmod(i, n)
        return min(x, y, n-1-x, n-1-y)

    by_outlet = collections.defaultdict(list)
    paths = {}
    for i, z in enumerate(h):
        if z <= sea:
            assert receivers[i] == -1
            continue
        path = [i]
        length = 0.
        while (j := receivers[path[-1]]) != -1:
            assert j not in path and 0 <= j < len(h)
            hop = math.dist(divmod(j, n), divmod(path[-1], n))
            assert 1 <= hop <= math.sqrt(2)
            path.append(j)
            length += step["value"] * hop
        paths[i] = (length, path)
        by_outlet[path[-1]].append(i)
    assert sum(map(len, by_outlet.values())) == len(paths)
    for end, group in by_outlet.items():
        assert math.isclose(route["areasM2"][end], len(group) * step["value"]**2)
    # Two sample intervals insulate the selected land and outlet from open edges.
    good = [i for i, land in by_outlet.items() if h[i] <= sea and min(map(inset, [i, *land])) >= 2]
    assert good, "No interior catchment reaches a submerged outlet"
    end = max(good, key=lambda i: (len(by_outlet[i]), -i))
    basin = by_outlet[end]
    length, path = max(paths[i] for i in basin)
    return dict(cells=basin, areaM2=route["areasM2"][end], path=path, lengthM=length,
                inset=min(map(inset, [end, *basin])), dryCells=len(paths),
                drainingToSea=sum(len(v) for i, v in by_outlet.items() if h[i] <= sea),
                needsOverflow=any(h[receivers[i]] > h[i] for i in basin))


def position(anchor, east, north, radius):
    lat, lon = (math.radians(anchor[k+"Deg"]) for k in ("latitude", "longitude"))
    a, b = math.hypot(east, north) / radius, math.atan2(east, north)
    target = math.asin(math.sin(lat)*math.cos(a) + math.cos(lat)*math.sin(a)*math.cos(b))
    shift = math.atan2(math.sin(b)*math.sin(a)*math.cos(lat), math.cos(a)-math.sin(lat)*math.sin(target))
    return math.degrees(target), (math.degrees(lon+shift)+180) % 360 - 180


def run(seed, body, lat, lon, shores, output):
    centre = (lat, lon, 960)
    chart, = query(seed, body, [centre])
    control, = query(seed, body, [centre], False)
    t, other = chart["targets"][0], control["targets"][0]
    for key in ("bodies.landscape-spacing", "bodies.catchment-area", "bodies.horizon", "bodies.drain-outlet"):
        assert t[key] == other[key], key
    assert "life.cover" not in other
    basin = trace(chart)
    g = t["bodies.landscape-spacing"]["grid"]
    n, step = g["side"], t["bodies.landscape-spacing"]["value"]
    route = [(i%n-n//2, i//n-n//2) for i in basin["path"]]
    points = [(*position(chart["anchor"], x*step, y*step, g["referenceRadiusM"]), 8) for x, y in route]
    samples = query(seed, body, points)
    profile, length = [], 0.
    for j, (i, raw) in enumerate(zip(basin["path"], samples, strict=True)):
        if j:
            length += step * math.dist(route[j], route[j-1])
        a = raw["targets"][0]

        def get(k):
            return a["bodies."+k]["value"]

        z = get("site-elevation")
        assert abs(z-g["groundM"][i]) < .001, (i, z, g["groundM"][i])
        assert get("interface-phase") == ("solid" if z > g["seaLevelM"] else "liquid")
        cover = a["life.cover"]["value"]
        if i == basin["path"][-1]:
            assert math.isclose(get("liquid-depth"), g["seaLevelM"]-z, abs_tol=.001)
            assert get("bed-grade") >= 0 and len(get("liquid-reach")) == 8
            assert get("soil-rooting") is None and cover is None
            assert a["bodies.substrate-material"]["status"] == "unknown"
            assert {k for k, edge in enumerate(get("liquid-edge")) if not edge} == shores
        else:
            assert get("liquid-depth") is None and get("soil-rooting") is not None
            assert cover and 0 <= cover[1] <= 1
        profile.append(dict(seed=seed, body=body, cell=i, metres=round(length, 2),
                            lat=points[j][0], lon=points[j][1], heightAboveSeaM=round(z-g["seaLevelM"], 4),
                            riseOverRun=get("site-grade"), interface=get("interface-material"),
                            substrate=a["bodies.substrate-material"]["status"], rootable=get("soil-rooting"),
                            soilMoisture=get("soil-moisture"), rainKgM2Day=get("land-rain"),
                            ground=cover[0] if cover else None, canopy=cover[1] if cover else None,
                            coverStatus=a["life.cover"]["status"], climateSupportM=a["bodies.land-rain"].get("resolutionM")))
    assert math.isclose(basin["lengthM"], length)
    dry = profile[:-1]
    for field in ("soilMoisture", "canopy"):
        values = [row[field] for row in dry]
        assert max(values) - min(values) > .01, (seed, field)
    print(f'{seed}/{body} · {len(profile)} stops · {length:.1f} m · '
          f'outlet depth {-profile[-1]["heightAboveSeaM"]:.3f} m', flush=True)
    if output:
        record = dict(basin=basin, chart=chart, samples=samples)
        (output / f"{seed}.json").write_text(json.dumps(record, separators=(",", ":")) + "\n")
    return profile


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="New directory for the two charts and profiles.csv")
    folder = parser.parse_args().output
    if folder:
        folder.mkdir(parents=True)
    data = [row for world in WORLDS for row in run(*world, folder)]
    if folder:
        with (folder / "profiles.csv").open("w", newline="") as f:
            out = csv.DictWriter(f, fieldnames=list(data[0]))
            out.writeheader()
            out.writerows(data)

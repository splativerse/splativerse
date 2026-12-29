"""Collect three coastal catchments and an independently centred seam control."""

import math

import catchments


# Centres straddle 135° W, one interval east and south apart.
WEST = (2.158599853516, -135.000287987272, 960)
EAST = (2.158024287579, -134.999712012947, 960)


def _seam(chart, outlet_offset):
    # trace checks adjacency, cycles and area conservation for every outlet.
    # The largest group is elsewhere. Follow the surveyed shore outlet here.
    catchments.trace(chart)
    target = chart["targets"][0]
    spacing = target["bodies.landscape-spacing"]
    grid = spacing["grid"]
    n, step = grid["side"], spacing["value"]
    assert (n, step) == (31, 64)
    h, sea = grid["groundM"], grid["seaLevelM"]
    flow = target["bodies.catchment-area"]["route"]
    outlet = n * n // 2 + outlet_offset
    assert h[outlet] <= sea
    paths = {}
    for i, z in enumerate(h):
        if z <= sea:
            continue
        path = [i]
        length = 0.0
        while (j := flow["receivers"][path[-1]]) != -1:
            length += step * math.dist(divmod(path[-1], n), divmod(j, n))
            path.append(j)
        if path[-1] == outlet:
            paths[i] = length, path
    assert paths and flow["areasM2"][outlet] == len(paths) * step**2
    assert all(2 <= v < n - 2 for i in [*paths, outlet] for v in divmod(i, n))
    _, path = max(paths.values())
    assert all(h[i] > h[j] for i, j in zip(path, path[1:]))

    # At low latitude the dominant axis changes from -Z to -X at 135° W.
    def longitude(i):
        y, x = divmod(i, n)
        lat, lon = catchments.position(
            chart["anchor"], (x - n // 2) * step, (y - n // 2) * step, grid["referenceRadiusM"]
        )
        assert abs(lat) < 30
        return lon

    dry = [longitude(i) for i in path[:-1]]
    assert any(a < -135 < b for a, b in zip(dry, dry[1:]))
    return path, list(paths)


def _check_translation(west, east):
    t, u = west["targets"][0], east["targets"][0]
    g, f = (s["bodies.landscape-spacing"]["grid"] for s in (t, u))
    assert (g["seaLevelM"], g["referenceRadiusM"]) == (f["seaLevelM"], f["referenceRadiusM"])
    n = g["side"]
    # The same outlet lies east of the west centre and north of the east centre.
    path, members = _seam(west, 1)
    shifted_path, shifted_members = _seam(east, n)
    delta = n - 1
    assert shifted_path == [i + delta for i in path]
    assert shifted_members == [i + delta for i in members]
    a, b = (s["bodies.catchment-area"]["route"] for s in (t, u))
    for i in [*members, path[-1]]:
        assert abs(g["groundM"][i] - f["groundM"][i + delta]) < 0.001
        assert a["areasM2"][i] == b["areasM2"][i + delta]
        if i != path[-1]:
            assert a["receivers"][i] + delta == b["receivers"][i + delta]
    return path, members


def load_charts():
    charts = {}
    east = None
    for seed, body, lat, lon, _ in catchments.WORLDS:
        sites = [(lat, lon, 960)]
        if (seed, body) == (5158, "p3"):
            sites.extend([WEST, EAST])
        coast, *controls = catchments.query(seed, body, sites)
        if controls:
            west, east = controls
            charts["seam"] = (west, *_check_translation(west, east))
        basin = catchments.trace(coast)
        charts[str(seed)] = coast, basin["path"], basin["cells"]
    assert east is not None, "Missing seam survey for 5158/p3"
    return charts, east

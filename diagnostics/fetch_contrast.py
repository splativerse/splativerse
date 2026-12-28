"""Compare exposure along a single wet transect of Ray's saved shoreline grid."""
from html import escape
import math


def _points(data, grid):
    """Measure geometry once for all speeds. Use Ray's north-up report convention."""
    n, step = data["side"], data["step"]
    probe = data["probe"]
    x = n / 2 + probe["eastM"] / step
    y = n / 2 - probe["northM"] / step

    def direction(i):
        angle = math.radians(data["toward"] + 15 * i)
        return -math.sin(angle), math.cos(angle), math.exp(-.5 * i * i)

    rays = [direction(i) for i in range(-2, 3)]
    dx, dy, _ = rays[2]

    def wet(u, v):
        return grid[int(v + .5) * n + int(u + .5)] == 0

    def candidate(u, v):
        return .2 * n <= u <= .8 * n and .2 * n <= v <= .8 * n and wet(u, v)

    # Stay on the first connected run through the original probe. Restrict
    # candidate points to the central 60% so both are visible on the map.
    def reach(sign):
        for i in range(1, 3 * n):
            u, v = x + sign * i * dx / 2, y + sign * i * dy / 2
            if not candidate(u, v):
                return i - 1
        return 0

    def distance(u, v, a, b):
        # Match FetchGrid's half-cell marching and nearest cell centres.
        for i in range(1, 3 * n):
            p, q = u + i * a / 2, v + i * b / 2
            if not (0 <= p < n - 1 and 0 <= q < n - 1):
                return None
            if not wet(p, q):
                return i * step / 2
        return None

    if n < 5 or not candidate(x, y):
        return {"status": "unavailable", "reason": "The probe is outside the central water region."}
    up, down = reach(1), reach(-1)
    inset = round(.1 * (up + down))
    pair = {}
    for name, offset in (("sheltered", up - inset), ("open", inset - down)):
        u, v = x + offset * dx / 2, y + offset * dy / 2
        lengths = [distance(u, v, a, b) for a, b, _ in rays]
        if None in lengths:
            return {"status": "unavailable", "reason": "An upwind ray reached the grid edge before land."}
        mean = sum(d * r[2] for d, r in zip(lengths, rays)) / sum(r[2] for r in rays)
        pair[name] = dict(eastM=(u - n / 2) * step, northM=(n / 2 - v) * step,
                          directFetchM=lengths[2], fetchM=mean, edge=False, directEdge=False)
    if any(pair["sheltered"][k] < 4 * step or pair["open"][k] < 2 * pair["sheltered"][k]
           for k in ("directFetchM", "fetchM")):
        return {"status": "unavailable", "reason": "Insufficient resolved fetch contrast on this transect."}
    return {"status": "available", **pair}


def compare(samples, grid):
    """Interpolate the provider's wave table just like the interactive map."""
    pair = _points(samples[0], grid)
    if pair["status"] != "available":
        return [pair] * len(samples)
    results = []
    for data in samples:
        row = {"status": "available"}
        for name in ("sheltered", "open"):
            point = pair[name]
            fetch = point["fetchM"]
            waves = data["waves"]
            if not waves[0][0] <= fetch <= waves[-1][0]:
                return [{"status": "unavailable", "reason": "Fetch outside the wave table."}] * len(samples)
            for a, b in zip(waves, waves[1:]):
                if fetch <= b[0]:
                    t = math.log(fetch / a[0]) / math.log(b[0] / a[0])
                    fields = ("totalSlopeVariance", "longWaveSlopeVariance", "heightRmsM")
                    row[name] = {**point, **{k: p + (q - p) * t for k, p, q in zip(fields, a[1:], b[1:])}}
                    break
        results.append(row)
    return results


def table(data, contrast, address):
    title = f'<h2>Saved comparison · {data["speed"]:g} m/s toward {data["toward"]}°</h2>'
    if contrast["status"] != "available":
        return title + '<p>' + escape(contrast["reason"]) + '</p>'
    rows = []
    for name in ("sheltered", "open"):
        p = contrast[name]
        rows.append(f'<tr><th scope="row">{name.title()}</th>'
                    f'<td>{p["eastM"]:+.0f}</td><td>{p["northM"]:+.0f}</td>'
                    f'<td>{p["directFetchM"]:.0f}</td><td>{p["fetchM"]:.0f}</td>'
                    f'<td>{p["heightRmsM"]:.4g}</td><td>{p["longWaveSlopeVariance"]:.4g}</td></tr>')
    return title + f"""
<p class="small">Signed offsets from <code style="overflow-wrap:anywhere">{escape(address)}</code> on the saved map.
Turning the wind above leaves this comparison fixed.</p>
<div style="overflow-x:auto"><table style="border-spacing:1em .4em;text-align:right">
<thead><tr><th>Water</th><th>East (m)</th><th>North (m)</th><th>Direct (m)</th>
<th>Smoothed (m)</th><th>Height RMS (m)</th><th>Long-wave slope variance</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<p class="small">Both points lie on a continuous stretch of water through the initial probe.
Shelter means a shorter upwind reach at equal wind speed. All five rays reached land at each point.
Wave values interpolate the saved table in log distance. Slope variance is dimensionless.
The grid can miss small islands and narrow passages.</p>"""

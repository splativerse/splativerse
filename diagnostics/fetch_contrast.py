"""Present comparison probes supplied by Ray's shoreline sampler."""
from html import escape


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
Ray calculated a wave spectrum at each measured fetch. Slope variance is dimensionless.
The grid can miss small islands and narrow passages.</p>"""

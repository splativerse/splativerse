"""Export a completed site observation unchanged, independently of the live camera."""
from html import escape
import json
from pathlib import Path
import re


def cell(value):
    if value is None:
        return '—'
    if isinstance(value, float):
        return format(value, '.9g')
    return escape(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, allow_nan=False))


def table(caption, columns, rows):
    headings = ''.join(f'<th scope="col">{cell(label)}</th>' for label in columns)
    records = ''.join('<tr>' + ''.join(f'<td>{cell(value)}</td>' for value in row) + '</tr>' for row in rows)
    return f'<div><table><caption>{escape(caption)}</caption><thead><tr>{headings}</tr></thead><tbody>{records}</tbody></table></div>'


def run(args, session, folder: Path, _ray):
    if args:
        raise ValueError('Use tool site-report after inspecting a location.')
    site = session.get('site')
    if not isinstance(site, dict) or not site:
        raise ValueError('Inspect a location first with Inspect site or site BODY LAT LON.')
    sample, frame = site.get('sample'), site.get('frame')
    if not isinstance(sample, dict) or not isinstance(frame, dict) or not isinstance(sample.get('targets'), list):
        raise ValueError('The selected observation has no sample or local frame.')
    summary = (f"System {site['system']} · {site['body']} · {frame['latitude']}°, {frame['longitude']}°"
               f" · {sample['seconds']} s · radius {sample['radius']} m")
    html = ['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Site observation</title>
<style>body{background:#121820;color:#edf2f5;font:15px/1.5 system-ui;margin:3vw}
h1,caption{color:#ffbc77;text-align:left}caption{font-size:1.3em;margin-top:1.3em}
div{overflow-x:auto}table{border-collapse:collapse;width:100%}th,td{text-align:left;vertical-align:top;padding:.5em;
border-bottom:1px solid #45505d}th,summary{color:#9ed4da;white-space:nowrap}td{font-variant-numeric:tabular-nums}
td:first-child,td:nth-child(2){white-space:nowrap}summary{cursor:pointer}details{margin-top:1em}</style>
<h1>Site observation</h1>''', f'<p>{escape(summary)}</p>',
            table('Recorded sample', ['Property', 'Value'], [
                ('Reality', sample.get('reality')), ('Revision', sample.get('revision')),
                ('Host', site.get('host')), ('Frame', sample.get('frame')),
                ('Geographic anchor', site.get('anchorStatus', 'unconfirmed')),
                ('Filter width (m)', sample.get('resolutionM'))])]
    evidence = sample.get('shoreline')
    region = site.get('mapCell')
    if isinstance(region, dict):
        if region.get('status') == 'available':
            color = region.get('color', '')
            html.append(table('Standpoint at the centre only',
                              ['Layer', 'Code', 'Category', 'Column', 'Row', 'Width', 'Height', 'Dark palette'],
                              [[region.get(key) for key in ('layer', 'letters', 'words', 'column', 'row',
                                                           'width', 'height', 'color')]]))
            swatch = (f'<span style="background:{color}">&nbsp;&nbsp;&nbsp;</span> '
                      if isinstance(color, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', color) else '')
            html.append(f'<p>{swatch}{cell(region.get("provenance"))} · {cell(region.get("validity"))}</p>')
        else:
            html.append(f'<p>Standpoint map unavailable · {cell(region.get("none"))}</p>')
    if isinstance(evidence, dict):
        points = evidence.get('points', [evidence])
        if not isinstance(points, list) or any(not isinstance(p, dict) for p in points):
            raise ValueError('Invalid terrain observations.')
        html.append(table('Projected terrain', ['Site', 'Latitude (°)', 'Longitude (°)', 'Ground (m)', 'Depth (m)', 'Sea covered'],
                          [(p.get('name', 'centre'), p.get('latitudeDeg'), p.get('longitudeDeg'),
                            p.get('groundM'), p.get('depthM'), p.get('seaCovered')) for p in points]))
        if len(points) > 1:
            html.append('<p>The wet share counts sampled points. Total flooded area is unknown.</p>')
    lights = site.get('sources', [])
    if not isinstance(lights, list):
        raise ValueError('Invalid illumination sources.')
    if lights:
        html.append('<h2>Incident light at the selected point</h2>'
                    '<p>Irradiance assumes a surface facing each source, before shading or absorption. '
                    'Offsets use local east, up and south axes.</p>')
    for index, target in enumerate(lights + sample['targets']):
        if lights and index == len(lights):
            html.append('<h2>Selected body</h2>')
        if not isinstance(target, dict):
            raise ValueError('Invalid observation target.')
        rows, sources = [], []
        for key, fact in target.items():
            if not isinstance(fact, dict) or 'status' not in fact:
                continue
            rows.append((key, fact.get('status'), fact.get('value'), fact.get('unit'), fact.get('uncertainty'),
                         fact.get('none') or fact.get('note')))
            sources.append((key, fact.get('provider'), fact.get('revision'), fact.get('method'),
                            fact.get('validity'), fact.get('resolutionM')))
        rows.sort(key=lambda row: row[1] != 'available')
        html.append(table(str(target.get('id', 'Observations')),
                          ['Field', 'Status', 'Value', 'Unit', 'Uncertainty', 'Notes'], rows))
        html.append('<details><summary>Sources and limits</summary>')
        html.append(table('Field provenance', ['Field', 'Provider', 'Revision', 'Method', 'Validity', 'Filter (m)'], sources))
        html.append('</details>')
    html.append('<p>Values belong to the recorded site and epoch. A dash marks an unspecified entry.</p></html>')
    data, report = folder / 'site.json', folder / 'site.html'
    data.write_text(json.dumps(site, ensure_ascii=False, allow_nan=False, indent=2) + '\n', encoding='utf-8')
    report.write_text('\n'.join(html), encoding='utf-8')
    return {'summary': summary, 'details': {'data': str(data), 'reports': [str(report)],
                                            'text': 'Recorded site at the time of inspection.'}}

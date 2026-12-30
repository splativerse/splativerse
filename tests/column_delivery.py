"""Check which graph observations survive a visit to a column through ./splat."""
import json
import math
import os
from pathlib import Path
import subprocess

from column_session import columns, ROOT
from provider_survey import SITES

SHEET = 'bodies.column-ice-sheet'


def check(seed, body, bodies):
    system = 'kept-278.jsonl' if seed == 278 else str(seed)
    source = ((bodies / 'system' / system).read_text() if seed == 278
              else json.dumps(dict(id='star', seed=seed)) + '\n')
    query = f'site {body} column 0 0'
    commands = ['clock set 0', query, 'clock set 36000', query]
    if seed == 278:
        commands += ['state p7.level-pressure 100000 Pa', 'state p7.level-radius 64000000 m', query]
    if (seed, body) == (10, 'p9'):
        commands += ['state p9.level-wind-source ascent', query]
    results = columns(seed, commands + ['quit'])
    assert len(results) == commands.count(query)
    for seconds, report in zip((0, 36000), results[:2], strict=True):
        col = report['column']
        assert col['system'] == system and col['frame'] == body and col['seconds'] == seconds
        assert col['metres'] == [0, 0, 1] and col['radius'] == 0 and 'anchor' not in col
        assert col['direction'] == dict(latitudeDeg=0, longitudeDeg=0)
        assert col['reality'] and col['revision']
        args = [bodies / 'build/bin/sample', body, '0', '0', '1', str(seconds), '0',
                '--reality='+col['reality'], '--revision='+col['revision'], body]
        direct, = json.loads(subprocess.check_output(args, text=True, input=source, timeout=15))['targets']
        for prefix, group in (('bodies.envelope-', 'envelope'), ('bodies.column-', 'fields')):
            facts = {k: v for k, v in direct.items() if k.startswith(prefix)}
            assert facts and col[group] == facts, (system, body, group, [
                k for k in facts.keys() | col[group].keys() if facts.get(k) != col[group].get(k)])
        assert len(col['envelope']) == 7 and 'bodies.column-ice-optics' in col['fields']
    if seed == 278:
        base, stated = (item['column'] for item in results[1:])
        assert base['revision'] != stated['revision'] and base['reality'] == stated['reality']
        assert base['seconds'] == stated['seconds']
        assert base['envelope'] == stated['envelope']
        assert base['envelope']['bodies.envelope-wind']['origin'] == 'drawn'
        assert base['fields']['bodies.column-pressure']['status'] == 'unknown'
        assert stated['fields']['bodies.column-pressure']['value'] == 100000
        assert stated['fields']['bodies.column-radius']['value'] == 64000000
        assert stated['envelope']['bodies.envelope-radius']['value'] != 64000000
    if (seed, body) == (10, 'p9'):
        # Requesting wind cannot create a carrier on an airless mineral plain.
        for report in results[1:]:
            sheet = report['column']['fields'][SHEET]
            assert sheet['status'] == 'inapplicable' and sheet['value'] is None and sheet['none']
            assert not {'ascentWind', 'driftRadPerSec', 'rgbaSha256'}.intersection(sheet)
    print(system, body, len(col['fields']), 'column and', len(col['envelope']), 'envelope readings at both epochs')


def check_wind(bodies, seed, body, latitude, settings):
    site = f'site {body} column {latitude} 0'
    level = f'state {body}.level-'
    commands = ['clock set 36000', *(level + s for s in settings), site,
                level + 'east-wind -25 m/s', site, 'undo', level + 'wind-source ascent', site,
                'clock set 12957624', site, 'quit']
    reports = columns(seed, commands)
    missing, stated, first, later = (r['column']['fields'][SHEET] for r in reports)
    assert missing['status'] == 'unknown' and 'wind' in missing['none'] and 'ascentWind' not in missing
    # A westward wind alone is not evidence that the provider estimated it.
    assert stated['status'] == 'available' and 'ascentWind' not in stated
    assert 'wind from ascent' not in reports[1]['text']
    wind = first['ascentWind']
    radius = wind['speedRadiusM']
    assert math.isclose(stated['driftRadPerSec'] * radius, -25)
    assert wind['method'] == 'ascent' and wind['speedMps'] < 0 and wind['spinRadPerSec'] > 0
    assert wind['centroidRadiusM'] > wind['referenceRadiusM'] > 0
    if 'ice-source regional' in settings:
        assert wind['profiles'] > 1 and radius == wind['referenceRadiusM']
        assert first['regional']['step'] != later['regional']['step']
    else:
        assert wind['profiles'] == 1 and radius == wind['centroidRadiusM']
        assert wind['referenceRadiusM'] == 65650000

    # Compare the terminal's inferred wind to a separately constructed graph.
    args = [bodies / 'build/bin/system', str(seed), '--with', 'climate']
    for item in (*settings, 'wind-source ascent'):
        args += ['--set', body + '.level-' + item.replace(' ', '=', 1)]
    source = subprocess.check_output(args, timeout=15)
    for seconds, report in zip((36000, 12957624), reports[2:], strict=True):
        col = report['column']
        assert (col['system'], col['frame'], col['seconds']) == (str(seed), body, seconds)
        assert 'wind from ascent' in report['text'] and 'm/s westward' in report['text']
        sheet = col['fields'][SHEET]
        assert sheet['status'] == 'available' and sheet['ascentWind'] == wind
        assert 'upperDriftRadPerSec' not in sheet and 'momentum' not in sheet
        drift = sheet['driftRadPerSec']
        assert math.isclose(drift * radius, wind['speedMps'])
        assert math.isclose(sheet['phaseRad'], math.remainder(seconds * drift, math.tau), abs_tol=1e-10)
        sample = [bodies / 'build/bin/sample', body, *map(str, col['metres']), str(seconds), '0',
                  '--reality='+col['reality'], '--revision='+col['revision'], body]
        direct, = json.loads(subprocess.check_output(sample, input=source, timeout=15))['targets']
        assert sheet == direct[SHEET], (seed, body, seconds)
    print(f"{seed}/{body}   ascent {wind['speedMps']:.6g} m/s   {wind['profiles']} profiles")


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to enable delivery checks.')
    parts = Path(os.environ.get('SPLATIVERSE_PARTS', ROOT.parent))
    for seed, body in SITES:
        check(seed, body, parts / 'bodies')
    check_wind(parts / 'bodies', 704, 'p2', 80, ['ice-source regional', 'ice-extinction 0.25 m2/kg'])
    check_wind(parts / 'bodies', 5775, 'p5', 0, [
        'pressure 100000 Pa', 'radius 65650000 m', 'molar-mass 2.3 g/mol', 'dry-exponent 0.28',
        'temperature-min 240 K', 'temperature-max 250 K', 'water-fraction-min 0.0001',
        'water-fraction-max 0.0002', 'ice-extinction 6 m2/kg'])

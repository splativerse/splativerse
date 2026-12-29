"""Compare the regional ice field with independent directional column probes."""
import argparse
from collections import Counter
import json
from pathlib import Path

from column_session import columns
from epoch_ice import ICE
from seasonal_ice import ABSENT, KEY as ANNUAL, REFERENCE

REGIONAL = 'bodies.column-regional-ice'
LATITUDES = range(-90, 91, 10)
SHARED = ('resolutionM', 'pressurePa', 'yearSeconds', 'yearFraction', 'step', 'solarDeclinationDeg')
NOW, LATER = 36000, 12957624


def compare(field, points):
    assert field['status'] == 'available' and field['validity'] and 'none' not in field
    assert field['resolutionM'] > 0 and field['pressurePa'] > 0 and field['yearSeconds'] > 0
    assert 0 <= field['yearFraction'] < 1 and -90 <= field['solarDeclinationDeg'] <= 90
    assert type(field['step']) is int and field['step'] == int(24 * field['yearFraction'])
    counts = Counter()
    for lat, row, point in zip(LATITUDES, field['zones'], points, strict=True):
        assert point['direction'] == dict(latitudeDeg=lat, longitudeDeg=0)
        obs = point['fields'][ICE]
        status = obs['status']
        if status == 'available':
            assert obs['latitudeDeg'] == lat and all(field[k] == obs[k] for k in SHARED), obs
            assert 0 <= obs['value'] <= obs['waterKgM2'] and obs['startK'] > 0
            expected = dict(latitudeDeg=lat, status=status, iceKgM2=obs['value'],
                            waterKgM2=obs['waterKgM2'], startK=obs['startK'])
            counts['positive' if obs['value'] > 0 else 'zero'] += 1
        else:
            assert status in ('unsupported', 'unknown', 'inapplicable')
            assert obs['value'] is None and obs['none']
            expected = dict(latitudeDeg=lat, status=status, none=obs['none'])
            counts[status] += 1
        assert row == expected, (row, expected)
    assert type(field['value']) is int and field['value'] == counts['positive'] + counts['zero']
    return counts


def survey(seed, body, output):
    site = f'site {body} column'
    zones = f'{site} zones'
    clock = f'clock set {NOW}'

    def run(label, commands):
        results = columns(seed, [clock, *commands, 'quit'])
        if output:
            path = output / f'{seed}-{body}-{label}.json'
            path.write_text(json.dumps(results, allow_nan=False, indent=2) + '\n')
        seconds = NOW
        queries = []
        for cmd in commands:
            if cmd.startswith('clock set '):
                seconds = int(cmd.split()[-1])
            elif cmd.startswith('site '):
                queries.append((cmd, seconds))
        for (cmd, seconds), result in zip(queries, results, strict=True):
            col = result['column']
            assert (col['system'], col['frame'], col['seconds']) == (str(seed), body, seconds)
            fields = col['fields']
            assert (REGIONAL in fields) == (cmd == zones)
            if cmd == zones:
                assert 'direction' not in col and 'Regional ice · ' in result['text']
                assert fields[REGIONAL]['unit'] == '' and fields[REGIONAL]['provider'] == REGIONAL
            if label != 'dry':
                assert fields['bodies.column-ice-sheet']['value'] is None
        return [r['column'] for r in results]

    if (seed, body) in ABSENT:
        report, point = run('absent', [zones, f'{site} 70 0'])
        assert point['direction'] == dict(latitudeDeg=70, longitudeDeg=0)
        field, obs = report['fields'][REGIONAL], point['fields'][ICE]
        assert field['status'] == obs['status'] == ABSENT[seed, body]
        assert field['value'] is obs['value'] is None and field['none'] == obs['none'] and field['none']
        assert field.keys() == obs.keys()
        print(f'{seed}/{body}   {field["status"]}')
        return Counter()

    probes = [f'{site} {lat} 0' for lat in LATITUDES]
    first, *points, moved, plain = run('survey', [zones, *probes, zones, site])
    assert 'direction' not in plain
    field = first['fields'][REGIONAL]
    assert moved['fields'][REGIONAL] == field
    counts = compare(field, points)
    assert counts['positive'] and counts['unsupported']

    if seed == 704:
        # A new process starts at the same epoch, advances, then rewinds.
        replay = [zones, f'clock set {LATER}', zones, *probes, clock, zones]
        fresh, later, *shifted, rewind = run('replay', replay)
        assert fresh['fields'][REGIONAL] == rewind['fields'][REGIONAL] == field
        other = later['fields'][REGIONAL]
        compare(other, shifted)
        assert other['step'] != field['step'] and other['zones'] != field['zones']
        assert all(a['fields'][ANNUAL] == b['fields'][ANNUAL] for a, b in zip(points, shifted, strict=True))
    if seed == 276:
        # A stated dry parcel has its own zero stock, even where the climate trial retains ice.
        parcel = ['temperature-min 240 K', 'temperature-max 250 K', 'water-fraction-min 0',
                  'water-fraction-max 0', 'dry-exponent 0.28', 'molar-mass 28 g/mol']
        edits = [f'state {body}.level-{setting}' for setting in parcel]
        probe = f'{site} -60 90'
        shifted, point, dry = run('dry', [probe, *edits, probe, zones])
        assert shifted['fields']['bodies.column-ice-stock']['value'] is None
        assert dry['fields']['bodies.column-ice-stock']['value'] == [0, 0]
        assert dry['fields'][REGIONAL] == field
        assert point['direction'] == shifted['direction'] == dict(latitudeDeg=-60, longitudeDeg=90)
        assert point['fields'][ICE]['value'] > 0
        original = points[LATITUDES.index(-60)]['fields']
        for key in (ANNUAL, ICE):
            assert point['fields'][key] == shifted['fields'][key] == original[key]
    print(f'{seed}/{body}   {dict(counts)}')
    return counts


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    folder = parser.parse_args().output
    if folder:
        folder.mkdir()
    totals = Counter(positive=0, zero=0, unsupported=0, unknown=0, inapplicable=0)
    for world in REFERENCE | ABSENT:
        totals.update(survey(*world, folder))
    print(f'{NOW} s   {sum(totals.values())} zones   {dict(totals)}')

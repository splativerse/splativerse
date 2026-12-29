"""Replay a stated optical band supplied by the current orbital ice trial."""
import argparse
import json
import math
from pathlib import Path

from column_session import columns
from epoch_ice import ICE

SHEET = 'bodies.column-ice-sheet'


def observe(seed, body, latitude, probes, output, *, check_wind=False):
    commands = ['clock set 0', f'state {body}.level-ice-latitude {latitude} degree',
                f'state {body}.level-ice-extinction 2 m2/kg']
    if check_wind:
        commands.append(f'site {body} column {latitude} 0')
    commands.append(f'state {body}.level-east-wind 25 m/s')
    for seconds, lat in probes:
        commands.extend([f'clock set {seconds}', f'site {body} column {lat} 0'])
    results = columns(seed, commands + ['quit'])
    if output:
        (output/f'{seed}-{body}.json').write_text(json.dumps(results, allow_nan=False, indent=2))
    if check_wind:
        probes = [(0, latitude), *probes]
    for (seconds, lat), result in zip(probes, results, strict=True):
        col = result['column']
        assert (col['system'], col['frame'], col['seconds']) == (str(seed), body, seconds)
        assert col['direction'] == dict(latitudeDeg=lat, longitudeDeg=0)
    return [r['column']['fields'] for r in results]


def absent(sheet, status):
    assert sheet['status'] == status and sheet['value'] is None and sheet['none'], sheet
    assert not {'band', 'rgbaSha256', 'probe'}.intersection(sheet)


def replay(output):
    times = (0, 12957624, 0)
    probes = [(t, lat) for t in times for lat in (80, 0)]
    initial, *rows = observe(704, 'p2', 80, probes, output, check_wind=True)
    absent(initial[SHEET], 'unknown')
    assert 'level-east-wind' in initial[SHEET]['none']
    assert initial[ICE] == rows[0][ICE]
    assert rows[:2] == rows[-2:]
    peaks = []
    for seconds, north, equator in zip(times, rows[::2], rows[1::2], strict=True):
        ice = north[ICE]
        assert ice['status'] == 'available' and ice['latitudeDeg'] == 80 and ice['value'] > 0
        # The local trial can fail even while the selected band is active.
        assert equator[ICE]['status'] == 'unsupported'
        sheet, outside = north[SHEET], equator[SHEET]
        assert sheet['status'] == 'available' and sheet['value'] >= 2*ice['value']
        assert sheet['band'] == dict(latitudeDeg=80, step=ice['step'], iceKgM2=ice['value'])
        assert sheet['driftRadPerSec'] > 0
        phase = math.remainder(seconds*sheet['driftRadPerSec'], math.tau)
        assert math.isclose(sheet['phaseRad'], phase, abs_tol=1e-10)
        assert len(sheet['rgbaSha256']) == 64
        assert outside == dict(sheet, probe=outside['probe'])
        assert outside['probe']['opticalDepth'] == outside['probe'].get('resolvedDepth', 0) == 0
        peaks.append(sheet['value'])
    assert peaks[0] > peaks[1] > 0
    print('704/p2 at 80°   peak depth', ' → '.join(f'{p:.6g}' for p in peaks), '  equator clear')


def rejected(output):
    fields, = observe(276, 'p1', 70, [(0, 70)], output)
    assert fields[ICE]['status'] == 'unsupported'
    absent(fields[SHEET], 'unsupported')
    print('276/p1 at 70°   unsupported step, no sheet')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    folder = parser.parse_args().output
    if folder:
        folder.mkdir()
    replay(folder)
    rejected(folder)

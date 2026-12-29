"""Replay a seasonal ice band with partial angular momentum transfer."""
import argparse
import json
import math
from pathlib import Path
import subprocess

from column_session import columns
from epoch_ice import BIN, orbit
from zonal_ice import SHEET, absent


def replay(output):
    world = subprocess.check_output([BIN/'system', '704', '--with', 'places'], timeout=10)
    period, initial = orbit(world, 'p2')
    planet = next(row for row in map(json.loads, world.splitlines()) if row['id'] == 'p2')
    spin = math.tau / (3600 * planet['day']['value'])
    # Visit each step once, including dates before the initial epoch. Use
    # the same one-second crossing after 100 orbits as zonal_flight.py.
    year = [round(((i + .5)/24 - initial)*period) for i in range(24)]
    epochs = [0, *year, 2591868507, 2591868508, 0]
    site = 'site p2 column 80 0'
    commands = ['clock set 0', 'state p2.level-ice-latitude 80 degree',
                'state p2.level-ice-extinction 2 m2/kg', 'state p2.level-east-wind 25 m/s',
                site, 'state p2.level-ice-slip 0', site, 'state p2.level-ice-slip 0.5']
    for seconds in epochs:
        commands.extend([f'clock set {seconds}', site])
    commands.extend(['state p2.level-ice-slip 1', site,
                     'state p2.level-upper-east-wind 0 m/s', site, 'quit'])
    results = columns(704, commands)
    if output:
        output.write_text(json.dumps(results, allow_nan=False, indent=2) + '\n')
    for time, details in zip([0, 0, *epochs, 0, 0], results, strict=True):
        col = details['column']
        assert (col['system'], col['frame'], col['seconds']) == ('704', 'p2', time)
    plain, rigid, *samples, free, conflict = [r['column']['fields'][SHEET] for r in results]
    assert 'momentum' not in plain and 'upperDriftRadPerSec' not in plain
    assert rigid['momentum']['slip'] == 0 and rigid['upperDriftRadPerSec'] == plain['driftRadPerSec']
    assert 'modelled upper wind' in results[2]['text']
    absent(conflict, 'unsupported')
    assert 'level-ice-slip' in conflict['none'] and 'level-upper-east-wind' in conflict['none']

    start, *steps, before, after, back = samples
    assert start == back
    assert [s['band']['step'] for s in steps] == list(range(24))
    assert (before['band']['step'], after['band']['step']) == (9, 10)
    assert before['profile'] != after['profile'] and before['value'] != after['value']
    # Measure each half's midpoint from the reported profile at every
    # season. The pressure reference for the band is the bulk radius.
    radius = results[2]['column']['fields']['bodies.column-ice-supply']['referenceM']
    profiles = [s['profile'] for s in steps]
    centre = math.fsum(p['radiusRatio'] for p in profiles)*radius/24
    offset = math.fsum(p['thicknessRatio'] for p in profiles)*radius/96
    model = start['momentum']
    assert model['profiles'] == 24 and model['slip'] == .5
    assert math.isclose(model['lowerRadiusM'], centre-offset, abs_tol=1e-6, rel_tol=0)
    assert math.isclose(model['upperRadiusM'], centre+offset, abs_tol=1e-6, rel_tol=0)
    assert math.isclose(model['spinRadPerSec'], spin)
    lower = 25/radius
    torque_free = (model['spinRadPerSec']+lower)*((centre-offset)/(centre+offset))**2 - model['spinRadPerSec']
    assert free['momentum']['slip'] == 1 and math.isclose(free['upperDriftRadPerSec'], torque_free)
    upper = (lower + torque_free)/2
    assert torque_free < upper < lower
    for time, sample in zip(epochs, samples, strict=True):
        assert sample['momentum'] == model
        assert sample['rgbaSha256'] == plain['rgbaSha256']
        assert math.isclose(sample['driftRadPerSec'], lower)
        assert math.isclose(sample['upperDriftRadPerSec'], upper)
        assert math.isclose(sample['upperPhaseRad'], math.remainder(time*upper, math.tau), abs_tol=1e-9)
    delta = math.remainder(after['upperPhaseRad']-before['upperPhaseRad'], math.tau)
    assert math.isclose(delta, upper, abs_tol=1e-11)
    print(f'704/p2 at 80°N   24 seasonal profiles   upper advance in 1 s after 100 orbits {delta:.9g} rad')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='Write the terminal readings as JSON')
    replay(parser.parse_args().output)

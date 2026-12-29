"""Compare the terminal's ice trial with the generated orbit and primary sky."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess

from column_session import ROOT, columns
from seasonal_ice import KEY as ANNUAL, REFERENCE

BIN = Path(os.environ.get('SPLATIVERSE_PARTS', ROOT.parent)) / 'bodies/build/bin'
ICE = 'bodies.column-epoch-ice'


def orbit(world, body):
    """Recover the previous northern spring from the exported ellipse and pole."""
    planet = next(row for row in map(json.loads, world.splitlines()) if row['id'] == body)
    keys = ('eccentricity', 'period', 'place', 'axis', 'to-nearest', 'ahead')
    e, days, place, axis, near, ahead = (planet[k]['value'] for k in keys)

    def dot(a, b):
        return sum(x*y for x, y in zip(a, b, strict=True))

    def mean(f):
        eccentric = math.atan2(math.sqrt(1-e*e)*math.sin(f), e+math.cos(f))
        return eccentric - e*math.sin(eccentric)

    # The planet's radius vector is perpendicular to the pole at equinox.
    # Select the crossing where the direction back to the star turns north.
    spring = math.atan2(dot(axis, near), -dot(axis, ahead))
    now = math.atan2(dot(place, ahead), dot(place, near))
    return days*86400, ((mean(now) - mean(spring))/math.tau) % 1


def declination(world, body, seconds):
    sky = subprocess.check_output([BIN/'sample', body, '0', '0', '0', str(seconds), '0', 'star'],
                                  input=world, timeout=10)
    offset = json.loads(sky)['targets'][0]['bodies.offset']['value']
    return math.degrees(math.asin(offset[1]/math.hypot(*offset)))


def survey(seed, body, output):
    world = subprocess.check_output([BIN/'system', str(seed), '--with', 'places'], timeout=10)
    period, initial = orbit(world, body)
    spring = -initial*period
    lat, count, peak = REFERENCE[seed, body]
    # Sample every step away from its edges. The exported vectors have six
    # significant digits, so allow a few minutes on either side of spring.
    times = [round(spring + (i+.5)*period/24) for i in range(24)]
    probes = [(t, lat) for t in times]
    before, after = round(spring)-300, round(spring)+300
    probes += [(0, lat), (period, lat), (-period, lat), (before, lat), (after, lat)]
    if seed == 704:
        probes += [(times[i], -lat+5) for i in (5, 17)]
        probes.append((0, 0))
    probes.append(probes[0])
    commands = []
    for seconds, latitude in probes:
        commands.extend([f'clock set {seconds}', f'site {body} column {latitude} 0'])
    results = columns(seed, commands + ['quit'])
    rows, readings = [], {}
    assert results[0]['column'] == results[-1]['column']
    annual = results[0]['column']['fields'][ANNUAL]
    assert sum('iceKgM2' in r for r in annual['trials']) == count
    assert math.isclose(annual['value'], peak, rel_tol=1e-5)
    for (seconds, latitude), result in zip(probes, results, strict=True):
        col = result['column']
        assert (col['system'], col['frame'], col['seconds']) == (str(seed), body, seconds)
        assert col['direction'] == dict(latitudeDeg=latitude, longitudeDeg=0)
        fields = col['fields']
        if latitude == lat:
            assert fields[ANNUAL] == annual
        assert fields['bodies.column-ice-sheet']['value'] is None
        obs = fields[ICE]
        readings[seconds, latitude] = obs
        fraction = (initial + seconds/period) % 1
        step = math.floor(24*fraction)
        sky = declination(world, body, seconds)
        if seconds == before:
            assert step == 23 and sky < 0
        if seconds == after:
            assert step == 0 and sky > 0
        rows.append(dict(seconds=seconds, latitudeDeg=latitude, expectedStep=step,
                         expectedFraction=fraction, skyDeg=sky, observation=obs))
        assert obs['unit'] == 'kg/m2' and obs['uncertainty'] is None
        if obs['status'] != 'available':
            assert obs['status'] == 'unsupported' and obs['value'] is None, rows[-1]
            assert obs['none'].startswith(f'Step {step+1}/24'), rows[-1]
            assert obs['none'] in result['text']
            assert 'step' not in obs and 'waterKgM2' not in obs
            continue
        assert f'Epoch ice · model step {step+1}/24' in result['text']
        assert obs['step'] == step and 0 <= obs['yearFraction'] < 1, rows[-1]
        assert math.isclose(obs['yearSeconds'], period)
        assert abs(obs['yearFraction'] - fraction) < 2e-6, rows[-1]
        assert abs(obs['solarDeclinationDeg'] - sky) < 1e-7, rows[-1]
        assert obs['latitudeDeg'] == math.copysign(lat, latitude)
        assert obs['resolutionM'] == annual['resolutionM'] > 0
        assert obs['pressurePa'] == annual['pressurePa'] > 0 and 50 <= obs['startK'] <= 273.16
        assert 0 <= obs['value'] <= obs['waterKgM2']
    year = [readings[t, lat] for t in times]
    valid = [obs for obs in year if obs['status'] == 'available']
    assert len({obs['value'] for obs in valid}) > 1
    if seed == 704:
        assert len(valid) == 24
        # On an eccentric orbit, solving with the observed spring changes
        # the temperatures compared with indexing the annual trial alone.
        assert any(abs(a['startK'] - b['startK']) > .01 for a, b in zip(year, annual['trials'], strict=True))
        assert readings[period, lat]['value'] == readings[0, lat]['value'] == readings[-period, lat]['value']
        south = [readings[times[i], -lat+5] for i in (5, 17)]
        assert year[5]['startK'] > year[17]['startK']
        assert south[0]['startK'] < south[1]['startK']
        assert '1%' in readings[0, 0]['none']
    else:
        assert [obs['step'] for obs in valid] == [1, 2, 12, 13, 14, 15]
    if output:
        (output/f'{seed}-{body}.json').write_text(json.dumps(rows, allow_nan=False, indent=2))
    print(f'{seed}/{body} at {lat}°   {len(valid)}/24 supported   {len(rows)} clock checks')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    folder = parser.parse_args().output
    if folder:
        folder.mkdir()
    for case in ((704, 'p2'), (276, 'p1')):
        survey(*case, folder)

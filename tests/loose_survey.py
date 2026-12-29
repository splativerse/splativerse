"""Inspect a declared loose layer across a coast and on a dry ice moon."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile

from catchments import ROOT

FIELDS = ('loose-depth', 'loose-friction', 'loose-resistance', 'slope-excess', 'loose-active')
UNITS = ('m', '1', 'm/s2', 'm/s2', '1')
COAST = (5158, 'p3', 22.697889051517, -151.416038245810, 680, 32)
MOON = (1, 'p5.m1', 0, 0, 30000, 26582)


def inspect(world, commands, life, output, inventory=False):
    seed, body, lat, lon, disk, radius = world
    sequence = ['clock set 36000']
    for command in commands:
        # Station numbers count thousandths of a degree north of the disk centre.
        if isinstance(command, int):
            sequence.append(f'site {body} {lat+command*.001:.12f} {lon:.12f} within {radius} filter 2 landscape')
        elif command == 'report':
            sequence.append('tool site-report')
        else:
            sequence.append(f'state {body}.loose-{command}')
    sequence.append('quit')
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, SPLATIVERSE_SETTINGS=tmp, SPLATIVERSE_OUTPUT=tmp,
                   SPLATIVERSE_PLATES=tmp, PYTHONDONTWRITEBYTECODE='1', QT_QPA_PLATFORM='offscreen')
        args = [ROOT/'splat', str(seed), '--terminal', '--json', '--no-session', '--no-prefetch',
                '--socket', tmp+'/s']
        if life:
            args.extend(['--with', 'biosphere'])
        raw = subprocess.check_output(args, cwd=ROOT, env=env, input='\n'.join(sequence)+'\n',
                                      text=True, timeout=150)
        done = [e['entry'] for e in map(json.loads, raw.splitlines()) if e.get('entry', {}).get('done')]
        assert [e['command'] for e in done] == sequence
        rows = []
        for entry in done:
            if entry['command'] == 'tool site-report':
                report = entry['details']
                assert json.loads(Path(report['data']).read_text()) == site
                html = Path(report['reports'][0]).read_text()
                onset = 'yes' if rows[-1]['fields']['loose-active']['value'] else 'no'
                for text in ('Declared slope experiment', f'Survey disk · {2*disk:.5g} m across',
                             f'Terrain footprint · {2*radius:.5g} m across', f'Potential mobility {onset}'):
                    assert text in html, text
                if inventory:
                    for label in ('Declared material · one trial pass', 'Mass per slope area 300 kg/m²',
                                  'Bulk density 1200 kg/m³', 'Cohesion 12 Pa'):
                        assert label in html
                if output:
                    (output/'site.html').write_text(html)
                    (output/'site.json').write_text(json.dumps(site, indent=2))
            elif entry['command'].startswith('site '):
                site = entry['details']['site']
                sample = site['sample']
                assert site['system'] == str(seed) and site['body'] == body and sample['seconds'] == 36000
                assert ('biosphere' in site.get('systemParts', [])) == life
                assert sample['radius'] == radius and sample['resolutionM'] == 2
                target = sample['targets'][0]
                # Verify disk distance independently along this meridian.
                anchor = sample['anchor']
                spacing = target['bodies.landscape-spacing']
                if 'grid' not in spacing:
                    raise RuntimeError(f"Missing terrain grid. Check Ray's wind_fetch probe. {spacing}")
                grid = spacing['grid']
                north = grid['referenceRadiusM'] * math.radians(anchor['latitudeDeg'] - lat)
                assert math.isclose(anchor['longitudeDeg'], lon, abs_tol=1.e-10)
                fields = {k: target['bodies.'+k] for k in FIELDS}
                for i, (key, fact) in enumerate(fields.items()):
                    assert fact['unit'] == UNITS[i]
                    if fact['status'] == 'available':
                        assert fact['resolutionM'] == 2*(disk if i < 3 else radius), (key, fact)
                        if i < 3:
                            survey = fact['survey']
                            assert (survey['latitudeDeg'], survey['longitudeDeg'], survey['radiusM']) == (lat, lon, disk)
                            assert math.isclose(survey['distanceM'], abs(north), abs_tol=1.e-7)
                            assert abs(north) + radius <= disk
                    else:
                        assert fact['value'] is None and fact['none']
                if inventory:
                    for k, unit in (('mass-area','kg/m2'), ('bulk-density','kg/m3'), ('cohesion','Pa')):
                        fact = target['bodies.loose-'+k]
                        if fact['status'] == 'available':
                            assert fact['unit'] == unit and fact['resolutionM'] == 2*disk
                            assert math.isclose(fact['survey']['distanceM'], abs(north), abs_tol=1.e-7)
                        fields['loose-'+k] = fact
                rows.append(dict(seed=seed, body=body, northM=north, radiusM=radius, diskRadiusM=disk,
                                 **anchor, seaLevelM=grid['seaLevelM'], fields=fields,
                                 **{k: target['bodies.'+k]['value'] for k in
                                    ('site-elevation', 'site-grade', 'interface-phase', 'interface-material',
                                     'slope-downhill', 'slope-normal', 'regolith-depth')}))
    return rows


def disk_at(world):
    _, _, lat, lon, disk, _ = world
    return [f'latitude {lat} degree', f'longitude {lon} degree', f'radius {disk} m']


def check(row, depth, friction, resistance):
    facts = row['fields']
    excess = max(0., row['slope-downhill'] - friction * row['slope-normal'] - resistance)
    for key, value in zip(FIELDS, (depth, friction, resistance, excess, int(depth > 0 and excess > 0)), strict=True):
        assert facts[key]['status'] == 'available' and math.isclose(facts[key]['value'], value, abs_tol=1e-12), facts
    return facts['loose-active']['value']


def absent(row, status, keys=FIELDS):
    assert all(row['fields'][k]['status'] == status for k in keys), row


def run(output):
    material = [*disk_at(COAST), 'depth 0.25 m', 'friction 0.04', 'resistance 0.04 m/s2']
    coast = inspect(COAST, [*material, *range(-5, 1), 'report', *range(1, 8)], True, output)
    wet, *dry, partial, outside = coast
    assert wet['interface-phase'] == 'liquid'
    absent(wet, 'inapplicable')
    assert partial['northM'] < partial['diskRadiusM'] < partial['northM'] + partial['radiusM']
    assert outside['northM'] - outside['radiusM'] > outside['diskRadiusM']
    for r in (partial, outside):
        absent(r, 'unsupported')
    active = [check(r, .25, .04, .04) for r in dry]
    assert set(active) == {0, 1}
    print('5158/p3', sum(active), 'of', len(active), 'solid sites potentially mobile under the same inputs')

    baseline, zero, missing, same, thick, high, depleted = controls = inspect(COAST, [
        0, *disk_at(COAST), 'depth 0 m', 0, 'depth 0.25 m', 'friction 0.04', 0, 'resistance 0.04 m/s2', 0,
        'depth 4 m', 0, 'friction 0.18', 0, 'friction 0.04', 'depth 0 m', 0], False, output)
    absent(baseline, 'unknown')
    absent(zero, 'unknown', FIELDS[1:4])
    assert zero['fields']['loose-active']['value'] == 0
    absent(missing, 'unknown', FIELDS[2:])
    assert same == coast[5]  # Same declared site after edits and with Life omitted.
    assert check(thick, 4, .04, .04) == 1 and check(high, 4, .18, .04) == 0
    assert check(depleted, 0, .04, .04) == 0 and depleted['fields']['slope-excess']['value'] > 0
    for key in ('site-elevation', 'site-grade', 'regolith-depth'):
        assert all(r[key] == baseline[key] for r in controls)

    ice, resisted = moon = inspect(MOON, [*disk_at(MOON), 'depth 0.25 m', 'friction 0',
                                         'resistance 0 m/s2', 0, 'resistance 0.04 m/s2', 0], False, output)
    assert ice['interface-material'] == 'ice' and ice['regolith-depth'] is None
    assert check(ice, .25, 0, 0) == 1 and check(resisted, .25, 0, .04) == 0
    print('1/p5.m1', 'zero and positive resistance give different outcomes on ice')
    if output:
        for name, rows in [('coast', coast), ('controls', controls), ('moon', moon)]:
            (output/f'{name}.jsonl').write_text(''.join(json.dumps(r, allow_nan=False)+'\n' for r in rows))


def inventory_at(world):
    return [*disk_at(world), 'mass-area 300 kg/m2', 'bulk-density 1200 kg/m3',
            'friction 0.04', 'cohesion 12 Pa']


def crossings(output):
    # The original overlapping 64 m charts. Keep Life off while comparing
    # transfers. A shifted survey has its own closed outer boundary.
    for name, lat, lon in [('west', 2.158599853516, -135.000287987272),
                           ('east', 2.158024287579, -134.999712012947)]:
        world = (5158, 'p3', lat, lon, 1200, 960)
        destination = output/name if output else None
        if destination:
            destination.mkdir()
        row, = inspect(world, [*inventory_at(world), 0, 'report'], False, destination, inventory=True)
        check(row, .25, .04, .04)
    print('Surveyed both sides of 135° W with Life omitted')


def inventory_check(output):
    controls = inventory_at(COAST)
    coast, packed, oblique, exhausted, outside = inspect(COAST, [
        *controls, 0, 'report', 'bulk-density 1500 kg/m3', 0,
        'friction 0.05', 0, 'mass-area 0 kg/m2', 0, 6],
        True, output, inventory=True)
    assert check(coast, .25, .04, .04) == check(packed, .20, .04, .04) == 1
    assert check(oblique, .20, .05, .04) == 1
    assert exhausted['fields']['loose-depth']['value'] == 0
    assert exhausted['fields']['loose-active']['value'] == 0
    absent(exhausted, 'inapplicable', ['loose-resistance'])
    absent(outside, 'unsupported', outside['fields'])
    moon = inspect(MOON, [*disk_at(MOON), 'friction 0', 'mass-area 120 kg/m2', 0,
                         'bulk-density 600 kg/m3', 'cohesion 1 Pa', 0, 'cohesion 0 Pa', 0],
                   False, None, inventory=True)
    partial, held, free = moon
    absent(partial, 'unknown', ('loose-depth', 'loose-resistance', 'loose-active'))
    assert check(held, .2, 0, 1/120) == 0 and check(free, .2, 0, 0) == 1
    if output:
        (output/'inventory.json').write_text(json.dumps(
            dict(coast=[coast, packed, exhausted, outside, oblique], moon=moon), indent=2, allow_nan=False)+'\n')
    print('Coast and ice observations distinguish mass, packing and cohesion')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='Create a new directory for site reports and transect data')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--crossings', action='store_true', help='Check the two overlapping coastal charts')
    mode.add_argument('--inventory', action='store_true', help='Supply mass, bulk density and cohesion')
    args = parser.parse_args()
    folder = args.output
    if folder:
        folder.mkdir(parents=True)
    (crossings if args.crossings else inventory_check if args.inventory else run)(folder)

"""Compare physical observations across independent Life and regional ice selections."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess

SITES = ((10, 'p9'), (1, 'p5.m1'), (10, 'p13'), (10, 'p3'), (5158, 'p6'),
         (685713, 'p2'), (278, 'p7'), (5158, 'p3'), (17305, 'p2'), (9354, 'p6'))
WET = 'ray.terrain.wet-share'
POINT = 'ray.terrain.sea-covered'
AREA = 'bodies.shore-fragment-area'
COVER = 'life.cover'
REGIONAL = 'bodies.column-regional-ice'
EPOCH = 'bodies.column-epoch-ice'
BANK = {'elevation': -1, 'grade-east': .125, 'grade-north': 0, 'grade': .125,
        'aspect': 270, 'curvature': .03125, 'relief': 2}


def regional_ice(sample, selected):
    """Adding regional estimates must preserve the entire ordinary south-pole query."""
    results = {}
    env = dict(os.environ, SPLATIVERSE_TERRAIN_PROBE='')
    profile = ['--with=biosphere'] if selected else []
    for seed, body in SITES:
        host = seed, body
        world = json.dumps(dict(id='star', seed=seed)) + '\n'
        args = [body, '0', '-1', '0', '36000', '0', f'--reality=generated-{seed}', '--revision=1', body]

        def run(*options):
            return json.loads(subprocess.check_output([sample, *profile, *options, *args],
                                                      input=world, text=True, env=env, timeout=15))

        plain = run()
        expanded = run('--with=regional-ice')
        target, = expanded['targets']
        field = target.pop(REGIONAL)
        assert plain == expanded, host
        assert plain['reality'] == f'generated-{seed}' and plain['revision'] == '1', host
        assert plain['frame'] == target['id'] == body and plain['metres'] == [0, -1, 0], host
        assert plain['seconds'] == 36000 and plain['radius'] == 0 and (COVER in target) == selected, host
        point = target[EPOCH]
        results[host] = {REGIONAL: field, EPOCH: point}
        for name, unit in ((REGIONAL, ''), (EPOCH, 'kg/m2')):
            fact = results[host][name]
            assert fact['provider'] == name and fact['revision'] and fact['unit'] == unit, (host, fact)
            if fact['status'] == 'available':
                assert fact['validity'] and fact['resolutionM'] > 0, (host, fact)
            else:
                assert fact['value'] is None and fact['none'], (host, fact)

        # A supported count of zero still describes a surveyed field.
        if host in ((5158, 'p3'), (17305, 'p2'), (9354, 'p6')):
            assert field['status'] == 'available' and type(field['value']) is int, host
            zones = field['zones']
            assert [z['latitudeDeg'] for z in zones] == list(range(-90, 91, 10)), host
            assert field['value'] == sum(z['status'] == 'available' for z in zones), host
            pole = zones[0]
            assert pole['status'] == point['status'], host
            if host == (5158, 'p3'):
                assert field['value'] == 0 and point['status'] == 'unsupported', host
                assert pole['none'] == point['none'] and 'iceKgM2' not in pole, host
            else:
                assert point['status'] == 'available' and point['latitudeDeg'] == -90, host
                assert 0 < point['value'] == pole['iceKgM2'] <= pole['waterKgM2'], host
                assert field['resolutionM'] == point['resolutionM'], host
        else:
            expected = 'unknown' if host in ((10, 'p13'), (685713, 'p2')) else 'inapplicable'
            assert field['status'] == point['status'] == expected and 'zones' not in field, host
    return results


def survey(sample, selected, probe=None):
    results = {}
    profile = ['--with=biosphere'] if selected else []
    env = dict(os.environ, SPLATIVERSE_TERRAIN_PROBE=str(probe) if probe else '')
    for seed, body in SITES:
        world = json.dumps(dict(id='star', seed=seed)) + '\n'
        if probe:
            # Use the established 5158 landing to exercise all three axes.
            lat, lon = (22.7011208, -151.4149915) if (seed, body) == (5158, 'p3') else (0, 0)
            world += json.dumps(dict(id='field', kind='scene', parent=body, asset='showcase/basic',
                                     latitude=lat, longitude=lon, height=0)) + '\n'

        def observe(frame, position, seconds, radius):
            args = [sample, *profile, frame, *map(str, position), str(seconds), str(radius)]
            if radius:
                args.append('--resolution=1')
            args += [f'--reality=generated-{seed}', '--revision=1', body]
            result = json.loads(subprocess.check_output(args, input=world, text=True, env=env, timeout=15))
            assert result['frame'] == frame and result['seconds'] == seconds and result['radius'] == radius
            assert result['reality'] == f'generated-{seed}' and result['revision'] == '1'
            assert result['metres'] == list(position) and result['resolutionM'] == (1 if radius else None)
            if frame == 'field':
                assert result['parent'] == body and result['anchor'] == dict(latitudeDeg=lat, longitudeDeg=lon, heightM=0)
            target, = result['targets']
            assert target['id'] == body
            assert ('life.cover' in target) == selected
            facts = {name: fact for name, fact in target.items()
                     if name.startswith(('bodies.site-', 'bodies.envelope-', 'bodies.substrate-'))}
            assert 'bodies.substrate-material' in facts
            if probe:
                facts.update({k: target[k] for k in (WET, POINT, AREA, 'bodies.sea-index',
                                                      'bodies.column-pressure', 'bodies.column-ice-optics')})
                if selected:
                    facts[COVER] = target[COVER]
            return facts, target['bodies.offset']['value']

        for seconds in ((0, 36000) if probe else (0,)):
            position = (0, 0, 1)
            for radius in (0, 8):
                key = f'{seed}/{body}/{radius}'
                if probe:
                    key += f'/{seconds}'
                    local, offset = observe('field', (0, 0, 0), seconds, radius)
                    if not radius:
                        # Even an envelope has a reference radius. This does
                        # not imply a solid surface or a place to stand.
                        x, down, z = offset
                        assert down < 0 and math.hypot(x, z) < .01, (key, offset)
                        a, b = map(math.radians, (lat, lon))
                        position = (-down*math.cos(a)*math.sin(b), -down*math.sin(a),
                                    -down*math.cos(a)*math.cos(b))
                fixed, _ = observe(body, position, seconds, radius)
                if probe:
                    assert local == fixed, (key, [k for k in local.keys() | fixed.keys()
                                                  if local.get(k) != fixed.get(k)])
                results[key] = fixed
    if probe:
        # A missing probe would otherwise give matching refusals on both paths.
        for seconds in (0, 36000):
            land = results[f'5158/p3/8/{seconds}']['bodies.site-elevation']
            assert land['status'] == 'available' and math.isfinite(land['value']), land
            assert results[f'278/p7/8/{seconds}']['bodies.substrate-material']['status'] == 'inapplicable'
            ice = results[f'10/p13/0/{seconds}']['bodies.sea-index']
            assert ice['status'] == 'available' and ice['value'] == 1.309, ice
            methane = results[f'685713/p2/0/{seconds}']['bodies.sea-index']
            assert methane['status'] == 'unknown' and methane['value'] is None and methane['none']
            giant = results[f'278/p7/0/{seconds}']
            assert giant['bodies.envelope-level']['value'] == 'visible-proxy'
            assert giant['bodies.column-pressure']['status'] == 'unknown'
    return results


def check_bank(original, replacement, selected):
    for key, before in original.items():
        after = replacement[key]
        seed, body, radius, _ = key.split('/')
        host = (int(seed), body)
        if host not in ((5158, 'p3'), (17305, 'p2'), (9354, 'p6')):
            assert before == after, key
            continue
        changed = {POINT} if radius == '0' else {WET, AREA, *('bodies.site-'+k for k in BANK)}
        if selected and radius != '0':
            changed.add(COVER)
        for name in before.keys() - changed:
            assert before[name] == after[name], (key, name)
        if radius == '0':
            assert after[POINT]['value'] == 1, (key, after[POINT])
            continue
        assert before[WET]['value'] == (1 if host == (17305, 'p2') else 0)
        assert after[WET]['value'] == .8 and after[WET]['resolutionM'] == 1, key
        for name, value in BANK.items():
            fact = after['bodies.site-'+name]
            assert fact['status'] == 'available' and fact['value'] == value, (key, fact)
            assert fact['resolutionM'] == (1 if name == 'elevation' else 16), (key, fact)
        for name in ((AREA, COVER) if selected else (AREA,)):
            fact = after[name]
            assert fact['status'] == 'inapplicable' and fact['value'] is None, (key, fact)
            assert fact['none'] == 'Centre below the shoreline', (key, fact)
            if host != (17305, 'p2'):
                assert before[name]['status'] == 'available'
                if name == COVER:
                    assert (before[name]['value'] == [0, 0]) == (host == (9354, 'p6'))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O so the survey checks are enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('without', type=Path, help='Bodies build directory configured with -DLIFE=')
    parser.add_argument('enabled', type=Path, help='Separate Bodies build configured with Life')
    parser.add_argument('--probe', type=Path, help='Use wind_fetch and compare anchored and body frames at two epochs')
    args = parser.parse_args()
    probe = args.probe.resolve(strict=True) if args.probe else None
    baselines = {}
    for build, selected in ((args.without, False), (args.enabled, False), (args.enabled, True)):
        cache = (build / 'CMakeCache.txt').read_text().splitlines()
        life, = (line.split('=', 1)[1] for line in cache if line.startswith('LIFE:PATH='))
        assert bool(life) == (build == args.enabled), f'Unexpected Life setting in {build}'
        sample = build.resolve() / 'bin/sample'
        runs = {'regional-ice': regional_ice(sample, selected), 'native': survey(sample, selected, probe)}
        if probe:
            runs['bank'] = survey(sample, selected, Path(__file__).resolve().with_name('survey_bank.py'))
            check_bank(runs['native'], runs['bank'], selected)
        for label, current in runs.items():
            shared = {k: {n: v for n, v in row.items() if n != COVER} for k, row in current.items()}
            baseline = baselines.setdefault(label, shared)
            assert baseline == shared, [k for k in baseline if baseline[k] != shared[k]]
            print(build, 'selected' if selected else 'unselected', label, len(shared), 'samples,',
                  sum(map(len, shared.values())), 'shared observations')

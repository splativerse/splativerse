"""Compare the physical survey with Life omitted, available and selected."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess

SITES = ((10, 'p9'), (1, 'p5.m1'), (10, 'p13'), (10, 'p3'), (5158, 'p6'),
         (685713, 'p2'), (278, 'p7'), (5158, 'p3'), (17305, 'p2'), (9354, 'p6'))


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
            target, = result['targets']
            assert ('life.cover' in target) == selected
            facts = {name: fact for name, fact in target.items()
                     if name.startswith(('bodies.site-', 'bodies.envelope-', 'bodies.substrate-'))}
            assert 'bodies.substrate-material' in facts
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
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('without', type=Path, help='Bodies build directory configured with -DLIFE=')
    parser.add_argument('enabled', type=Path, help='Separate Bodies build configured with Life')
    parser.add_argument('--probe', type=Path, help='Use wind_fetch and compare anchored and body frames at two epochs')
    args = parser.parse_args()
    probe = args.probe.resolve(strict=True) if args.probe else None
    baseline = None
    for build, selected in ((args.without, False), (args.enabled, False), (args.enabled, True)):
        cache = (build / 'CMakeCache.txt').read_text().splitlines()
        life, = (line.split('=', 1)[1] for line in cache if line.startswith('LIFE:PATH='))
        assert bool(life) == (build == args.enabled), f'Unexpected Life setting in {build}'
        current = survey(build.resolve() / 'bin/sample', selected, probe)
        if baseline is None:
            baseline = current
        else:
            assert baseline == current, [k for k in baseline if baseline[k] != current[k]]
        print(build, 'selected' if selected else 'unselected', len(current), 'samples,',
              sum(map(len, current.values())), 'observations')

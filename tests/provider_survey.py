"""Compare the physical survey with Life omitted, available and selected."""
import argparse
import json
import os
from pathlib import Path
import subprocess

SITES = ((10, 'p9'), (1, 'p5.m1'), (10, 'p13'), (10, 'p3'), (5158, 'p6'),
         (685713, 'p2'), (278, 'p7'), (5158, 'p3'), (17305, 'p2'), (9354, 'p6'))


def survey(sample, selected):
    results = {}
    profile = ['--with=biosphere'] if selected else []
    env = dict(os.environ, SPLATIVERSE_TERRAIN_PROBE='')
    for seed, body in SITES:
        row = json.dumps(dict(id='star', seed=seed)) + '\n'
        for radius in (0, 8):
            args = [sample, *profile, body, '0', '0', '1', '0', str(radius)]
            if radius:
                args.append('--resolution=1')
            args += [f'--reality=generated-{seed}', '--revision=1', body]
            result = json.loads(subprocess.check_output(args, input=row, text=True, env=env, timeout=10))
            assert result['seconds'] == 0 and result['radius'] == radius
            target, = result['targets']
            assert ('life.cover' in target) == selected
            key = f'{seed}/{body}/{radius}'
            results[key] = {name: fact for name, fact in target.items()
                            if name.startswith(('bodies.site-', 'bodies.envelope-', 'bodies.substrate-'))}
            assert 'bodies.substrate-material' in results[key], key
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('without', type=Path, help='Bodies build directory configured with -DLIFE=')
    parser.add_argument('enabled', type=Path, help='Separate Bodies build configured with Life')
    args = parser.parse_args()
    baseline = None
    for build, selected in ((args.without, False), (args.enabled, False), (args.enabled, True)):
        cache = (build / 'CMakeCache.txt').read_text().splitlines()
        life, = (line.split('=', 1)[1] for line in cache if line.startswith('LIFE:PATH='))
        assert bool(life) == (build == args.enabled), f'Unexpected Life setting in {build}'
        current = survey(build.resolve() / 'bin/sample', selected)
        if baseline is None:
            baseline = current
        else:
            assert baseline == current, [k for k in baseline if baseline[k] != current[k]]
        print(build, 'selected' if selected else 'unselected', len(current), 'samples,',
              sum(map(len, current.values())), 'observations')

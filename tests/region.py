"""Sparse region integration check. Requires Bodies with Life and the CPU terrain probe."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


APP = Path(__file__).resolve().parents[1]
PARTS = Path(os.environ.get('SPLATIVERSE_PARTS', APP.parent)).resolve()
SITE = dict(id='spot', kind='scene', parent='p3', asset='survey/reference',
            latitude=22.7011208, longitude=-151.4149915, height=0)


def check(folder):
    ray = Path(os.environ.get('RAY', PARTS / 'ray/build/ray'))
    probe = Path(os.environ.get('SPLATIVERSE_TERRAIN_PROBE', ray.with_name('wind_fetch'))).resolve()
    if not os.access(probe, os.X_OK):
        raise SystemExit('Set SPLATIVERSE_TERRAIN_PROBE to the executable wind_fetch')
    env = dict(os.environ, DISPLAY='', WAYLAND_DISPLAY='', RAY='/missing-ray')
    env.pop('SPLATIVERSE_TERRAIN_PROBE', None)

    def graph(*args, profile='region', terrain=True):
        settings = dict(env, SPLATIVERSE_TERRAIN_PROBE=str(probe)) if terrain else env
        return json.loads(subprocess.check_output([APP / 'splat', 'graph', '--profile', profile, *args],
                                                  env=settings, stdin=subprocess.DEVNULL, timeout=30))

    schema = graph('--schema')
    names = {p['name'] for p in schema['providers']}
    assert {'bodies.column-pressure', 'bodies.column-regional-ice', 'bodies.slope-incidence',
            'bodies.regolith-depth', 'life.cover', 'life.growth'} <= names
    reverse = json.loads((APP / 'profiles/region.json').read_text())
    reverse['modules'].reverse()
    other = folder / 'reversed.json'
    other.write_text(json.dumps(reverse))
    assert graph('--schema', profile=other) == schema

    catalogue = subprocess.check_output([PARTS / 'bodies/build/bin/system', '5158',
                                         '--with', 'climate', '--with', 'biosphere'], env=env, timeout=30)
    world = folder / 'region.jsonl'
    world.write_bytes(catalogue.rstrip() + b'\n' + json.dumps(SITE).encode() + b'\n')
    revision = hashlib.sha256(world.read_bytes()).hexdigest()

    def sample(radius, epoch=0, **kwargs):
        spacing = ['--resolution', '2'] if radius else []
        result = graph('--world', world, '--sample', 'spot', '0', '0', '0', str(epoch), str(radius), 'p3',
                       *spacing, '--reality', '5158', '--revision', revision, **kwargs)
        assert result['revision'] == revision and result['reality'] == '5158'
        assert result['radius'] == radius and result['seconds'] == epoch
        target, = result['targets']
        assert target['id'] == 'p3'
        return target

    point = sample(0)
    assert set(point) == names | {'id'}
    assert point['bodies.column-pressure']['status'] == 'available'
    pair = graph('--world', world, '--sample', 'spot', '0', '0', '0', '0', '960', 'p3',
                 '--resolution', '2', '--include-point', '--reality', '5158')
    assert pair['point']['targets'] == [point]
    assert pair['point']['revision'] == pair['region']['revision'] == revision
    assert pair['point']['resolutionM'] is None and pair['region']['resolutionM'] == 2
    anonymous = graph('--world', world, '--sample', 'spot', '0', '0', '0', '0', '8', 'p3',
                      '--include-point', terrain=False)
    assert all(row['reality'] is None and row['revision'] is None for row in anonymous.values())
    assert anonymous['region']['targets'][0]['life.cover']['status'] == 'missing'
    patch = sample(8)
    assert patch['bodies.column-pressure']['status'] == 'unsupported'
    assert patch['life.cover']['status'] == 'available'
    assert patch['life.growth']['value'] > 0
    region = sample(960)
    assert pair['region']['targets'] == [region]
    later = sample(960, 43200)
    for field in ('bodies.site-relief', 'bodies.catchment-area', 'bodies.regolith-depth', 'life.pool'):
        assert region[field]['status'] == 'available' and later[field] == region[field], field
    assert region['bodies.slope-incidence']['value'] == 0 < later['bodies.slope-incidence']['value']
    assert sample(960, profile=other) == region
    # Leave Life unselected, keeping the same world, terrain and epoch.
    reverse['modules'].remove('bodies.biosphere')
    other.write_text(json.dumps(reverse))
    land = sample(960, profile=other)
    assert 'life.cover' not in land
    for field in ('bodies.site-relief', 'bodies.catchment-area', 'bodies.regolith-depth'):
        assert land[field] == region[field], field
    missing = sample(8, terrain=False)
    assert missing['life.cover']['status'] == 'missing'
    assert sample(0, terrain=False)['bodies.column-pressure'] == point['bodies.column-pressure']
    print(json.dumps(dict(extensions=len(schema['extensions']), providers=len(names),
                          statuses=Counter(region[k]['status'] for k in names),
                          pressurePa=point['bodies.column-pressure']['value'],
                          patchCover=patch['life.cover']['value'], regionalCover=region['life.cover']['value'],
                          light=[r['bodies.slope-incidence']['primary']['visibility'] for r in (region, later)],
                          withoutTerrain=missing['life.cover']['status'], revision=revision), indent=2, sort_keys=True))


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp))

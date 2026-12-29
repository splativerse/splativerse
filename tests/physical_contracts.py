#!/usr/bin/env python3
"""CPU acceptance for graph placement and selected-site reports. No Ray installation required."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


APP = Path(__file__).resolve().parents[1]
PARTS = Path(os.environ.get('SPLATIVERSE_PARTS', APP.parent)).resolve()
COVERED, SHARE = 'ray.terrain.sea-covered', 'ray.terrain.wet-share'
FRAGMENTS = 'bodies.shore-fragment-area'


# An independent, fixed survey at the equator. The centre is dry and the
# east point is wet. One hundred metres spans this angle on the declared datum.
PROBE = '''#!/usr/bin/env python3
import json, os, sys
full = os.environ['TEST_SURVEY'] == 'full'
if sys.argv[1:] == ['--forms']:
    offers = {'point': ['1']}
    if full:
        offers['footprint'] = ['1']
    print(json.dumps({'ray.terrain': offers}))
    sys.exit()
_, action, terrain, lat, lon, *radius, cell = sys.argv
assert float(lat) == float(lon) == 0 and float(cell) == 2
base = dict(provider='ray.terrain', revision=1, terrain=terrain, cellM=2,
            referenceRadiusM=6371000, seaFraction=.11)
def point(name, north, east, wet=False):
    return dict(base, name=name, latitudeDeg=north, longitudeDeg=east, radiusM=0,
                groundM=-1 if wet else 1, seaLevelM=0, depthM=int(wet), seaCovered=wet)
centre = point('center', 0, 0)
if action == '--point':
    print(json.dumps(centre))
else:
    assert action == '--footprint' and full and float(radius[0]) == 100
    d = .0008993216059187306
    points = [centre, point('east', 0, d, True), point('west', 0, -d),
              point('north', d, 0), point('south', -d, 0)]
    print(json.dumps(dict(base, latitudeDeg=0, longitudeDeg=0, radiusM=100, points=points)))
'''


def invoke(env, *args, text='', rejection=None):
    result = subprocess.run(args, input=text, cwd=env['SPLATIVERSE_PARTS'], env=env,
                            text=True, capture_output=True, timeout=15)
    if rejection:
        assert result.returncode and rejection in result.stderr and not result.stdout, result
    elif result.returncode:
        raise AssertionError((args, result.stderr, result.stdout[-600:]))
    return result.stdout


def install(root, *paths):
    for name in paths:
        dest = root / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.symlink_to((PARTS / name).resolve(strict=True))


def placement(root, env):
    # Keep the scene and its local pose when changing its host frame.
    install(root, 'latentverse/build/scene')
    world = root / 'scene.jsonl'
    room = dict(id='room', kind='scene', asset='showcase/basic', x=1, y=2, z=3)
    world.write_text(json.dumps(room) + '\n')
    graph = [APP / 'splat', 'graph', '--world', world]
    local = json.loads(invoke(env, *graph, '--resolve', 'room'))
    assert local['source']['value'] == room['asset'] and local['capabilities'] == []

    install(root, 'bodies/build/bin/atlas')
    def anchor(**position):
        home = dict(id='home', kind='planet', **position)
        world.write_text(json.dumps(home) + '\n' + json.dumps(dict(room, parent='home')) + '\n')

    anchor()
    near = ['--near', 'planet', '0', '0', '0']
    invoke(env, *graph, '--profile', 'planet', *near, rejection='requires space')
    attached = json.loads(invoke(env, *graph, '--profile', 'planet', '--resolve', 'room'))
    assert attached['source']['value'] == local['source']['value'] and attached['source']['parent'] == 'home'
    profile = root / 'spatial.json'
    profile.write_text(json.dumps(dict(graph='bodies.atlas', modules=['bodies.planets', 'bodies.space'])))
    anchor(dx=2, dy=4, dz=0)
    found = json.loads(invoke(env, *graph, '--profile', profile, *near))
    assert found['focus']['id'] == 'home' and found['children'][0]['offset'] == [1, 2, 3]
    print('Passed local scene, missing spatial dependency and explicit placement')


def observe(root, env, mode):
    env = dict(env, TEST_SURVEY=mode)
    if mode != 'absent':
        env['SPLATIVERSE_TERRAIN_PROBE'] = str(root / 'test survey')
    sampler = root / 'bodies/build/bin/sample'
    schema = json.loads(invoke(env, sampler, '--schema'))
    names = {p['name'] for p in schema['providers']}
    assert (COVERED in names, SHARE in names) == (mode != 'absent', mode == 'full')
    assert (FRAGMENTS in names) == (mode == 'full')
    commands = ('clock set 43\nsite p12 0 0\ntool site-report\n'
                'site p12 0 0 within 100 filter 2\ntool site-report\n')
    output = invoke(env, APP / 'splat', '190', '--terminal', '--json', '--no-session',
                    '--socket', root / f'{mode}.socket', text=commands)
    entries = [json.loads(row).get('entry', {}).get('details', {}) for row in output.splitlines()]
    sites = [item['site'] for item in entries if 'site' in item]
    reports = [item for item in entries if 'data' in item]
    assert len(sites) == len(reports) == 2
    for site, report in zip(sites, reports):
        assert json.loads(Path(report['data']).read_text()) == site
        page = Path(report['reports'][0]).read_text()
        assert ('Projected terrain' in page) == ('shoreline' in site['sample'])
    point, area = [s['sample'] for s in sites]
    assert [s['id'] for s in sites[0]['sources']] == ['star'] and 'sources' not in sites[1]
    for report in (point, area):
        assert report['frame'] == 'site.point' and report['parent'] == 'p12'
        assert report['seconds'] == 43 and report['metres'] == [0, 0, 0]
        assert all(report[k] and report[k] == point[k] for k in ('reality', 'revision'))
    assert (point['radius'], point['resolutionM'], area['radius'], area['resolutionM']) == (0, None, 100, 2)
    if mode != 'absent':
        centre = point['targets'][0][COVERED]
        assert centre['status'] == 'available' and centre['value'] == 0 and centre['resolutionM'] == 2
        assert point['shoreline']['seaCovered'] is False
        assert area['targets'][0][COVERED]['status'] == 'unsupported'
    else:
        assert COVERED not in point['targets'][0] and 'shoreline' not in point
    if mode == 'full':
        assert point['targets'][0][SHARE]['status'] == 'inapplicable'
        wet = area['targets'][0][SHARE]
        assert wet['status'] == 'available' and wet['value'] == .2 and wet['validity']
        assert wet['uncertainty'] is None and wet['resolutionM'] == 2
        assert [p['name'] for p in area['shoreline']['points'] if p['seaCovered']] == ['east']
    else:
        assert SHARE not in area['targets'][0] and 'shoreline' not in area
    # The optional shore fragment estimate needs a dry footprint. The
    # point has no radius and this footprint includes a wet neighbour.
    for sample, status in ((point, 'inapplicable'), (area, 'unknown')):
        target = sample['targets'][0]
        if mode == 'full':
            fragments = target.pop(FRAGMENTS)
            assert fragments['status'] == status and fragments['value'] is None and fragments['none']
        else:
            assert FRAGMENTS not in target
    # The centre and three neighbours are at +1 m, the east sample at
    # -1 m. Only the elevation uses the 2 m filter as its support. The
    # derived quantities span the 200 m survey diameter.
    terrain = area['targets'][0]
    for suffix, value, unit in [('elevation', 1, 'm'), ('grade-east', -.01, '1'),
                                ('grade-north', 0, '1'), ('grade', .01, '1'),
                                ('aspect', 90, 'degree'), ('curvature', -.0002, '1/m'),
                                ('relief', 2, 'm')]:
        field = terrain.pop('bodies.site-' + suffix)
        assert field['unit'] == unit
        if mode == 'full':
            assert field['status'] == 'available' and field['value'] == value, field
            assert field['resolutionM'] == (2 if suffix == 'elevation' else 200), field
        else:
            assert field['status'] == 'missing' and field['value'] is None and SHARE in field['none'], field
    print(f'Passed {mode} terrain provider through site and site-report')
    return sites


def anchor_identity(root, env):
    # Replay a real answer from a second process. The frame ID, body, epoch,
    # local displacement and catalogue revision are identical at both sites.
    replay = root / 'cached sample'
    replay.write_text("""#!/usr/bin/env python3
from pathlib import Path
import subprocess, sys
root = Path(__file__).parent
cache = root / 'observation.json'
schema = sys.argv[1:] == ['--schema']
if not schema and cache.exists():
    sys.stdin.buffer.read()
    data = cache.read_bytes()
else:
    data = subprocess.check_output([root / 'bodies/build/bin/sample', *sys.argv[1:]])
    if not schema:
        cache.write_bytes(data)
sys.stdout.buffer.write(data)
""")
    replay.chmod(0o700)
    same = 'site p12 27.697865396337683 +180\n'
    result = subprocess.run([APP / 'splat', '190', '--terminal', '--json', '--no-session',
                             '--sampler', replay, '--socket', root / 'replay.socket'], env=env, cwd=root,
                            input='clock set 43\n' + same * 2 + 'site p12 0 0\ntool site-report\n',
                            text=True, capture_output=True, timeout=15)
    events = list(map(json.loads, result.stdout.splitlines()))
    assert result.returncode == 1 and any('geographic anchor' in e.get('refused', '') for e in events), result
    details = [e.get('entry', {}).get('details', {}) for e in events]
    first, hit = [d['site'] for d in details if 'site' in d]
    report, = [d for d in details if 'data' in d]
    assert first == hit == json.loads(Path(report['data']).read_text())
    assert hit['anchorStatus'] == 'confirmed' and 'shoreline' not in hit['sample']
    assert hit['sample']['anchor'] == dict(latitudeDeg=27.697865396337683, longitudeDeg=180, heightM=0)
    assert '<td>Geographic anchor</td><td>confirmed</td>' in Path(report['reports'][0]).read_text()
    print('Passed a same-site cache hit and rejected cross-site replay without a terrain probe')


def shoreline_identity(root, env):
    # Replace the sampler itself, downstream of the probe's validation.
    # It declares its own revision and varies one reading per epoch.
    substitute = root / 'replacement sampler'
    substitute.write_text("""#!/usr/bin/env python3
import json, subprocess, sys
from pathlib import Path
sampler = Path(__file__).parent / 'bodies/build/bin/sample'
out = json.loads(subprocess.check_output([sampler, *sys.argv[1:]]))
if 'providers' in out:
    for provider in out['providers']:
        if provider['name'].startswith('ray.terrain.'):
            provider['revision'] = 'trial'
else:
    target = out['targets'][0]
    point = target['ray.terrain.sea-covered']
    share = target['ray.terrain.wet-share']
    point['revision'] = share['revision'] = 'trial'
    epoch = out['seconds']
    if epoch == 1:
        share.update(status='unknown', value=None, none='No survey')
        del out['shoreline']
    if epoch == 2: point.update(status='unknown', none='No survey')
    if epoch == 3: point['provider'] = 'ray.terrain.wet-share'
    if epoch == 4: point['resolutionM'] = 16
    if epoch == 5: point['value'] = 1
    if epoch == 6: share['revision'] = '1'
    if epoch == 7: share['unit'] = 'm'
    if epoch == 8: share.update(status='unknown', value=None, none=' ')
    if epoch == 9: share.update(status='partial', value=None, none='No survey')
print(json.dumps(out))
""")
    substitute.chmod(0o700)
    env = dict(env, TEST_SURVEY='full', SPLATIVERSE_TERRAIN_PROBE=str(root / 'test survey'))
    commands = ''
    for epoch in range(10):
        area = ' within 100 filter 2' if epoch == 1 or epoch >= 6 else ''
        commands += f'clock set {epoch}\nsite p12 0 0{area}\n'
    result = subprocess.run([APP / 'splat', '190', '--terminal', '--json', '--no-session',
                             '--sampler', substitute, '--socket', root / 'shore.socket'],
                            cwd=root, env=env, input=commands + 'tool site-report\n',
                            text=True, capture_output=True, timeout=30)
    events = list(map(json.loads, result.stdout.splitlines()))
    refusals = [e['refused'] for e in events if 'refused' in e]
    assert result.returncode == 1 and len(refusals) == 8, (refusals, result.stderr)
    assert all('shoreline' in message for message in refusals), refusals
    details = [e.get('entry', {}).get('details', {}) for e in events]
    dry, unknown = [d['site'] for d in details if 'site' in d]
    assert dry['sample']['targets'][0][COVERED]['value'] == 0
    share = unknown['sample']['targets'][0][SHARE]
    assert share['revision'] == 'trial' and share['status'] == 'unknown' and share['value'] is None
    report, = [d for d in details if 'data' in d]
    assert json.loads(Path(report['data']).read_text()) == unknown
    assert 'Projected terrain' not in Path(report['reports'][0]).read_text()
    print('Passed replacement shoreline sampler and retained the last valid site after eight refusals')


def illumination(root, env):
    # Compare against independently requested stellar targets. The sampling
    # site is on the reference sphere, not at the body's centre.
    tools = root / 'bodies/build/bin'
    system = invoke(env, tools / 'system', '406', '--with', 'companions', '--with', 'climate', '--with', 'places')
    anchor = dict(id='site.point', kind='scene', asset='survey/reference',
                  parent='p1.m1', latitude=0, longitude=105, height=0)
    direct = json.loads(invoke(env, tools / 'sample', 'site.point', '0', '0', '0', '43', '0', 'star', 's1',
                               text=system + '\n' + json.dumps(anchor) + '\n'))
    assert 'sources' not in direct
    renderer = root / 'form-provider'
    renderer.write_text("""#!/usr/bin/env python3
import sys
if sys.argv[1:] != ["--forms"]:
    sys.exit(1)
print("planet ground bare ice air")
print("sun toward")
print("distant light focus track")
print("far-lights")
print("epoch")
""")
    renderer.chmod(0o700)
    rendered = dict(env, RAY=str(renderer), SCENES=str(PARTS / 'bodies/looks/scenes'))
    for mode, session in [('missing', env), ('preview', rendered)]:
        output = invoke(session, APP / 'splat', '406', '--with', 'companions', '--terminal', '--json',
                        '--no-session', '--socket', root / f'{mode}.socket',
                        text='clock set 43\nsite p1.m1 0 105\ntool site-report\n')
        entries = [json.loads(line).get('entry', {}).get('details', {}) for line in output.splitlines()]
        site, = [item['site'] for item in entries if 'site' in item]
        report, = [item for item in entries if 'data' in item]
        assert json.loads(Path(report['data']).read_text()) == site
        html = Path(report['reports'][0]).read_text()
        assert site['sample']['seconds'] == direct['seconds']
        for row, expected in zip(site['sources'], direct['targets'], strict=True):
            assert row['id'] == expected['id'] and f"<caption>{row['id']}</caption>" in html
            for key in ('bodies.offset', 'bodies.distance', 'bodies.irradiance'):
                assert row[key] == expected[key] and row[key]['status'] == 'available'
            flux = row['bodies.irradiance']
            assert flux['unit'] == 'W/m2' and flux['method'] in html and flux['uncertainty'] is None
            assert format(flux['value'], '.9g') in html
    print('Passed binary point illumination without a renderer or scenes and with a preview provider')


def acceptance(root):
    env = {k: v for k, v in os.environ.items() if not k.startswith('SPLATIVERSE_')}
    env.update(SPLATIVERSE_PARTS=str(root), SPLATIVERSE_SETTINGS=str(root / 'settings'),
               SPLATIVERSE_OUTPUT=str(root / 'output'), RAY=str(root / 'missing-ray'),
               SCENES=str(root / 'missing-scenes'), DISPLAY='', WAYLAND_DISPLAY='', QT_QPA_PLATFORM='offscreen')
    placement(root, env)
    install(root, 'bodies/system/kept-190.jsonl',
            *(f'bodies/build/bin/{tool}' for tool in ('system', 'sample', 'looks', 'regions', 'neighborhood')))
    kept = (root / 'bodies/system/kept-190.jsonl').read_text()
    scene = dict(id='site.point', kind='scene', asset='survey/reference', parent='p12', latitude=0, longitude=0, height=0)
    direct = json.loads(invoke(env, root / 'bodies/build/bin/sample', 'site.point', '0', '0', '0', '43', '0', 'p12',
                               text=kept + '\n' + json.dumps(scene) + '\n'))['targets'][0]
    gravity = direct['bodies.gravity']
    assert gravity['unit'] == 'm/s2' and gravity['value'][1] < 0 and gravity['method']
    assert direct['bodies.sea-covered']['status'] == 'unknown'
    assert direct['bodies.irradiance']['status'] == 'inapplicable'
    print('Passed direct graph sampling without Navigator or Ray')

    install(root, 'navigator/build/bin/ray_line')
    illumination(root, env)
    anchor_identity(root, env)
    probe = root / 'test survey'
    probe.write_text(PROBE)
    probe.chmod(0o700)
    shoreline_identity(root, env)
    baseline = observe(root, env, 'absent')
    assert baseline[0]['sample']['targets'] == [direct]
    assert baseline[1]['sample']['targets'][0]['bodies.gravity']['status'] == 'unsupported'
    for mode in ('point-only', 'full'):
        augmented = observe(root, env, mode)
        for site in augmented:
            sample = site['sample']
            sample.pop('shoreline', None)
            for field in (COVERED, SHARE):
                sample['targets'][0].pop(field, None)
        assert augmented == baseline, 'changing the terrain probe changed independent graph or map facts'


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O so the contract checks are enabled.')
    with TemporaryDirectory() as folder:
        acceptance(Path(folder))

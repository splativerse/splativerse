"""Compare generated worlds through the provider, Navigator, Ray and two restarts."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess as sp
import time

from .exploration import Trip, same_view
from .program_capture import recording_display
from .recovery import rendered


def contrast(catalogs):
    """Pair a missing pressure with a measured one, using only offered surfaces."""
    dry, air = {}, {}
    for seed, (rows, offers) in catalogs.items():
        for body in rows:
            name = body['id']
            if (body.get('ground', {}).get('value') != 'yes' or
                    body.get('sea', {}).get('value') != 0 or
                    'surface' not in offers.get(name, {}).get('places', [])):
                continue
            pressure = body.get('pressure', {})
            if pressure.get('unit') != 'bar':
                continue
            if pressure.get('none') and pressure.get('value') is None and (
                    body.get('air', {}).get('value') in ('lost', 'frozen')):
                dry.setdefault(name, seed)
            elif isinstance(pressure.get('value'), (float, int)) and pressure['value'] > 0:
                air.setdefault(name, seed)
    for name in sorted(dry.keys() & air.keys()):
        if dry[name] != air[name]:
            return name, dry[name], air[name]
    raise ValueError('No shared surface with absent and positive pressure in these systems. '
                     'Inspect the provider files and try other --seeds.')


def provider(parts, folder, seeds):
    tools = parts / 'bodies/build/bin'
    ray = os.environ.get('RAY', parts / 'ray/build/ray')
    scenes = os.environ.get('SCENES', parts / 'ray/scenes')
    forms = sp.check_output([ray, '--forms'], text=True, timeout=15)
    (folder / 'forms.txt').write_text(forms)
    catalogs = {}
    for seed in seeds:
        rows = sp.check_output([tools / 'system', str(seed), '--with', 'climate', '--with', 'places'],
                               timeout=30)
        (folder / f'{seed}-system.jsonl').write_bytes(rows)
        offered = sp.check_output([tools / 'looks', '--quick', '--scenes', scenes, '--ray-forms', forms],
                                  input=rows, timeout=30)
        (folder / f'{seed}-offers.jsonl').write_bytes(offered)
        catalogs[seed] = (list(map(json.loads, rows.splitlines())),
                          {r['id']: r for r in map(json.loads, offered.splitlines())})
    return catalogs


def reference_gravity(sampler, folder, seed, name, pose, seconds):
    # Query at the same angles and clock on the provider's reference sphere.
    # The renderer has its own radius and local surface detail.
    frame = dict(id='survey.point', kind='scene', parent=name, asset='survey/reference',
                 latitude=pose['latitudeDeg'], longitude=pose['longitudeDeg'], height=0)
    rows = (folder / f'{seed}-system.jsonl').read_bytes()
    world = rows.rstrip() + b'\n' + json.dumps(frame).encode() + b'\n'
    query = sp.check_output([sampler, frame['id'], '0', '0', '0', str(seconds), '0', name],
                            input=world, timeout=15)
    return dict(frame=frame, result=json.loads(query))


def compare_relief(trip, seed, name, regions, report):
    """Reconstruct the map sample independently from four provider queries."""
    source = (trip.folder / f'{seed}-system.jsonl').read_bytes()

    def query(*args):
        return json.loads(sp.check_output([regions, name, *args], input=source, timeout=20))

    view = query()
    mapped = report['terrain'].get('heightMap')
    if not mapped and 'terrain' not in view:
        return
    expected = view.get('terrain', {}).get('id')
    trip.check(f'Compare the Standpoint and rendered terrain identities in {seed}',
               bool(expected and mapped and expected == mapped['id']),
               provider=view.get('terrain'), rendered=mapped)
    step = view['stepDeg']
    camera = report['camera']
    x = (camera['longitudeDeg'] + 180) / step - .5
    y = (camera['latitudeDeg'] + 90) / step - .5
    grid = []
    height = 0.
    for j in (math.floor(y), math.floor(y) + 1):
        for i in (math.floor(x), math.floor(x) + 1):
            lat = min(90 - step/2, max(-90 + step/2, (j + .5)*step - 90))
            lon = ((i + .5)*step) % 360 - 180
            cell = query('--terrain-at', str(lat), str(lon))
            weight = (1 - abs(i - x)) * (1 - abs(j - y))
            height += weight * cell['heightM']
            grid.append(dict(lat=lat, lon=lon, heightM=cell['heightM'], weight=weight,
                             id=cell['terrain']['id']))
    trip.check(f'Compare provider elevation with Ray before scaling and local detail in {seed}',
               all(c['id'] == expected for c in grid) and 0 < mapped['renderScale'] <= 1
               and math.isclose(height, mapped['heightM'], abs_tol=.001),
               cells=grid, heightM=height, rendered=mapped, groundM=report['terrain']['center']['groundM'])


def restored_view(saved, rendered):
    """The physics walker can settle vertically when rebuilding its contacts."""
    if same_view(saved, rendered):
        return True
    if saved['navigation'] != 'walk' or rendered['navigation'] != 'walk' or saved['frame'] != 'world':
        return False
    delta = rendered['heightM'] - saved['heightM']
    if abs(delta) > .03:
        return False
    length = math.hypot(*saved['position'])
    vertical = [v * (1 + delta/length) for v in saved['position']]
    return same_view(dict(saved, position=vertical), rendered)


def inspect(trip, seed, name, catalog, sampler):
    rows, offers = catalog
    state = {}

    def snapshot(event):
        if event.get('changed') in ('seed', 'bodies', 'worlds', 'placeNotes'):
            state[event['changed']] = event['to']
        return event.get('changed') == 'startup' and event['to'] == {}

    trip.wait(snapshot, 45)
    body = next(b for b in rows if b['id'] == name)
    note = offers[name].get('placeNotes', {}).get('surface')
    trip.check(f'Identify {seed}/{name} in Navigator',
               state['seed'] == str(seed) and state['bodies'] == rows
               and 'surface' in state['worlds'][name]
               and state.get('placeNotes', {}).get(name, {}).get('surface') == note,
               pressure=body['pressure'], air=body['air'], terrainNote=note)
    # A denied surface is still a valid graph entity. Confirm that the UI
    # has no landing action for it before moving on to the chosen body.
    unavailable = {key: value['refused'] for key, value in offers.items() if value.get('refused')}
    if unavailable:
        trip.check(f'Keep unsupported surfaces out of travel choices in {seed}',
                   all('surface' not in state['worlds'].get(key, []) for key in unavailable),
                   unavailable=unavailable)
    trip.send(f'at {name}')
    trip.wait(lambda e: e.get('changed') == 'at' and e['to'] == name)
    time.sleep(.8)  # Let the recording show the Navigator selection before launch.
    trip.send(f'go {name} surface')
    trip.ready()
    time.sleep(.8)
    before = rendered(trip)
    trip.send('survey')
    report = trip.wait(lambda e: 'survey' in e)['survey']
    camera, terrain = report['camera'], report['terrain']
    properties = report['properties']
    trip.check(f'Check {seed}/{name} at the survey site',
               report['system'] == str(seed) and report['body'] == name and not report['host']
               and all(properties[k] == body[k] for k in ('pressure', 'air', 'gravity', 'water') if k in body)
               and body['gravity']['unit'] == 'm/s2'
               and math.isclose(terrain['gravityMps2'], body['gravity']['value'], rel_tol=1e-5)
               and Path(report['report']).is_file(), survey=report)
    trip.capture(f'{seed}-surface')
    sample = rendered(trip)
    reference = reference_gravity(sampler, trip.folder, seed, name, sample, report['clock']['seconds'])
    target, = reference['result']['targets']
    gravity = target['bodies.gravity']
    trip.check(f'Compare reference gravity at the observed coordinates in {seed}',
               before['paused'] and sample['paused'] and same_view(before, sample)
               and before['timeSeconds'] == sample['timeSeconds']
               and report['clock']['seconds'] == reference['result']['seconds']
               and target['id'] == name and gravity['unit'] == 'm/s2'
               and math.isclose(-gravity['value'][1], terrain['gravityMps2'], rel_tol=1e-5),
               reference=reference)
    compare_relief(trip, seed, name, sampler.with_name('regions'), report)
    scene = Path(sample['scene']).read_bytes()
    (trip.folder / f'{seed}-surface.scene').write_bytes(scene)
    trip.check(f'Confirm Ray rendered the surveyed site in {seed}',
               sample['sample'] == 'rendered' and sample['scene'] == camera['scene']
               and same_view(sample, camera) and camera['navigation'] == 'walk'
               and 1 < report['clearanceM'] < 3, camera=sample)
    return sample


def restore_event(event):
    if event.get('from') == 'session' and event.get('said'):
        raise ValueError(event['said'])
    if event.get('changed') != 'checkpoint':
        return False
    if event['to']['status'] == 'restore failed':
        raise ValueError('Ray could not restore the saved observer')
    return event['to']['status'] == 'restored'


def discover(app, folder, tmp, seeds):
    parts = Path(os.environ.get('SPLATIVERSE_PARTS', app.parent.parent))
    generator = parts / 'bodies/build/bin/system'
    revision = hashlib.sha256(generator.read_bytes()).hexdigest()
    catalogs = provider(parts, folder, seeds)
    name, first, second = contrast(catalogs)
    profile = folder / 'profile'
    with (recording_display(folder, tmp) as (env, log, recorder),
          (folder / 'checks.jsonl').open('x') as checks):
        env.update(SPLATIVERSE_SETTINGS=str(profile), QT_SCALE_FACTOR='1')
        env.pop('QT_SCREEN_SCALE_FACTORS', None)
        trip = Trip(app, folder, tmp, checks)
        trip.check(f'Discover {name} in systems {first} and {second}', first != second,
                   seeds=seeds, generatorSha256=revision)
        records = {}
        for seed in (first, second):
            prior = {p: p.read_bytes() for p in profile.glob('sessions/*/session.json')}
            with trip.session(env, log, f'visit-{seed}', gui=True, seed=seed):
                sample = inspect(trip, seed, name, catalogs[seed], generator.with_name('sample'))
            created = set(profile.glob('sessions/*/session.json')) - prior.keys()
            trip.check(f'Isolate the save for {seed}', len(created) == 1 and
                       all(p.read_bytes() == b for p, b in prior.items()))
            record = json.loads(created.pop().read_bytes())
            trip.check(f'Save the rendered observer in {seed}',
                       record['anchor']['body'] == name and same_view(record['camera'], sample)
                       and all(other['reality'] != record['reality'] for other in records.values()),
                       checkpoint=record)
            records[seed] = record
        for seed, record in records.items():
            with trip.session(env, log, f'return-{seed}', gui=True, seed=seed):
                bodies = trip.wait(lambda e: e.get('changed') == 'bodies', 45)['to']
                restored = trip.wait(restore_event, 240)['to']
                time.sleep(1)  # Record the refining terrain after the first restored frame.
                sample = rendered(trip)
                trip.check(f'Regenerate {seed} and restore its own observer',
                           bodies == catalogs[seed][0] and restored['camera'] == record['camera']
                           and restored_view(record['camera'], sample)
                           and sample['sample'] == 'rendered'
                           and sample['navigation'] == record['camera']['navigation']
                           and all(restored[k] == record[k] for k in ('anchor', 'reality', 'revision')),
                           camera=sample, reality=restored['reality'],
                           settlingM=sample['heightM'] - record['camera']['heightM'])
                trip.capture(f'{seed}-return')
        trip.check('Use one generator build throughout', hashlib.sha256(generator.read_bytes()).hexdigest() == revision)
        if recorder.poll() is not None:
            raise OSError('Display recording stopped early')

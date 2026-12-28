"""Compare a rotating observer with a world-fixed camera across two processes."""
import json
import math
import os
from pathlib import Path
import subprocess as sp
import time

from .discovery import provider, restore_event
from .envelope import candidate
from .exploration import Trip, same_view
from .program_capture import recording_display
from .recovery import rendered


def reference(parts, folder, seed, name, seconds):
    tools = parts / 'bodies/build/bin'
    maps = folder / 'maps'
    maps.mkdir(exist_ok=True)
    output = sp.check_output([
        tools / 'looks', '--scenes', os.environ.get('SCENES', parts / 'ray/scenes'),
        '--ray-forms', (folder / 'forms.txt').read_text(), '--maps', maps,
        '--plate', tools / 'plate', '--epoch', str(seconds), name],
        input=(folder / f'{seed}-system.jsonl').read_bytes(), timeout=35)
    return json.loads(output)['render'][name]['focusFrame']


def read_frame(trip, ref, label):
    def live(event):
        if event.get('changed') != 'session':
            return False
        pose = event['to'].get('pose', {})
        return (pose.get('sample') == 'live' and pose.get('sceneSerial', 0) > 0
                and pose.get('epochSeconds') == ref['epochSeconds'])

    trip.wait(live, 25)
    time.sleep(.4)
    camera = rendered(trip)
    scene = camera['distant']
    sphere, = [s for s in scene['spheres'] if s['id'] == ref['id']]
    trip.check('Check the applied reference frame at ' + label,
               camera['epochSeconds'] == ref['epochSeconds'] and scene['focusId'] == ref['id']
               and sphere['center'] == ref['center'] and sphere['radius'] == ref['radius']
               and math.dist(sphere['axis'], ref['axis']) < 1e-6
               and abs(math.remainder(sphere['turnDeg'] - ref['turnDeg'], 360)) < 1e-4
               and math.isclose(scene['metresPerUnit'], ref['metresPerUnit'], rel_tol=1e-7)
               and abs(camera['focalLengthMm'] - 24) < .001 and camera['focusDistance'] == 25,
               camera=camera, reference=ref)
    trip.capture(label)
    return camera


def relative(camera, ref):
    # Compare measurements in physical metres, including the camera target.
    pose = {}
    for field in ('position', 'target', 'forward', 'up'):
        vector = camera[field]
        if field in ('position', 'target'):
            vector = [(v - c)*ref['metresPerUnit'] for v, c in zip(vector, ref['center'])]
        pose[field] = [sum(v * a for v, a in zip(vector, axis)) for axis in ref['axes']]
    return pose


def frame_mode(trip, name, mode):
    trip.send('clock frame ' + mode)
    event = trip.wait(lambda e: e.get('changed') == 'session'
                      and e['to'].get('clock', {}).get('frame', 'world') == mode)
    clock = event['to']['clock']
    if mode == "focus":
        trip.ready()
    trip.check('Select the ' + mode + ' frame', clock['paused'] and clock['explicit']
               and clock.get('focusId') == (name if mode == 'focus' else None), clock=clock)


def attachment(app, folder, tmp, seeds):
    parts = Path(os.environ.get('SPLATIVERSE_PARTS', app.parent.parent))
    seed, body = candidate(provider(parts, folder, seeds))
    name = body['id']
    rate = body['envelope-rotation']
    if rate.get('unit') != 'rad/s' or not rate.get('value'):
        raise ValueError('A measured rotation is required for the moving frame control')
    later = round(math.pi / (2 * abs(rate['value'])), 3)
    start, turn = [reference(parts, folder, seed, name, t) for t in (0, later)]
    profile = folder / 'profile'
    with recording_display(folder, tmp) as (env, log, recorder), (folder / 'checks.jsonl').open('x') as checks:
        env.update(SPLATIVERSE_SETTINGS=str(profile))
        trip = Trip(app, folder, tmp, checks)
        with trip.session(env, log, 'bind', '--browse', gui=True, seed=seed):
            trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
            trip.send(f'clock set 0\nat {name}\ngo {name} orbit')
            trip.ready()
            trip.send('ray lens 24 25 0')
            first = read_frame(trip, start, 'initial')
            frame_mode(trip, name, 'focus')
            trip.send(f'clock set {later}')
            trip.ready()
            moved = read_frame(trip, turn, 'attached')
            a, b = relative(first, start), relative(moved, turn)
            trip.check('Stay at the same location and orientation in the rotating frame',
                       math.dist(first['position'], moved['position']) > .1*turn['radius']
                       and all(math.dist(a[k], b[k]) < .1 for k in ('position', 'target'))
                       and all(math.dist(a[k], b[k]) < 1e-6 for k in ('forward', 'up')),
                       initial=a, attached=b)
        file, = profile.glob('sessions/*/session.json')
        saved = json.loads(file.read_text())
        trip.check('Save the chosen reference along with the camera',
                   saved['clock']['frame'] == 'focus' and saved['clock']['focusId'] == name
                   and saved['clock']['seconds'] == later and same_view(saved['camera'], moved),
                   checkpoint=saved)
        with trip.session(env, log, 'resume', gui=True, seed=seed):
            trip.wait(restore_event, 240)
            restored = read_frame(trip, turn, 'restored')
            trip.check('Reopen at the attached pose', same_view(moved, restored))
            trip.send('clock set 0')
            trip.ready()
            returned = read_frame(trip, start, 'returned')
            trip.check('Reverse the rotation without reattaching', same_view(first, returned))
            frame_mode(trip, name, 'world')
            trip.send(f'clock set {later}')
            trip.ready()
            fixed = read_frame(trip, turn, 'world')
            trip.check('Hold world coordinates while the same focus rotates',
                       same_view(returned, fixed)
                       and math.dist(relative(fixed, turn)['position'], b['position']) > .1*turn['radius']*turn['metresPerUnit'])
        if recorder.poll() is not None:
            raise OSError('Display recording stopped early')

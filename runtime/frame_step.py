"""Check paused moon-frame changes, reversals and restarts in physical metres."""
import json
import math
import os
from pathlib import Path

from .attachment import read_frame, reference, relative, same_relative
from .discovery import provider, restore_event
from .exploration import Trip, same_view
from .program_capture import recording_display
from .recovery import rendered


def physical(camera, frame, mode):
    """Measure in the body's axes or the system's axes, independent of Navigator."""
    if mode == 'focus':
        return relative(camera, frame)
    system = frame['reference']
    if system['id'] != 'system':
        raise ValueError('This control needs a nonrotating single-primary system.')
    # Project differences from the rendered sphere centre into the physical
    # basis before adding any large, system-scale translation. Only the eye
    # and aim point have an origin. Forward and up are unit directions.
    pose = relative(camera, dict(frame, axes=system['axes']))
    if mode == 'inertial':
        for key in ('position', 'target'):
            pose[key] = [x + origin for x, origin in zip(pose[key], system['originM'])]
    return pose


def unchanged(a, b):
    return (same_view(a, b) and math.dist(a['target'], b['target']) < .01
            and a['aperture'] == b['aperture'] and a['focusDistance'] == b['focusDistance'])


def switch(trip, name, mode, initial):
    trip.send('clock frame ' + mode)
    state = trip.wait(lambda e: e.get('changed') == 'session'
                      and e['to'].get('clock', {}).get('frame') == mode)['to']['clock']
    trip.ready()
    camera = rendered(trip)
    trip.check('Select ' + mode + ' at zero without changing the camera',
               state['paused'] and state['explicit'] and state['focusId'] == name
               and state['seconds'] == camera['epochSeconds'] == 0 and unchanged(initial, camera)
               and camera['sceneSerial'] == initial['sceneSerial'], clock=state, camera=camera)


def step(trip, mode, seconds, start, end, camera):
    trip.send(f'clock step {seconds:+d}')
    trip.ready()
    label = mode + ('-back' if seconds < 0 else '-forward')
    moved = read_frame(trip, end, label, rendered(trip))
    a, b = physical(camera, start, mode), physical(moved, end, mode)
    # Prove the chosen control distinguishes this frame from a different
    # frame. A stationary scene or a no-op clock must fail even on reversal.
    other = 'focus' if mode == 'translating' else 'translating'
    shift = math.dist(physical(camera, start, other)['position'], physical(moved, end, other)['position'])
    trip.check('Preserve the physical pose in ' + label,
               same_relative(a, b) and shift > .05 * start['radius'] * start['metresPerUnit']
               and camera['sceneSerial'] != moved['sceneSerial'], before=a, after=b,
               contrastFrame=other, displacementM=shift)
    return moved


def frame_step(app, folder, tmp):
    parts = Path(os.environ.get('SPLATIVERSE_PARTS', app.parent.parent))
    seed, name = 334, 'p1.m2'
    rows, _ = provider(parts, folder, [seed])[seed]
    body = next(b for b in rows if b['id'] == name)
    if body['kind'] != 'moon' or body['day']['unit'] != 'hour':
        raise ValueError('The generated control needs a moon with a measured day.')
    day = body['day']['value'] * 3600
    # A quarter turn and an eighth turn distinguish the rotating and
    # translating frames. A short inertial step keeps the moving moon in view.
    durations = dict(focus=round(day / 4), translating=round(day / 8), inertial=20)
    frames = {t: reference(parts, folder, seed, name, t, 'globe') for t in (0, *durations.values())}
    profile = folder / 'profile'
    with (recording_display(folder, tmp) as (env, log, recorder),
          (folder / 'checks.jsonl').open('x') as checks):
        env.update(SPLATIVERSE_SETTINGS=str(profile))
        trip = Trip(app, folder, tmp, checks)
        with trip.session(env, log, 'bind', '--browse', gui=True, seed=seed):
            trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
            trip.send(f'set exposure eye 0\nclock set 0\nat {name}\ngo {name} globe')
            trip.ready()
            trip.send('ray lens 24 25 0')
            initial = read_frame(trip, frames[0], 'initial')
            switch(trip, name, 'focus', initial)
            t = durations['focus']
            moved = step(trip, 'focus', t, frames[0], frames[t], initial)
            returned = step(trip, 'focus', -t, frames[t], frames[0], moved)
            trip.check('Reverse focus to the original pose', unchanged(initial, returned))
            switch(trip, name, 'translating', returned)
            t = durations['translating']
            moved = step(trip, 'translating', t, frames[0], frames[t], returned)
        for mode in ('translating', 'inertial'):
            t = durations[mode]
            file, = profile.glob('sessions/*/session.json')
            saved = json.loads(file.read_text())
            clock = saved['clock']
            trip.check('Save the ' + mode + ' observer',
                       clock['frame'] == mode and clock['focusId'] == name and clock['seconds'] == t
                       and saved['anchor']['focusFrame']['reference'] == frames[t]['reference']
                       and unchanged(moved, saved['camera']), checkpoint=saved)
            with trip.session(env, log, 'resume-' + mode, gui=True, seed=seed):
                checkpoint = trip.wait(restore_event, 240)['to']
                restored = read_frame(trip, frames[t], mode + '-restored', rendered(trip))
                trip.check('Resume in ' + mode,
                           checkpoint['clock'] == clock and unchanged(moved, restored))
                returned = step(trip, mode, -t, frames[t], frames[0], restored)
                trip.check('Reverse ' + mode + ' to the original pose', unchanged(initial, returned))
                if mode == 'translating':
                    switch(trip, name, 'inertial', returned)
                    t = durations['inertial']
                    moved = step(trip, 'inertial', t, frames[0], frames[t], returned)
        if recorder.poll() is not None:
            raise OSError('Display recording stopped early')

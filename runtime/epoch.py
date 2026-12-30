"""Advance a saved world's physical clock while the observer stays in orbit."""
import json
import math
import os
from pathlib import Path
import subprocess as sp
import time

from .installations import body_tools
from .exploration import Trip, same_view
from .program_capture import recording_display
from .recovery import rendered


def vector(tools, data, start, target, seconds):
    raw = sp.check_output([tools / 'sample', start, '0', '0', '0', str(seconds), '0', target],
                          input=data, timeout=20)
    result = json.loads(raw)
    point, = result['targets']
    offset = point['bodies.offset']
    if result['seconds'] != seconds or point['id'] != target or offset['unit'] != 'm':
        raise ValueError('Provider did not confirm the requested time, target and units.')
    return offset['value']


def snapshot(trip, tools, data, label, seconds):
    time.sleep(1)
    frame = rendered(trip)
    trip.send('survey')
    survey = trip.wait(lambda e: 'survey' in e)['survey']
    trip.send("site p12 0 0")
    site = trip.wait(lambda e: 'site' in e.get('entry', {}).get('details', {}))['entry']['details']['site']
    trip.capture(label)
    applied = frame['terrain']
    trip.check(f'{label} · Inspect the same instant through the session, camera and selected site',
               site['clock'] == survey['clock'] == dict(seconds=seconds, explicit=True, paused=True)
               and site['sample']['seconds'] == seconds and site['body'] == survey['body'] == 'p12'
               and all(v.get('epochSeconds') == seconds
                       for v in (frame, applied, survey['camera'], survey['terrain'])),
               frame=frame, survey=survey, site=site)
    state = {}
    with open(trip.events.name) as events:
        for line in events:
            event = json.loads(line)
            if event.get('changed') in ('bodies', 'illumination'):
                state[event['changed']] = event['to']
    chart = next(row for row in state['bodies'] if row['id'] == 'p12')['place']
    source = next(row for row in state['illumination']['p12'] if row['id'] == 'star')
    orbit = vector(tools, data, 'star', 'p12', seconds)
    star = vector(tools, data, 'p12', 'star', seconds)
    toward = [x / math.hypot(*star) for x in star]
    trip.check(f'{label} · Compare the body frame with Spatial and the rendered primary',
               chart['unit'] == 'au' and math.dist([x * 149597870700 for x in chart['value']], orbit)
               < 1e-5 * math.hypot(*orbit) and applied['primaryEnabled']
               and math.dist(toward, source['toward']) < 1e-5
               and math.dist(toward, applied['primaryTowardWorld']) < 1e-5,
               spatial=chart, light=source, offsetM=orbit, toward=toward, applied=applied)
    return frame


def preview(trip, initial, quarter):
    """Only publish motion after a matching completed frame, then resolve the paused scene."""
    trip.send(f'ray overlay standpoint on\nclock speed {quarter / 4:.6f}\nclock play')
    samples = []
    for _ in range(6):
        motion = trip.wait(lambda e: e.get('changed') == 'motion' and 'applied' in e['to'])['to']
        view = motion['applied']
        light, = motion['illumination']['p12']
        stamp = motion['clock']
        if not (stamp['scope'] == view['epochScope'] == 'primary-light-preview'
                and not stamp['paused'] and view['sceneEpochSeconds'] == initial['epochSeconds']
                and stamp['seconds'] == light['epochSeconds'] == view['epochSeconds']
                and view['sceneSerial'] == initial['sceneSerial'] and view['scene'] == initial['scene']
                and same_view(initial, view)
                and math.dist(light['toward'], view['terrain']['primaryTowardWorld']) < 1e-5):
            raise ValueError(f'Unmatched preview frame at {stamp}')
        samples.append(view)
    trip.send('clock pause')
    trip.ready()
    frame = rendered(trip)
    trip.capture('resolved')
    trip.check('Advance the primary light on one renderer and resolve a full scene on pause',
               all(b['epochSeconds'] > a['epochSeconds'] for a, b in zip(samples, samples[1:]))
               and math.dist(samples[-1]['terrain']['primaryTowardWorld'],
                             samples[0]['terrain']['primaryTowardWorld']) > .1
               and frame['epochSeconds'] >= samples[-1]['epochSeconds']
               and 'epochScope' not in frame and frame['sceneSerial'] != initial['sceneSerial']
               and same_view(initial, frame), samples=samples, resolved=frame)
    trip.send('clock speed 1')


def epoch(app, folder, tmp):
    parts = Path(os.environ.get('SPLATIVERSE_PARTS', app.parent.parent))
    bodies, tools = body_tools(parts)
    data = sp.check_output([tools / 'system', '-', '--with', 'climate', '--with', 'places'],
                           input=(bodies / 'system/kept-190.jsonl').read_bytes(), timeout=20)
    (folder / 'system.jsonl').write_bytes(data)
    day = next(r['day'] for r in map(json.loads, data.splitlines()) if r.get('id') == 'p12')
    if day['unit'] != 'hour' or day['value'] <= 0:
        raise ValueError('This journey requires a rotating body with a known day.')
    later = round(day['value'] * 3600 / 4, 6)
    profile = folder / 'profile'
    with recording_display(folder, tmp) as (env, log, _), (folder / 'checks.jsonl').open('x') as checks:
        env.update(SPLATIVERSE_SETTINGS=str(profile))
        trip = Trip(app, folder, tmp, checks)
        with trip.session(env, log, 'turn', '--browse', gui=True):
            trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
            trip.send('clock set 0')
            trip.wait(lambda e: e.get('changed') == 'session' and e['to']['clock'].get('explicit'))
            trip.send('go p12 orbit')
            trip.ready()
            trip.send('ray lens 40 20 0')
            initial = snapshot(trip, tools, data, 'zero', 0)
            trip.send(f'clock set {later}')
            trip.ready()
            moved = snapshot(trip, tools, data, 'quarter', later)
            trip.check('Keep the observer in the same body frame while the sky turns',
                       math.dist(initial['terrain']['primaryTowardWorld'], moved['terrain']['primaryTowardWorld']) > .5
                       and abs(initial['focalLengthMm'] - 40) < .01 and moved['focusDistance'] == 20
                       and same_view(initial, moved)
                       and initial['timeSeconds'] == moved['timeSeconds'])
        file, = profile.glob('sessions/*/session.json')
        saved = json.loads(file.read_text())
        trip.check('Save the physical epoch independently of the local animation',
                   saved['format'] == 2 and saved['clock']['seconds'] == saved['camera']['epochSeconds'] == later
                   and saved['camera']['timeSeconds'] != later, checkpoint=saved)
        with trip.session(env, log, 'restart', gui=True):
            trip.wait(lambda e: e.get('changed') == 'checkpoint' and e['to']['status'] == 'restored', 240)
            restored = snapshot(trip, tools, data, 'restored', later)
            trip.check('Restore the confirmed frame in a new process', same_view(restored, saved['camera']))
            preview(trip, restored, later)
            trip.send('clock reset')
            trip.ready()
            legacy = rendered(trip)
            trip.check('Return to authored lighting', 'epochSeconds' not in legacy
                       and 'epochSeconds' not in legacy['terrain'], frame=legacy)

"""Compare an orbit-only reference layer with the picture actually loaded by Ray."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess as sp
import time

from .installations import body_tools
from .discovery import provider
from .exploration import Trip
from .clock_metrics import timings
from .program_capture import recording_display
from .recovery import rendered


def candidate(catalogs):
    for seed, (rows, offers) in catalogs.items():
        for row in rows:
            name = row['id']
            if (row.get('envelope-jet-spacing', {}).get('value', 0) or 0) > 0 and (
                    'orbit' in offers.get(name, {}).get('places', [])):
                return seed, row
    raise ValueError('No orbit with a resolved reference layer. Inspect the catalogues or change --seeds.')


def measure(trip, tools, raw, body, label, seconds):
    from PIL import Image, ImageStat

    name = body['id']
    sample = json.loads(sp.check_output(
        [tools / 'sample', name, '0', '0', '0', str(seconds), '0', name], input=raw, timeout=25))
    fields, = sample['targets']
    keys = [key for key in body if key.startswith('envelope-') and body[key].get('value') is not None]
    trip.check('Resolve reference layer at ' + label,
               sample['seconds'] == seconds and 'envelope-radius' in keys
               and all(fields['bodies.' + k]['status'] == 'available'
                       and fields['bodies.' + k]['value'] == body[k]['value']
                       and fields['bodies.' + k].get('unit', '') == body[k].get('unit', '') for k in keys),
               sample=sample)
    trip.ready()
    # Inspect the browsed catalogue independently of the displayed map.
    trip.send(f'site {name} column')
    event = trip.wait(lambda e: 'column' in e.get('entry', {}).get('details', {}))
    column = event['entry']['details']['column']
    expected_column = {k: v for k, v in fields.items() if k.startswith('bodies.column-')}
    envelope = {k: v for k, v in fields.items() if k.startswith('bodies.envelope-')}
    trip.check('Match atmospheric reference in the session at ' + label,
               column['frame'] == name and column['seconds'] == seconds
               and 'bodies.column-pressure' in expected_column
               and column['fields'] == expected_column
               and column.get('envelope') == envelope, column=column)
    time.sleep(1)
    frame = rendered(trip)
    scene = frame['distant']
    sphere = next(s for s in scene['spheres'] if s['id'] == name)
    picture = sphere['picture']
    radius = sphere['radius'] * scene['metresPerUnit']
    trip.check('Apply the graph radius in orbit at ' + label,
               frame['epochSeconds'] == seconds and picture['status'] == 'loaded'
               and math.isclose(radius, body['envelope-radius']['value'], rel_tol=1.e-5)
               and not picture['reliefApplied'], radiusM=radius, camera=frame)
    maps = trip.folder / 'maps'
    maps.mkdir(exist_ok=True)
    forms = (trip.folder / 'forms.txt').read_text()
    expected = json.loads(sp.check_output([
        tools / 'looks', '--scenes', os.environ.get('SCENES', tools.parents[2] / 'ray/scenes'),
        '--ray-forms', forms, '--maps', maps, '--plate', tools / 'plate',
        '--epoch', str(seconds), name], input=raw, timeout=35))['render'][name]
    trip.check('Match the compiled orientation and scale at ' + label,
               scene['focusId'] == name and expected['actual'] == 'map'
               and expected['bandFrequency'] > 0
               and math.dist(expected['axis'], sphere['axis']) < 1.e-6
               and abs(math.remainder(expected['turnDeg'] - sphere['turnDeg'], 360)) < 1.e-4
               and expected['radius'] == sphere['radius']
               and math.isclose(expected['metresPerUnit'], scene['metresPerUnit'], rel_tol=1.e-7),
               expected=expected)
    path = maps / expected['picture']
    with Image.open(path) as image:
        digest = hashlib.sha256(image.convert('RGBA').tobytes()).hexdigest()
        trip.check('Match decoded provider and renderer pixels at ' + label,
                   image.size == (picture['width'], picture['height'])
                   and digest == picture['rgbaSha256'] and ImageStat.Stat(image.convert('L')).stddev[0] > 1,
                   digest=digest, picture=picture)
    with trip.film(label + '-envelope'):
        trip.capture(label)
    views = timings(trip, 'envelope', prefix=label + '-')
    trip.check('Record the inspected scene at ' + label,
               all(v['sceneSerial'] == frame['sceneSerial'] for v in views),
               sceneSerial=frame['sceneSerial'])
    with Image.open(trip.folder / (label + '.png')) as image:
        w, h = image.size
        middle = image.crop((w//2-h//4, h//4, w//2+h//4, 3*h//4))
        contrast = ImageStat.Stat(middle.convert('L')).stddev[0]
        trip.check('See structure in the central field at ' + label, contrast > 1, contrast=contrast)
    return sphere


def envelope(app, folder, tmp, seeds):
    parts = Path(os.environ.get('SPLATIVERSE_PARTS', app.parent.parent))
    catalogs = provider(parts, folder, seeds)
    seed, body = candidate(catalogs)
    name = body['id']
    _, tools = body_tools(parts)
    raw = (folder / f'{seed}-system.jsonl').read_bytes()
    with recording_display(folder, tmp) as (env, log, _), (folder / 'checks.jsonl').open('x') as checks:
        env['RAY_LOG_FRAMES'] = '1'
        trip = Trip(app, folder, tmp, checks)
        with trip.session(env, log, 'envelope', '--browse', '--no-session', gui=True, seed=seed):
            state = {}

            def snapshot(event):
                if event.get('changed') in ('bodies', 'worlds'):
                    state[event['changed']] = event['to']
                return event.get('changed') == 'startup' and event['to'] == {}

            trip.wait(snapshot, 45)
            views = state['worlds'][name]
            trip.check(f'Inspect {seed}/{name} in Navigator with no landing action',
                       body in state['bodies'] and body['ground']['value'] == 'no'
                       and 'orbit' in views and 'surface' not in views, body=body, views=views)
            trip.send(f'clock set 0\nat {name}\ngo {name} orbit')
            first = measure(trip, tools, raw, body, 'initial', 0)
            seconds = round(math.pi / (2 * abs(body['envelope-rotation']['value'])), 3)
            trip.send(f'clock set {seconds}')
            later = measure(trip, tools, raw, body, 'later', seconds)
            trip.check('Change orientation while reusing the reference map',
                       first['picture']['rgbaSha256'] == later['picture']['rgbaSha256']
                       and (math.dist(first['axis'], later['axis']) > 1.e-5
                            or abs(math.remainder(first['turnDeg'] - later['turnDeg'], 360)) > .001),
                       epochSeconds=seconds, first=first, later=later)

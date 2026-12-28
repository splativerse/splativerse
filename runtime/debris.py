"""Trace the same bounded population from a provider to Spatial and Ray."""
import json
import math
import os
from pathlib import Path
import subprocess as sp
import time

from .discovery import provider
from .exploration import Trip
from .program_capture import recording_display
from .recovery import rendered


def select(catalogs):
    for seed, (rows, offers) in catalogs.items():
        choices = [(row, offers[row['id']]['debris']) for row in rows
                   if row['kind'] == 'belt' and 'orbit' in offers.get(row['id'], {}).get('places', [])
                   and len(offers[row['id']].get('debris', {}).get('members', [])) >= 2]
        if choices:
            body, distribution = max(choices, key=lambda item: item[1]['opticalDepth'])
            return seed, body, distribution
    raise ValueError('No resolved belt with at least two members. Check forms or change --seeds.')


def visit(trip, distribution, label):
    trip.ready()
    time.sleep(.85)
    camera = rendered(trip)
    members = distribution['members']
    scene = camera['distant']
    scale = scene['metresPerUnit']
    spheres = scene['spheres']
    primary = members[0]
    center = spheres[0]['center']
    distance = math.dist(center, camera['position'])
    pose = trip.camera()
    for sample in (camera, pose):
        if not (sample.get('cartesian') is True and sample['frame'] == 'world'
                and sample['body'] == primary['id'] and sample['bodyCenter'] == center
                and sample['metresPerUnit'] == scale and sample['bodyRadius'] == spheres[0]['radius']
                and not {'address', 'latitudeDeg', 'longitudeDeg', 'heightM'} & sample.keys()):
            raise ValueError(f'Expected a scaled Cartesian pose for {primary["id"]}. Got {sample}')
    aim = [x + distance*f for x, f in zip(camera['position'], camera['forward'], strict=True)]
    errors = []
    for member, sphere in zip(members[:len(spheres)], spheres, strict=True):
        delta = [x - y for x, y in zip(member['positionM'], primary['positionM'], strict=True)]
        applied = [(x - y)*scale for x, y in zip(sphere['center'], center, strict=True)]
        errors.append(math.dist(applied, delta))
        if (member['id'] != sphere['id'] or errors[-1] > .1
                or not math.isclose(2*sphere['radius']*scale, member['diameterM'], rel_tol=1.e-7)):
            raise ValueError(f'Incorrect scale, identity or position for {member["id"]}')
    trip.check('Resolve the actual local frame at ' + label,
               camera['epochSeconds'] == distribution['seconds']
               and math.dist(aim, center) < .001 * spheres[0]['radius']
               and len(spheres) == scene['count'] == min(16, len(members))
               and scene['focusId'] == primary['id'] and trip.capture(label) > 8,
               camera=camera, maximumPositionErrorM=max(errors),
               distanceFromCenterM=distance * scale,
               clearanceM=distance * scale - primary['diameterM'] / 2)


def debris(app, folder, tmp, seeds):
    parts = Path(os.environ.get('SPLATIVERSE_PARTS', app.parent.parent))
    seed, body, initial = select(provider(parts, folder, seeds))
    name = body['id']
    primary = initial['members'][0]
    seconds = round(primary['periodS']/8, 3)
    rows = (folder / f'{seed}-system.jsonl').read_bytes()
    compiled = json.loads(sp.check_output([
        parts / 'bodies/build/bin/looks', '--quick', '--ray-forms', (folder / 'forms.txt').read_text(),
        '--scenes', os.environ.get('SCENES', parts / 'ray/scenes'), '--epoch', str(seconds), name],
        input=rows, timeout=20))
    later = compiled['debris']
    with recording_display(folder, tmp) as (env, log, _), (folder / 'checks.jsonl').open('x') as checks:
        trip = Trip(app, folder, tmp, checks)
        with trip.session(env, log, 'debris', '--browse', '--no-session', gui=True, seed=seed):
            state = trip.wait(lambda e: e.get('changed') == 'debris', 45)['to']
            trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
            trip.check(f'Identify the sampled belt {seed}/{name} in Navigator',
                       state[name] == initial and 0 < initial['opticalDepth']
                       and initial['population'] == body['bodies']['value']
                       and sum(m['weight'] for m in initial['members']) == initial['population']
                       and primary['diameterM'] == body['largest']['value'],
                       first=primary, population=initial['population'], opticalDepth=initial['opticalDepth'])
            trip.send(f'at {name}\nclock speed 3600\nclock play')
            before, after = [trip.wait(lambda e: e.get('changed') == 'motion')['to'] for _ in range(2)]
            trip.send('clock pause')
            paused = trip.wait(lambda e: e.get('changed') == 'session'
                               and e['to'].get('clock', {}).get('paused'))['to']['clock']
            trip.check('Advance the orbital sample before opening Ray',
                       before['clock']['seconds'] < after['clock']['seconds'] <= paused['seconds']
                       and all(packet['debris'][name]['seconds'] == packet['clock']['seconds']
                               for packet in (before, after))
                       and before['debris'][name]['members'][0]['positionM']
                           != after['debris'][name]['members'][0]['positionM'],
                       before=before['clock'], after=after['clock'], paused=paused)
            trip.send(f'clock set 0\nat {name}\ngo {name} orbit')
            visit(trip, initial, 'initial')
            trip.send(f'clock set {seconds}')
            moved = trip.wait(lambda e: e.get('changed') == 'debris', 45)['to'][name]
            trip.check('Advance the same members in their parent frame',
                       moved == later and later['seconds'] == seconds
                       and [m['id'] for m in initial['members']] == [m['id'] for m in later['members']]
                       and math.dist(primary['positionM'], later['members'][0]['positionM']) > 0,
                       first=later['members'][0], epochSeconds=seconds)
            visit(trip, later, 'later')

"""One observer from a generated shoreline to the same body's orbital views and back."""
import math
from pathlib import Path
import time

from .attachment import read_frame, reference
from .coast_clock import clock
from .discovery import provider
from .exploration import same_view, standing
from .frame_step import step, switch, unchanged
from .home import placement, population, settled_surface
from .recovery import rendered


def survey(trip):
    trip.send('survey')
    return trip.wait(lambda e: 'survey' in e, 60)['survey']


def transect(trip, start):
    """Walk the measured east-west section of the displayed plate terrain."""
    origin = start['camera']
    scale = start['terrain']['referenceRadiusM'] * math.cos(math.radians(origin['latitudeDeg']))

    def east(pose):
        return scale * math.radians(math.remainder(pose['longitudeDeg'] - origin['longitudeDeg'], 360))

    def walk_to(label, x):
        current = trip.camera()
        direction = 1 if x > east(current) else -1
        turn = math.remainder(current['headingDeg'] - direction * 90, 360)
        trip.send(f'ray turn {turn:.9f}')
        time.sleep(.5)
        deadline = time.monotonic() + 35
        trip.send('ray stride 1 0 0 off')
        try:
            while time.monotonic() < deadline:
                time.sleep(.18)
                if direction * (x - east(trip.camera())) < .5:
                    break
        finally:
            trip.send('ray stride 0 0 0 off')
        trip.settle()
        here = survey(trip)
        offset = east(here['camera'])
        trip.check('Walk to the ' + label, standing(here) and abs(offset - x) < 2
                   and here['terrain']['scatter']['id'] == start['terrain']['scatter']['id']
                   and trip.capture(label) > 8, eastM=offset, survey=here)
        _, pool, cover, _ = population(trip, here, require_margin=label == 'waterline')
        return here, pool, cover['value'][1]

    with trip.film('shore'):
        _, pool, fringe = walk_to('waterline', 40)
        _, middle, clearing = walk_to('clearing', 0)
        grove, inland, woodland = walk_to('grove', -32)
    trip.check('Find denser canopy inland in the same pool',
               pool == middle == inland and woodland > clearing and woodland > fringe,
               canopy=[fringe, clearing, woodland])
    with trip.film('grove-light'):
        trip.send('ray drop lamp')
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            time.sleep(.8)
            lit = survey(trip)
            lamps = [b for b in lit['terrain'].get('dynamics', {}).get('bodies', []) if b['kind'] == 'lamp']
            if lamps:
                break
        trip.check('Place a lamp in the grove without moving the camera', len(lamps) == 1 and
                   same_view(grove['camera'], lit['camera']) and trip.capture('grove-lit') > 8, survey=lit)
        trip.send('ray drop nothing')
    return grove


def orbital_frames(trip, env, report):
    seed, body = int(report['system']), report['body']
    parts = Path(env.get('SPLATIVERSE_PARTS', trip.app.parent.parent))
    rows, _ = provider(parts, trip.folder, [seed])[seed]
    day = next(row['day'] for row in rows if row['id'] == body)
    if day['unit'] != 'hour' or day['value'] <= 0:
        raise ValueError('The frame comparison requires a measured day')
    t = round(day['value'] * 3600 / 8)
    refs = {s: reference(parts, trip.folder, seed, body, s, 'globe') for s in (0, t, 60)}
    trip.send('clock set 0')
    trip.ready()
    # The terrain camera and the distant globe are distinct authored views.
    trip.send(f'set exposure eye 0\nat {body}\ngo {body} globe')
    trip.ready()
    trip.send('ray lens 24 25 0')
    pose = read_frame(trip, refs[0], 'globe')
    for mode, delta in [('focus', t), ('translating', t), ('inertial', 60)]:
        switch(trip, body, mode, pose)
        away = step(trip, mode, delta, refs[0], refs[delta], pose)
        back = step(trip, mode, -delta, refs[delta], refs[0], away)
        trip.check('Return from ' + mode, unchanged(pose, back))
        pose = back
    trip.send('clock frame world\nclock reset')
    trip.ready()


def excursion(trip, env, report):
    original = report['camera']
    patch = placement(trip, report)
    grove = transect(trip, report)
    rewound = clock(trip, env, grove)
    eye = rewound['camera']
    datum = eye['address'].split('@')[0]
    with trip.film('departure'):
        trip.fly(f"ray fly-to {datum}@{eye['latitudeDeg']:.7f},{eye['longitudeDeg']:.7f},5000000,90,-80")
        orbit = rendered(trip)
        trip.check('Ascend from the grove in the terrain scene',
                   orbit['sceneSerial'] == eye['sceneSerial'] and abs(orbit['heightM']-5000000) < 1
                   and trip.capture('above-grove') > 8, camera=orbit)
    orbital_frames(trip, env, report)
    trip.send(f"go {report['body']} orbit")
    trip.ready()
    trip.send(f"ray lens {original['focalLengthMm']:.6f} {original['focusDistance']} {original['aperture']}")
    with trip.film('descent'):
        arrival = trip.fly('ray fly-to ' + original['address'] + ' surface')
        if arrival['navigation'] == 'flight':
            trip.send('ray fly')
        trip.settle()
        result = settled_surface(trip, survey(trip))
        trip.check('Land at the original shoreline and time', standing(result)
                   and result['body'] == report['body'] and result['system'] == report['system']
                   and result['clock'] == report['clock'] and placement(trip, result) == patch
                   and math.dist(original['position'], result['camera']['position']) < .1
                   and math.dist(original['forward'], result['camera']['forward']) < .001
                   and abs(original['focalLengthMm'] - result['camera']['focalLengthMm']) < .001
                   and trip.capture('landed') > 8, survey=result)
    return result

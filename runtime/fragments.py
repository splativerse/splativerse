"""Visit a dry height map and a frozen water surface with the Life profile absent."""
import math
import time

from .exploration import Trip, standing
from .home import settled_surface
from .program_capture import recording_display
from .recovery import rendered


def light_surface(trip, digest):
    trip.send('ray drop lamp')
    trip.wait(lambda e: e.get('entry', {}).get('command') == 'ray drop lamp'
              and e['entry'].get('done'))
    # Cold starts can delay the first local object until its shader is ready.
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        time.sleep(.8)
        trip.send('survey')
        lit = trip.wait(lambda e: 'survey' in e, 60)['survey']
        lamps = [b for b in lit['terrain'].get('dynamics', {}).get('bodies', [])
                 if b['kind'] == 'lamp']
        if lamps:
            break
    else:
        raise TimeoutError('Ray did not report a lamp on the landed surface')
    trip.check('Observe the dropped lamp on the same terrain',
               lit['terrain']['surfaceStream']['digest'] == digest and len(lamps) == 1,
               lamp=lamps[0])


def visit(trip, seed, name, site, support):
    trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
    lat, lon = map(float, site.split(','))
    if support == 'frozen-sea':
        trip.send('set exposure fixed 2')
    trip.send(f'at {name}')
    trip.wait(lambda e: e.get('changed') == 'at' and e['to'] == name)
    trip.send(f'go {name} {lat} {lon}')
    trip.ready()
    trip.settle()
    camera = rendered(trip)
    datum = camera['address'].split('@')[0]
    trip.send(f'ray goto {datum}@{site},0,85.36,-30.49 surface')
    trip.settle()
    trip.send('survey')
    report = trip.wait(lambda e: 'survey' in e, 60)['survey']
    report = settled_surface(trip, report)
    pose, terrain = report['camera'], report['terrain']
    rocks = terrain.get('surfaceStream', {})
    fragment = rocks.get('nearest', {}).get('properties', {})
    layer = terrain.get('scatter', {})
    trip.capture(support)
    radius = report['properties']['radius']
    metres = math.floor(radius['value'] * 6371000 + .5)
    trip.check(f'Use the generated radius on {support}',
               radius['unit'] == 'earth' and terrain['radiusExplicit']
               and terrain['referenceRadiusM'] == metres and datum.endswith(f'-r{metres}')
               and abs(math.hypot(*pose['position']) - pose['heightM'] - metres) < .01
               and ('gas' not in terrain or terrain['gas']['referenceRadiusM'] == metres),
               referenceRadiusM=metres, address=pose['address'])
    trip.check(f'Walk on {support} with grounded blocks and chips',
               report['system'] == ('kept-190.jsonl' if seed == '190' else seed) and report['body'] == name
               and abs(pose['latitudeDeg']-lat) < .00001 and abs(pose['longitudeDeg']-lon) < .00001
               and abs(pose['pitchDeg']+30.49) < .1 and standing(report)
               and layer.get('id') and 'biosphere' not in report['properties']
               and terrain['frozenSea'] == (support == 'frozen-sea')
               and rocks.get('support') == support and rocks.get('digest') and rocks['firstId']
               and fragment.get('phase') == 'solid'
               and fragment.get('material') == ('water' if support == 'frozen-sea' else 'mineral')
               and any(g['properties'].get('placement') == 'relief-1'
                       and g['properties'].get('sizeModel') == 'bank-1'
                       for g in rocks['groups']) == (support == 'ground')
               and not rocks['failures'] and rocks['renderResident']
               and 0 < rocks['secondaryAccepted'] < rocks['accepted'] <= rocks['supplied'] <= 64 * 24
               and layer['small'] > 0 and layer['submitted'] >= layer['small'],
               survey=report)
    with trip.film(support + '-light'):
        light_surface(trip, rocks['digest'])
        trip.capture(support + '-lit')
        trip.send('ray turn 60')
        trip.settle()
        trip.send('ray turn -60')
        trip.settle()
    after = rendered(trip)
    trip.check('Keep the fragment resource through a turn and a local light',
               after['terrain']['surfaceStream']['digest'] == rocks['digest']
               and abs(after['headingDeg']-pose['headingDeg']) < .1, camera=after)
    trip.send('ray drop nothing')
    # Compare the grain diameter with the nominal footprint at nadir.
    # The receipt describes a filtered layer, not individual colliders.
    with trip.film(support + '-grains'):
        trip.send(f'ray goto {datum}@{site},0,85.36,-89 surface')
        trip.settle()
        trip.send('ray lens 180 2 0')
        time.sleep(.5)
        trip.send('survey')
        close = trip.wait(lambda e: 'survey' in e, 60)['survey']
        zoom = close['camera']
        trip.capture(support + '-grains')
        fines = rocks.get('fines', {})
        footprint = (2 * close['terrain']['walkSupport']['clearanceM']
                     * math.tan(math.radians(zoom['verticalFovDeg']) / 2) / zoom['pixels'][1])
        trip.check('Inspect grain cover on the same region at 180 mm',
                   standing(close) and abs(zoom['focalLengthMm']-180) < .01 and abs(zoom['pitchDeg']+89) < .1
                   and zoom['terrain']['surfaceStream']['digest'] == rocks['digest']
                   and zoom['terrain']['surfaceStream'].get('fines') == fines and bool(fines)
                   and 0 < fines['share'] <= 1 and 0 < footprint < fines['diameterM'] <= .0255,
                   camera=zoom, nominalFootprintM=footprint)
        trip.send(f"ray lens {pose['focalLengthMm']:.6f} {pose['focusDistance']} {pose['aperture']}")

    # Keep the resource while the renderer chooses a cheaper representation.
    high = pose['heightM'] + 800
    with trip.film(support + '-ascent'):
        trip.fly(f'ray fly-to {datum}@{site},{high:.4f},85.36,-89')
        trip.capture(support + '-above')
    raised = rendered(trip)
    detail = raised['terrain']['scatter']
    trip.check('Ascend beyond individual chips without changing the surface source',
               detail['id'] == layer['id'] and not raised['terrain']['surfaceStream']['failures']
               and raised['terrain']['referenceRadiusM'] == metres
               and abs(math.hypot(*raised['position']) - raised['heightM'] - metres) < .01
               and abs(raised['focalLengthMm']-pose['focalLengthMm']) < .01
               and detail['small'] < layer['small']
               and abs(raised['heightM'] - high) < 1, camera=raised)

    if support == 'frozen-sea':
        # Keep the altitude proportional to this world's size and frame the whole disc.
        orbit_height = 2 * metres
        with trip.film(support + '-orbit'):
            orbit = trip.fly(f'ray fly-to {datum}@{site},{orbit_height},85.36,-89')
            trip.capture(support + '-orbit')
            trip.check('Frame the frozen world from three radii out',
                       abs(math.hypot(*orbit['position']) - 3*metres) < 1
                       and orbit['terrain']['referenceRadiusM'] == metres
                       and orbit['terrain']['frozenSea'], camera=orbit)
            trip.fly(f'ray fly-to {datum}@{site},{high:.4f},85.36,-89')
            trip.send(f'ray goto {datum}@{site},0,85.36,-30.49 surface')
            trip.settle()
            trip.send('survey')
            back = settled_surface(trip, trip.wait(lambda e: 'survey' in e, 60)['survey'])
            trip.capture(support + '-return')
        stream = back['terrain']['surfaceStream']
        trip.check('Recover the same ice blocks after orbit',
                   standing(back) and math.dist(pose['position'], back['camera']['position']) < .01
                   and stream['renderResident'] and stream['digest'] == rocks['digest']
                   and stream['firstId'] == rocks['firstId'], survey=back)


def fragments(app, folder, tmp):
    cases = [('190', 'p5', '-7.3377269,-28.3366886', 'ground'), ('10', 'p13', '0,0', 'frozen-sea')]
    with recording_display(folder, tmp) as (env, log, _), (folder / 'checks.jsonl').open('x') as checks:
        env['RAY_LOG_FRAMES'] = '1'
        trip = Trip(app, folder, tmp, checks)
        for seed, name, site, support in cases:
            with trip.session(env, log, support, '--no-session', '--browse', gui=True, seed=seed):
                visit(trip, seed, name, site, support)

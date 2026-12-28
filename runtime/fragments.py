"""Visit a dry height map and a frozen water surface with the Life profile absent."""
import math
import time

from .exploration import Trip, standing
from .program_capture import recording_display
from .recovery import rendered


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
    pose, terrain = report['camera'], report['terrain']
    rocks = terrain.get('fragments', {})
    trip.capture(support)
    trip.check(f'Walk on {support} with grounded blocks and chips',
               report['system'] == ('kept-190.jsonl' if seed == '190' else seed) and report['body'] == name
               and abs(pose['latitudeDeg']-lat) < .00001 and abs(pose['longitudeDeg']-lon) < .00001
               and abs(pose['pitchDeg']+30.49) < .1 and standing(report)
               and 'scatter' not in terrain and 'biosphere' not in report['properties']
               and terrain['frozenSea'] == (support == 'frozen-sea')
               and rocks.get('support') == support and rocks['id']
               and 0 < rocks['submitted'] <= rocks['accepted'] <= rocks['supplied'] <= 600,
               survey=report)
    with trip.film(support + '-light'):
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
                   lit['terrain']['fragments']['id'] == rocks['id'] and len(lamps) == 1,
                   lamp=lamps[0])
        trip.capture(support + '-lit')
        trip.send('ray turn 60')
        trip.settle()
        trip.send('ray turn -60')
        trip.settle()
    after = rendered(trip)
    trip.check('Keep the fragment resource through a turn and a local light',
               after['terrain']['fragments']['id'] == rocks['id']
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
        trip.check('Inspect grain cover on the original patch at 180 mm',
                   standing(close) and abs(zoom['focalLengthMm']-180) < .01 and abs(zoom['pitchDeg']+89) < .1
                   and zoom['terrain']['fragments']['id'] == rocks['id']
                   and zoom['terrain']['fragments'].get('fines') == fines and bool(fines)
                   and abs(fines['latitudeDeg']-lat) < 1e-6 and abs(fines['longitudeDeg']-lon) < 1e-6
                   and 0 < fines['share'] <= 1 and 0 < footprint < fines['diameterM'] < fines['widthM'],
                   camera=zoom, nominalFootprintM=footprint)
        trip.send(f"ray lens {pose['focalLengthMm']:.6f} {pose['focusDistance']} {pose['aperture']}")

    # The patch survives ascent even when its geometry leaves the view.
    high = pose['heightM'] + 800
    with trip.film(support + '-ascent'):
        trip.fly(f'ray fly-to {datum}@{site},{high:.4f},85.36,-89')
        trip.capture(support + '-above')
    raised = rendered(trip)
    detail = raised['terrain']['fragments']
    trip.check('Keep visible blocks as smaller chips fall below a pixel',
               detail['id'] == rocks['id'] and detail['accepted'] == rocks['accepted']
               and detail['fines'] == fines and abs(raised['focalLengthMm']-pose['focalLengthMm']) < .01
               and detail['unavailable'] == 0 and detail['subpixel'] > 0
               and detail['resolved'] == detail['submitted'] > 0
               and detail['resolved'] + detail['proxy'] + detail['subpixel'] == detail['accepted']
               and abs(raised['heightM'] - high) < 1, camera=raised)


def fragments(app, folder, tmp):
    cases = [('190', 'p5', '-7.3377269,-28.3366886', 'ground'), ('10', 'p13', '0,0', 'frozen-sea')]
    with recording_display(folder, tmp) as (env, log, _), (folder / 'checks.jsonl').open('x') as checks:
        trip = Trip(app, folder, tmp, checks)
        for seed, name, site, support in cases:
            env['SPLATIVERSE_FRAGMENT_SITE'] = site
            with trip.session(env, log, support, '--no-session', '--browse', gui=True, seed=seed):
                visit(trip, seed, name, site, support)

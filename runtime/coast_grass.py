"""Compare undergrowth at a fixed coastal site through motion and changes in projected size."""
import math
import time

from .coast_orbit import survey
from .exploration import standing
from .recovery import rendered


def grass(trip, env, report):
    pose = report['camera']
    patch = report['terrain']['scatter']
    enabled = env.get('SPLATIVERSE_UNDERGROWTH') != '0'
    shoots = patch.get('secondaryAccepted', 0)
    trip.check('Check the selected undergrowth layer',
               (0 < shoots <= patch.get('secondarySupplied', 0) if enabled else not shoots),
               scatter=patch)
    site = pose['address'].split('@')[0] + f"@{pose['latitudeDeg']:.7f},{pose['longitudeDeg']:.7f}"
    landing = site + ',0,280,-26 surface'
    trip.send('ray goto ' + landing)
    trip.settle()

    def view(name):
        first = rendered(trip)
        time.sleep(1.2)
        last = rendered(trip)
        layer = last['terrain']['scatter']
        trip.check('Inspect ' + name,
                   layer['id'] == patch['id'] and layer['accepted'] == patch['accepted']
                   and last['lastRecordedFrame'] > first['lastRecordedFrame']
                   and trip.capture(name) > 8, camera=last, firstFrame=first['lastRecordedFrame'])
        return last

    start = view('ground')
    with trip.film('blades'):
        trip.send('ray lens 75 4 0')
        time.sleep(.4)
        close = view('detail')
        trip.check('Inspect blade tips at 75 mm', abs(close['focalLengthMm']-75) < .01)
        trip.send('ray lens 30 6 0')
        for sign in (1,-1):
            trip.send(f'ray stride {sign} 0 0 off')
            try:
                time.sleep(2.4)
            finally:
                trip.send('ray stride 0 0 0 off')
            trip.settle()
            stop = view('inland' if sign > 0 else 'back')
            distance = math.dist(start['position'], stop['position'])
            trip.check('Walk inland' if sign > 0 else 'Reverse the walk',
                       distance > 1 if sign > 0 else distance < 1, distanceM=distance)
        trip.send('ray drop lamp')
        trip.wait(lambda e: e.get('entry', {}).get('command') == 'ray drop lamp'
                  and e['entry'].get('done'))
        time.sleep(1)
        lit = survey(trip)
        objects = lit['terrain'].get('dynamics', {}).get('bodies', [])
        trip.check('Light the patch', any(b['kind'] == 'lamp' for b in objects))
        view('lit')
        trip.send('ray drop nothing')
    with trip.film('grass-height'):
        trip.fly('ray fly-to ' + site + ',1250,270,-89')
        high = view('overhead')
        trip.check('Reach the coarse forest tiles', abs(high['heightM']-1250) < 1
                   and high['terrain']['scatter']['sketched'] > 0)
        arrival = trip.fly('ray fly-to ' + landing)
        if arrival['navigation'] == 'flight':
            trip.send('ray fly')
        trip.settle()
        view('landed')
    final = survey(trip)
    trip.check('Recover the same planting at walking height',
               standing(final) and math.dist(start['position'],final['camera']['position']) < .1
               and final['terrain']['scatter']['id'] == patch['id'], survey=final)
    return final

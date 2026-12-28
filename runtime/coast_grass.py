"""Compare undergrowth at a fixed coastal site through motion and changes in projected size."""
import math
import time

from .coast_clock import _sunset
from .coast_orbit import survey
from .exploration import standing
from .home import settled_surface
from .recovery import rendered


def grass(trip, env, report):
    pose = report['camera']
    patch = report['terrain']['scatter']
    home = report['terrain']['surfaceStream']
    trip.check('Inspect secondary growth and the supporting soil',
               0 < home['secondaryAccepted'] <= home['secondarySupplied']
               and all(0 <= v <= 1 for v in home['surfaceMix'].values()), region=home)
    visited = {tuple(home['home']): home['digest']}
    site = pose['address'].split('@')[0] + f"@{pose['latitudeDeg']:.7f},{pose['longitudeDeg']:.7f}"
    landing = site + ',0,280,-26 surface'
    trip.send('ray goto ' + landing)
    trip.settle()

    def view(name):
        first = rendered(trip)
        time.sleep(1.2)
        last = rendered(trip)
        layer = last['terrain']['scatter']
        page = last['terrain']['surfaceStream']
        if last['navigation'] == 'walk':
            if not page.get('digest'):
                last = settled_surface(trip, survey(trip))['camera']
                page = last['terrain']['surfaceStream']
            trip.check('Verify supported growth at ' + name,
                       page.get('digest') and visited.setdefault(tuple(page['home']), page['digest']) == page['digest']
                       and page.get('nearest',{}).get('id') and page['accepted'] > 0, region=page)
        trip.check('Inspect ' + name,
                   not page['failures'] and layer['prototypeCount'] == patch['prototypeCount']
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
    # Same westward transect as coast-orbit, seen across the blades.
    lat = pose['latitudeDeg']
    radius = report['terrain']['referenceRadiusM'] * math.cos(math.radians(lat))
    lon = pose['longitudeDeg'] - math.degrees(18 / radius)
    west = pose['address'].split('@')[0] + f"@{lat:.7f},{lon:.7f}"
    trip.send('ray goto ' + west + ',0,150,-20 surface')
    trip.settle()
    grove = view('stand')
    normal, sunset, day, heading = _sunset(trip, env, report)
    trip.send(f'clock set {round(sunset - day / 24)}')
    trip.ready()
    trip.settle()
    with trip.film('grass-light'):
        side = view('grazing')
        sun = side['terrain']['primaryTowardWorld']
        elevation = math.degrees(math.asin(sum(a*b for a,b in zip(normal,sun))))
        trip.check('Observe the stand under low sunlight', 0 < elevation < 22
                   and math.dist(grove['position'], side['position']) < .1, elevationDeg=elevation)
        trip.send(f"ray turn {math.remainder(side['headingDeg'] - heading, 360):.8f}")
        trip.settle()
        view('backlit')
    original = report['clock']
    trip.send(f"clock set {original['seconds']}" if original.get('explicit') else 'clock reset')
    trip.ready()
    trip.settle()
    with trip.film('grass-height'):
        trip.fly('ray fly-to ' + site + ',1250,270,-89')
        high = view('overhead')
        trip.check('Reach the coarse forest tiles', abs(high['heightM']-1250) < 1
                   and high['terrain']['scatter']['sketched'] > 0)
        if patch.get('distant'):
            trip.fly('ray fly-to ' + site + ',20000,270,-89')
            distant = view('field')['terrain']['scatter']
            trip.check('Group nearby grass and release subpixel geometry on ascent',
                       0 < high['terrain']['scatter']['fieldGaussians'] < high['terrain']['scatter']['sketched']
                       and distant['small'] == 0 and distant['fieldGaussians'] <= high['terrain']['scatter']['fieldGaussians'], scatter=distant)
        arrival = trip.fly('ray fly-to ' + landing)
        if arrival['navigation'] == 'flight':
            trip.send('ray fly')
        trip.settle()
        view('landed')
    final = settled_surface(trip, survey(trip))
    trip.check('Recover the same planting at walking height',
               standing(final) and final['clock'] == original and math.dist(start['position'],final['camera']['position']) < .1
               and final['terrain']['surfaceStream']['digest'] == home['digest'], survey=final)
    return final

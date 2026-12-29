"""Leave the landing site, cross generated ground and revisit the original region."""
import math
import time

from .coast_orbit import survey
from .home import settled_surface


def regions(trip, env, report, *, landing=None, walk_regions=False):
    pose = report['camera']
    initial = report['terrain']['surfaceStream']
    name = pose['address'].split('@')[0]
    lat, lon = pose['latitudeDeg'], pose['longitudeDeg']
    m_per_degree = math.radians(report['terrain']['referenceRadiusM']) * math.cos(math.radians(lat))
    homes = {tuple(initial['home'])}

    def inspect(label):
        current = settled_surface(trip, survey(trip))
        page = current['terrain']['surfaceStream']
        homes.add(tuple(page['home']))
        trip.check('Resolve ' + label, page.get('digest') and page.get('renderResident')
                   and not page['failures'] and trip.capture(label) > 8, survey=current)
        return current

    with trip.film('inland'):
        # Compass bearings increase clockwise. Ray measures a turn to the left.
        trip.send(f'ray turn {math.remainder(pose["headingDeg"]-270,360):.7f}')
        time.sleep(.5)
        facing = trip.camera()
        trip.check('Face west before walking', facing['navigation'] == 'walk'
                   and abs(math.remainder(facing['headingDeg'] - 270, 360)) < .1,
                   initialDeg=pose['headingDeg'], headingDeg=facing['headingDeg'])
        trip.send('ray stride 1 0 0 off')
        try:
            time.sleep(4)
        finally:
            trip.send('ray stride 0 0 0 off')
        trip.settle()
        inspect('walk')
        if walk_regions:
            # Check changes of actual region ownership at walking height.
            # Travel through the ordinary input path, including collisions.
            trail = [initial['home']]
            deadline = time.monotonic() + 90
            previous = None
            trip.send('ray stride 1 0 0 on')
            try:
                while time.monotonic() < deadline and len({tuple(h) for h in trail}) < 3:
                    time.sleep(1)
                    now = trip.camera()
                    page = now['terrain']['surfaceStream']
                    if now['navigation'] != 'walk' or page['failures']:
                        break
                    if page.get('digest') and page['home'] != trail[-1]:
                        trail.append(page['home'])
                    # Sidestep a trunk if forward progress stops.
                    if previous and math.dist(previous, now['position']) < .5:
                        trip.send('ray stride 0 1 0 on')
                        time.sleep(.6)
                        trip.send('ray stride 1 0 0 on')
                    previous = now['position']
            finally:
                trip.send('ray stride 0 0 0 off')
            trip.settle()
            trip.check('Cross two region boundaries on foot', len({tuple(h) for h in trail}) >= 3, trail=trail)
            inspect('on-foot')
        for distance in (320, 1400, 4500):
            arrival = trip.fly(f'ray fly-to {name}@{lat:.7f},{lon-distance/m_per_degree:.7f},0,270,-18 surface')
            if arrival['navigation'] == 'flight':
                trip.send('ray fly')
            trip.settle()
            inspect(f'west-{distance}')
        if landing:
            x, y = landing
            arrival = trip.fly(f'ray fly-to {name}@{x:.7f},{y:.7f},0,185,-38 surface')
            if arrival['navigation'] == 'flight':
                trip.send('ray fly')
            trip.settle()
            site = inspect('extra-landing')
            here = site['camera']
            page = site['terrain']['surfaceStream']
            trip.check('Measure the requested landing without changing the host',
                       site['body'] == report['body'] and site['system'] == report['system']
                       and abs(here['latitudeDeg'] - x) < .00001
                       and abs(math.remainder(here['longitudeDeg'] - y, 360)) < .00001
                       and bool(page.get('nearest')) == bool(page['accepted']),
                       coordinates=landing, region=page)
    trip.check('Cross multiple surface regions',len(homes)>=4,homes=sorted(homes))
    with trip.film('arrival'):
        arrival = trip.fly(f'ray fly-to {name}@{lat:.7f},{lon:.7f},0,95,-23 surface')
        if arrival['navigation']=='flight':
            trip.send('ray fly')
        trip.settle()
        trip.send('ray hud maximum')
        final = inspect('arrival')
    trip.send('ray hud minimal')
    returned = final['terrain']['surfaceStream']
    trip.check('Return to identical generated placements',
               all(initial[k]==returned[k] for k in ('home','digest','firstId','accepted','nearest')),
               first=initial,returned=returned)
    trip.check('Regenerate after provider and renderer release',
               returned['generation'] > initial['generation']
               and returned['renderGeneration'] != initial['renderGeneration']
               and returned['released'] > initial['released']
               and returned['renderRetired'] > initial['renderRetired'],
               first=initial,returned=returned)
    return final

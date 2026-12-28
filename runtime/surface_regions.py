"""Leave the landing site, cross generated ground and revisit the original region."""
import math
import time

from .coast_orbit import survey
from .home import settled_surface


def regions(trip, env, report, *, landing=None):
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
        trip.send(f'ray turn {math.remainder(270-pose["headingDeg"],360):.7f}')
        time.sleep(.5)
        trip.send('ray stride 1 0 0 off')
        try:
            time.sleep(4)
        finally:
            trip.send('ray stride 0 0 0 off')
        trip.settle()
        inspect('walk')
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

"""Leave the landing site, cross generated ground and revisit the original region."""
import math
import time

from . import neighbors
from .coast_orbit import survey
from .exploration import standing
from .home import check_optical_pieces, settled_surface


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


def gap_contact(page, radius):
    """Check accepted centres. Full population evidence comes from the worker survey."""
    hits = neighbors.complete_hits(page)
    if not hits or page.get('omitted'):
        return None
    nearest = page['nearby']['nearest']
    if nearest['distanceNominalM'] >= radius:
        return hits[nearest['id']]
    return None


def regenerated(before, after):
    return (before['generation'] != after['generation']
            and before['renderGeneration'] != after['renderGeneration']
            and after['released'] > before['released']
            and after['renderRetired'] > before['renderRetired']
            and all(before[k] == after[k] for k in ('home', 'digest', 'accepted'))
            and before.get('nearest') == after.get('nearest'))


def revisit(trip, env, report, *, landing, walk_regions=False, gap=None):
    """Compare a populated contact across a flight away, return and home restart."""
    datum = report['camera']['address'].split('@')[0]
    lat, lon = landing
    angle = '57,-20' if walk_regions else '0,-89'

    def land(label, site=landing, radius=None):
        x, y = site
        target = f'{datum}@{x:.7f},{y:.7f},0,{angle}'
        arrival = trip.fly('ray fly-to ' + target + ' surface')
        if arrival['navigation'] == 'flight':
            trip.send('ray fly')
        trip.settle()
        current = settled_surface(trip, survey(trip))
        pose = current['camera']
        page = current['terrain']['surfaceStream']
        tolerance = .00001
        found = bool(page.get('nearest', {}).get('id'))
        evidence = dict(survey=current)
        if radius is not None:
            # Check within a few centimetres of the requested gap centre.
            tolerance = .0000005
            found = standing(current) and bool(gap_contact(page, radius))
            evidence.update(radiusNominalM=radius, coordinates=site)
        trip.check('Inspect ' + label, current['body'] == report['body']
                   and abs(pose['latitudeDeg'] - x) < tolerance
                   and abs(math.remainder(pose['longitudeDeg'] - y, 360)) < tolerance
                   and page.get('digest') and page.get('renderResident') and not page['failures']
                   and trip.capture(label) > 8 and found, **evidence)
        return current

    with trip.film('revisit'):
        trip.send('ray lens 70 5 0' if walk_regions else 'ray lens 44 2 0')
        contact = land('contact')
        before = contact['terrain']['surfaceStream']
        if walk_regions:
            neighbors.walk_across(trip, contact)
        if gap:
            for offset in (20, 6):
                height = contact['camera']['heightM'] + offset
                trip.fly(f'ray fly-to {datum}@{lat:.7f},{lon:.7f},{height:.4f},0,-89')
                time.sleep(1)
                view = trip.camera()
                trip.check(f'Approach contact from {offset} m above the walking pose',
                           abs(view['heightM'] - height) < .1 and abs(view['pitchDeg'] + 89) < .1
                           and abs(view['latitudeDeg'] - lat) < .00001
                           and abs(math.remainder(view['longitudeDeg'] - lon, 360)) < .00001
                           and trip.capture(f'approach-{offset}') > 8, camera=view)
            first_gap = land('gap', gap[:2], gap[2])['terrain']['surfaceStream']
        away = math.remainder(lon + 5, 360)
        orbit = trip.fly(f'ray fly-to {datum}@{lat/2:.7f},{away:.7f},350000,0,-85')
        trip.check('Reach orbit over another region', orbit['heightM'] > 340000
                   and trip.capture('away') > 8, camera=orbit)
        # Orbit retires the draw set but asks for few fine pages. Land
        # elsewhere to exercise the independent provider cache too.
        other = math.remainder(lon - .05, 360)
        arrival = trip.fly(f'ray fly-to {datum}@{lat:.7f},{other:.7f},0,90,-24 surface')
        if arrival['navigation'] == 'flight':
            trip.send('ray fly')
        trip.settle()
        stop = settled_surface(trip, survey(trip))
        region = stop['terrain']['surfaceStream']
        trip.check('Visit a second surface region', region.get('digest')
                   and region['home'] != before['home'] and not region['failures'],
                   survey=stop)
        if gap:
            last_gap = land('gap-return', gap[:2], gap[2])['terrain']['surfaceStream']
            trip.check('Recover the same gap after provider and renderer release',
                       regenerated(first_gap, last_gap)
                       and gap_contact(first_gap, gap[2]) == gap_contact(last_gap, gap[2]),
                       first=first_gap, returned=last_gap, radiusNominalM=gap[2])
        result = land('revisited')
        check_optical_pieces(trip, 'Keep the same optical groups through orbital travel',
                             contact=contact['camera'], revisited=result['camera'])
        after = result['terrain']['surfaceStream']
        if walk_regions:
            neighbors.compare(trip, 'Recover the inspected group members after orbit', before, after)
        trip.check('Regenerate the same contact after orbital travel',
                   regenerated(before, after),
                   first=before, returned=after)
    return result

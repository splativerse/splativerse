"""Replay a cold forest approach and inspect mixed ground on a generated planet."""
from collections import Counter
import time

from .coast_orbit import survey
from .exploration import Trip, standing
from .fragments import light_surface
from .home import settled_surface
from .neighbors import complete_hits
from .program_capture import recording_display
from .recovery import rendered


def canopy_forms(camera):
    """Count accepted roots on the home page, independent of the visible tile count."""
    page = camera['terrain']['surfaceStream']
    counts = Counter()
    if page['renderResident'] and not page['failures']:
        for group in page['groups']:
            properties = group['properties']
            if properties.get('stratum') == 'canopy':
                counts[properties['form']] += group['accepted']
    return counts


def woodland(app, folder, tmp):
    with recording_display(folder, tmp) as (env, log, _), (folder / 'checks.jsonl').open('x') as checks:
        trip = Trip(app, folder, tmp, checks)
        env['RAY_LOG_FRAMES'] = '1'
        with trip.session(env, log, 'woodland', '--no-session', '--browse', '--with', 'biosphere',
                          gui=True, seed='5158'):
            trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
            trip.send('at p3')
            trip.wait(lambda e: e.get('changed') == 'at' and e['to'] == 'p3')
            trip.send('go p3 orbit')
            trip.ready()
            datum = rendered(trip)['address'].split('@')[0]

            def hold(name, pose):
                trip.send(f'ray goto {datum}@{pose}')
                time.sleep(4)
                camera = rendered(trip)
                lat, lon, height, heading, pitch = map(float, pose.split(','))
                expected = (lat, lon, height, heading, pitch)
                keys = ('latitudeDeg', 'longitudeDeg', 'heightM', 'headingDeg', 'pitchDeg')
                trip.check('Inspect ' + name, all(abs(camera[k]-v) < tol for k, v, tol in
                           zip(keys, expected, (.00001, .00001, 1., .05, .05)))
                           and trip.capture(name) > 8, camera=camera)
                return camera

            with trip.film('forest'):
                start = hold('unvisited', '10,-152,1100,225,-8')
                trip.fly(f'ray fly-to {datum}@10,-152,550,225,-9')
                time.sleep(3)
                trip.capture('canopy')
                trip.fly(f'ray fly-to {datum}@10,-152,250,225,-6')
                time.sleep(3)
                low = rendered(trip)
                for label, camera in [('approach', start), ('descent', low)]:
                    page = camera['terrain']['surfaceStream']
                    trip.check('Draw distant stands during ' + label,
                               page['canopySurveys'] > 0 and not page['canopyFailures']
                               and not page['failures'] and camera['terrain']['scatter']['sketched'] > 0,
                               camera=camera)
                trip.capture('inland')
                trip.fly(f'ray fly-to {datum}@10,-152,1100,225,-8')
            with trip.film('shore'):
                hold('island', '-43.1841835,-149.3774687,851.17,93.45,-2.20')
                hold('twilight', '58.7649019,-91.2535204,9602.13,231.70,9.50')
                hold('overhead', '22.6988859,-151.9988498,416.05,118.33,-85.94')
                sparse = hold('sparse', '22.6988859,-151.9988498,416.05,147.30,-38')
                # These two sites can fill the same number of planting slots.
                # Check for different mixtures, without pinning exact counts.
                inland, hillside = canopy_forms(low), canopy_forms(sparse)
                trip.check('Distinguish the two canopy mixtures',
                           len(inland) > 1 and inland['compact'] > sum(inland.values()) / 2
                           and len(hillside) > 1 and hillside['pole'] > sum(hillside.values()) / 2,
                           inland=inland, hillside=hillside)
            with trip.film('stones'):
                trip.send(f'ray goto {datum}@22.6991780,-151.9990597,0,0,-20 surface')
                trip.settle()
                report = settled_surface(trip, survey(trip))
                page = report['terrain']['surfaceStream']
                groups = page['groups']
                trip.check('Walk among stones and rooted plants', standing(report)
                           and page['renderResident'] and not page['failures']
                           and sum(g['accepted'] for g in groups) == page['accepted']
                           and any(g['properties'].get('sizeModel') == 'bank-1' for g in groups)
                           and any('lineageId' in g['properties'] for g in groups)
                           and trip.capture('stones') > 8, survey=report)
                light_surface(trip, page['digest'])
                trip.capture('lit-stones')
                trip.send('ray drop nothing')
            with trip.film('revisit'):
                back = hold('return', '10,-152,1100,225,-8')
                page = back['terrain']['surfaceStream']
                trip.check('Revisit after eviction', page['released'] > 0 and
                           page['canopySurveys'] > start['terrain']['surfaceStream']['canopySurveys']
                           and not page['canopyFailures'] and not page['failures'], stream=page)
                trip.fly(f'ray fly-to {datum}@10,-152,1100,270,-8')

        with trip.session(env, log, 'bare-ground', '--no-session', '--browse', '--with', 'biosphere',
                          gui=True, seed='190'):
            trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
            trip.send('at p12')
            trip.wait(lambda e: e.get('changed') == 'at' and e['to'] == 'p12')
            trip.send('go p12 26.3638710 -47.3892361')
            trip.ready()
            trip.settle()
            datum = rendered(trip)['address'].split('@')[0]
            with trip.film('bare-walk'):
                previous = None
                for name, pose, expect_block in [
                        ('bare', '26.3638710,-47.3892361,0,90.46,-14.29', True),
                        ('gap', '26.3634125,-47.3883793,0,0,-20', False)]:
                    trip.send(f'ray goto {datum}@{pose} surface')
                    trip.settle()
                    report = settled_surface(trip, survey(trip))
                    page = report['terrain']['surfaceStream']
                    groups = page['groups']
                    hits = complete_hits(page)
                    nearby_block = any(hit['properties'].get('layer') == 'block' for hit in hits.values())
                    trip.check('Inspect sterile ground at ' + name, standing(report)
                               and report['body'] == 'p12' and page['support'] == 'ground'
                               and page['renderResident'] and not page['failures']
                               and not report['terrain']['scatter']['trees']
                               and any(g['properties'].get('placement') == 'relief-1'
                                       and g['properties'].get('sizeModel') == 'bank-1' for g in groups)
                               and hits and page['nearby']['radiusNominalM'] == 16
                               and nearby_block == expect_block
                               and (previous is None or previous == (page['home'], page['digest']))
                               and all(g['properties'].get('material') == 'mineral' for g in groups)
                               and trip.capture(name) > 8, survey=report)
                    previous = page['home'], page['digest']

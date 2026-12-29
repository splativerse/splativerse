"""Find a generated coast, pin its orbit, then return to a different saved pose."""
import json
import math
import time

from . import neighbors
from .exploration import Trip, same_view, standing
from .program_capture import recording_display
from .recovery import rendered


QUERY = ('find 20000 kind=planet class=rock ground=yes pressure>0.65 pressure<1.6 '
         'sea>0.08 sea<0.88 gravity>6 gravity<15 light>0.55 light<1.5 '
         'water=liquid warmth>273 warmth<305 cloud>0.05 settled=yes biosphere=')


def discover(trip, selected_seed=None):
    def page(condition):
        trip.send(QUERY + condition)
        entry = trip.wait(lambda e: e.get('entry', {}).get('done') and
                          'search' in e['entry'].get('details', {}), 120)['entry']
        search = entry['details']['search']
        trip.check('Complete bounded search for ' + condition,
                   search['completed'] and not search['truncated'] and search['results']
                   and search['examined'] == search['lastSeed'] == 20000 and search['firstSeed'] == 1
                   and all(r['values']['biosphere'] == condition and r['values']['biosphere-eligible'] == 1
                           and r['units']['gravity'] == 'm/s2' for r in search['results']), search=search)
        return search

    page('sterile')
    matches = page('established')
    trip.send('find save coasts')
    trip.wait(lambda e: e.get('said','').startswith('Saved '))
    # Choose a familiar surface gravity without relying on a particular seed or ordinal.
    candidates = [r for r in matches['results'] if selected_seed is None or int(r['seed']) == selected_seed]
    if not candidates:
        raise ValueError(f'System {selected_seed} has no matching coast in the completed search')
    target = min(candidates, key=lambda r: (abs(r['values']['gravity'] - 9.81), r['seed'], r['id']))
    seed, body = str(target['seed']), target['id']
    trip.send(f'seed {seed} {body}')
    trip.wait(lambda e: e.get('changed') == 'seed' and e.get('to') == seed)
    trip.send('pin orbit ' + body)
    trip.wait(lambda e: e.get('changed') == 'pinnedOrbit' and e.get('to') == f'{seed} / {body}')
    return seed, body, matches


def population(trip, report, *, require_margin=False, site_pose=None):
    pose = report['camera'] if site_pose is None else site_pose
    trip.send(f"site {report['body']} {pose['latitudeDeg']:.7f} {pose['longitudeDeg']:.7f} within 8 filter 2")
    site = trip.wait(lambda e: 'site' in e.get('entry', {}).get('details', {}))['entry']['details']['site']
    sample = site['sample']
    target, = sample['targets']
    if require_margin:
        wet = target['ray.terrain.wet-share']['value']
        trip.check('Stand on dry ground with water inside the survey footprint',
                   0 < wet < 1 and target['bodies.land-contact']['status'] == 'available',
                   site=site)
    cover = target['life.cover']
    growth = target['life.growth']
    layers = ('ground', 'canopy')
    values = cover['value']
    trip.check('Resolve seasonal cover at the surveyed contact',
               site['system'] == report['system'] and target['id'] == report['body']
               and sample['radius'] == 8 and sample['resolutionM'] == 2
               and sample['seconds'] == report['clock']['seconds']
               and target['life.pool']['status'] == 'available'
               and cover['status'] == 'available' and cover['patchWidthM'] == 16
               and growth['status'] == 'available' and growth['value'] == len(growth['shapes']) > 0
               and all(min(shape['budget'][k] for k in ('remainingPa', 'stemRemainingNm', 'anchorageRemainingNm')) >= 0
                       for shape in growth['shapes'])
               and len(values) == 2 and len(cover['members']) > 1
               and all(0 < total <= 1 and math.isclose(total, sum(
                   member['fraction'] for member in cover['members'] if member['stratum'] == layer))
                       for layer, total in zip(layers, values)), site=site)
    return target['bodies.land-contact'], target['life.pool'], cover, growth


def settled_surface(trip, report):
    """Wait for the ordinary region supplied under the current observer."""
    deadline = time.monotonic() + 30
    while 'surfaceStream' in report['terrain']:
        page = report['terrain']['surfaceStream']
        if page.get('failures') or (page.get('renderResident') and page.get('digest')):
            break
        if time.monotonic() > deadline:
            break
        time.sleep(.4)
        trip.send('survey')
        report = trip.wait(lambda e: 'survey' in e, 60)['survey']
    return report


def placement(trip, report):
    scatter = report['terrain'].get('scatter', {})
    if page := report['terrain'].get('surfaceStream'):
        trip.check('Render the generated surface at the observer',
                   bool(scatter.get('id')) and not page['failures'] and page.get('digest')
                   and page.get('renderResident') and page.get('nearest', {}).get('id') and 0 < page['accepted'] <= page['supplied']
                   and scatter['trees'] > 0 and scatter['small'] > 0,
                   region=page, scatter=scatter)
        return page['digest']
    trip.check('Render the supplied patch with trees and ground plants',
               bool(scatter.get('id')) and 0 < scatter['accepted'] <= scatter['supplied']
               and scatter['trees'] > 0 and scatter['small'] > 0
               and scatter['submitted'] == scatter['trees'] + scatter['small'],
               scatter=scatter)
    return scatter['id'], scatter['supplied'], scatter['accepted']


def check_optical_pieces(trip, step, **views):
    """Compare prepared mesh groups, independent of visible instance counts."""
    if not any('opticalPieces' in view for view in views.values()):
        return  # Legacy renderer or a scene without grouped meshes.
    samples = {name: view.get('opticalPieces') for name, view in views.items()}
    counts = [(sample.get('groups'), sample.get('triangles'))
              for sample in samples.values() if isinstance(sample, dict)]
    trip.check(step, len(counts) == len(samples)
               and all(type(g) is int and type(t) is int and 0 < g <= t
                       and (g, t) == counts[0] for g, t in counts),
               opticalPieces=samples)


def settled_contact(saved, after):
    """Allow only vertical settling within the walk-support tolerance."""
    p, q = saved['position'], after['position']
    r, s = math.hypot(*p), math.hypot(*q)
    if not r or not s or abs(r - s) >= .05 or saved['navigation'] != 'walk' or after['navigation'] != 'walk':
        return False
    return same_view(saved, dict(after, position=[x * r / s for x in q]))


def home(app, folder, tmp, activity=None, *, selected_seed=None, log_frames=False,
         log_selection=False, check_nearby=False):
    profile = folder / 'profile'
    with (recording_display(folder, tmp) as (env, log, recorder),
          (folder / 'checks.jsonl').open('x') as checks):
        env.update(SPLATIVERSE_SETTINGS=str(profile), QT_SCALE_FACTOR='1')
        env.pop('QT_SCREEN_SCALE_FACTORS', None)
        if log_frames:
            env['RAY_LOG_FRAMES'] = '1'
        if log_selection:
            env['RAY_SURFACE_SELECTION'] = '1'
        trip = Trip(app, folder, tmp, checks)
        with trip.session(env, log, 'find', '--no-session', '--browse', '--with', 'biosphere', gui=True):
            seed, body, matches = discover(trip, selected_seed)
        pin = (profile / 'startup.json').read_bytes()
        trip.check('Save generated orbit separately from the observer',
                   json.loads(pin)['seed'] == seed and not list(profile.glob('sessions/*/session.json')))
        with trip.session(env, log, 'orbit', gui=True, seed=None):
            trip.ready()
            time.sleep(1)
            first = rendered(trip)
            trip.check('Open the pinned orbit', first['sample'] == 'rendered' and first['heightM'] > 100000
                       and trip.capture('orbit') > 8, camera=first)
            trip.send('find read coasts')
            entry = trip.wait(lambda e: 'search' in e.get('entry', {}).get('details', {}))['entry']
            trip.check('Inspect the saved page without moving Ray',
                       entry['details']['search'] == matches and same_view(first, rendered(trip)))
            command = f'go {body} coast'
            trip.send(command)
            # A same-scene jump can finish without any new scene-load event.
            trip.wait(lambda e: e.get('entry', {}).get('command') == command and e['entry'].get('done'))
            trip.wait(lambda e: e.get('changed') == 'session' and e['to'].get('body') == body
                      and e['to'].get('pose', {}).get('heightM', math.inf) < 10000, 90)
            time.sleep(2)
            trip.send('survey')
            report = trip.wait(lambda e: 'survey' in e, 60)['survey']
            report = settled_surface(trip, report)
            trip.check('Survey the generated coast',
                       report['system'] == seed and report['body'] == body
                       and report['properties']['biosphere']['value'] == 'established'
                       and report['properties']['sea-phase']['value'] == 'liquid' and standing(report)
                       and math.isclose(report['terrain']['gravityMps2'],
                                        report['properties']['gravity']['value'], rel_tol=1e-5)
                       and trip.capture('coast') > 8, survey=report)
            if activity:
                population(trip, report)
                placement(trip, report)
                source = report['terrain']['scatter']['id']
                report = activity(trip, env, report)
                report = settled_surface(trip, report)
                patch = placement(trip, report)
                trip.check('Keep the surface source through the visit', report['terrain']['scatter']['id'] == source)
            before = population(trip, report)
        checkpoint, = profile.glob('sessions/*/session.json')
        saved = json.loads(checkpoint.read_bytes())
        trip.check('Save the coastal observer', saved['anchor']['body'] == body and
                   saved['clock'] == report['clock'] and same_view(report['camera'], saved['camera'])
                   and not same_view(first, saved['camera']), checkpoint=saved)
        with trip.session(env, log, 'return', gui=True, seed=None):
            restored = trip.wait(lambda e: e.get('changed') == 'checkpoint'
                                 and e['to']['status'] == 'restored', 240)['to']
            trip.check('Reload the exact saved checkpoint',
                       all(restored[key] == saved[key] for key in ('camera', 'clock', 'anchor', 'reality', 'revision')))
            # Physics can already have refined support before the first
            # session event. Check both live and rendered poses independently.
            live = trip.wait(lambda e: e.get('changed') == 'session'
                             and e['to'].get('pose', {}).get('position'))['to']['pose']
            early = rendered(trip)
            trip.capture('return-first')
            trip.check('Restore the walking pose at first contact',
                       settled_contact(saved['camera'], live) and settled_contact(saved['camera'], early)
                       and saved['camera']['timeSeconds'] == early['timeSeconds'], live=live, early=early,
                       liveSettledM=live['heightM'] - saved['camera']['heightM'])
            time.sleep(3)
            after = rendered(trip)
            trip.check('Resume the observer before the pinned orbit',
                       settled_contact(saved['camera'], after) and after['timeSeconds'] == saved['camera']['timeSeconds']
                       and (profile / 'startup.json').read_bytes() == pin and trip.capture('return') > 8,
                       camera=after, early=early, settledM=after['heightM'] - saved['camera']['heightM'])
            trip.send('survey')
            again = trip.wait(lambda e: 'survey' in e, 60)['survey']
            again = settled_surface(trip, again)
            trip.check('Restore the same ground and graph inputs',
                       standing(again) and report['properties'] == again['properties']
                       and abs(report['terrain']['walkSupport']['clearanceM'] -
                               again['terrain']['walkSupport']['clearanceM']) < .05, survey=again)
            # Compare like-for-like queries. A millimetre of walking drift
            # can round longitude into the adjacent seven-decimal address.
            # The live pose, support and page are checked independently.
            trip.check('Reproduce the saved contact, pool and mixture at the original site',
                       population(trip, again, site_pose=report['camera']) == before)
            if activity:
                if before_page := report['terrain'].get('surfaceStream'):
                    check_optical_pieces(trip, 'Restore the same optical groups after restart',
                                         saved=report['camera'], first=early, settled=again['camera'])
                    if before_page.get('renderResident') and before_page.get('accepted'):
                        initial = early.get('terrain', {}).get('surfaceStream', {})
                        trip.check('Restore local detail before revealing the walking view',
                                   initial.get('home') == before_page['home']
                                   and initial.get('renderResident')
                                   and (not before_page.get('smallResident') or initial.get('smallResident')),
                                   region=initial)
                    after_page = again['terrain']['surfaceStream']
                    if check_nearby:
                        neighbors.compare(trip, 'Recover the inspected group members after restart',
                                          before_page, after_page)
                    trip.check('Regenerate the same region after restart',
                               all(after_page[k] == before_page[k] for k in ('home','digest','firstId','accepted','nearest')),
                               region=after_page)
                trip.check('Restore the same placement resource', placement(trip, again) == patch)
            trip.send('pin clear')
            trip.wait(lambda e: e.get('changed') == 'pinnedOrbit' and not e['to'])
        trip.check('Clear the pin while retaining the observer',
                   not (profile / 'startup.json').exists() and checkpoint.exists())
        if recorder.poll() is not None:
            raise OSError('Display recording stopped early')

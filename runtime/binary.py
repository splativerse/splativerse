"""Measure a second star on ground beyond the primary's terminator."""
import json
import math
import os
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory
import time

from .installations import body_tools
from .control import control_launcher
from .exploration import Trip, same_view
from .program_capture import recording_display
from .recovery import rendered


def unit(vector):
    length = math.hypot(*vector)
    return [v / length for v in vector]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def night_site(first, second):
    # Orient the radial normal 20 degrees past primary sunset, in the
    # plane of the two lights. Require daylight from the companion.
    projection = dot(first, second)
    if abs(projection) >= .95:
        return None
    tangent = unit([v - projection * u for u, v in zip(first, second, strict=True)])
    angle = math.radians(20)
    normal = [math.cos(angle) * v - math.sin(angle) * u for u, v in zip(first, tangent, strict=True)]
    if dot(normal, second) < .5:
        return None
    return round(math.degrees(math.asin(normal[1])), 7), round(math.degrees(math.atan2(normal[0], normal[2])), 7)


def discover(tools, scenes, forms, folder, seeds):
    """Choose a cold, dry, exposed surface with a strong separation of lighting."""
    candidates = []
    for seed in seeds:
        raw = sp.check_output([tools / 'system', str(seed), '--with', 'climate', '--with', 'places',
                               '--with', 'companions'], timeout=30)
        (folder / f'{seed}-system.jsonl').write_bytes(raw)
        quick = sp.check_output([tools / 'looks', '--quick', '--scenes', scenes, '--ray-forms', forms,
                                 '--epoch', '0'], input=raw, timeout=30)
        (folder / f'{seed}-offers.jsonl').write_bytes(quick)
        offers = {o['id']: o for o in map(json.loads, quick.splitlines())}
        catalog = {b['id']: b for b in map(json.loads, raw.splitlines()) if 'id' in b}
        for name, body in catalog.items():
            offer = offers.get(name, {})
            lights = offer.get('illumination', [])
            if (len(lights) != 2 or 'orbit' not in offer.get('places', [])
                    or body.get('ground', {}).get('value') != 'yes' or body.get('sea', {}).get('value') != 0
                    or body.get('air', {}).get('value') not in ('lost', 'frozen')
                    or not all((v.get('irradianceWm2') or 0) > 0 for v in lights)):
                continue
            site = night_site(*(v['toward'] for v in lights))
            if site:
                ratio = lights[1]['irradianceWm2'] / lights[0]['irradianceWm2']
                # Prefer a vacuum from atmospheric loss over a frozen column.
                score = (body['air']['value'] == 'lost', ratio)
                candidates.append((score, seed, name, site, raw, catalog))
    (folder / 'maps').mkdir()
    for _, seed, name, site, raw, catalog in sorted(candidates, key=lambda row: row[0], reverse=True):
        expected = json.loads(sp.check_output([
            tools / 'looks', '--scenes', scenes, '--ray-forms', forms, '--maps', folder / 'maps',
            '--plate', tools / 'plate', '--epoch', '0', f'--at={site[0]},{site[1]},orbit', name
        ], input=raw, timeout=35))
        if len(expected.get('directionalLights', [])) != 2 or not expected['terrain']['radiusExplicit']:
            continue
        sources = [light['id'] for light in expected['illumination']]
        center = json.loads(sp.check_output([tools / 'sample', name, '0', '0', '0', '0', '0', *sources],
                                            input=raw, timeout=20))
        (folder / 'adapter.json').write_text(json.dumps(expected, indent=2))
        (folder / 'center.json').write_text(json.dumps(center, indent=2))
        return seed, name, site, catalog, expected, center
    raise ValueError('No mapped airless binary with a lit night side. Check --seeds and directional support.')


def advance_pair(trip, name, frame, expected, day):
    """Compare both applied directions at each acknowledgement and after full resolution."""
    if day.get('unit') != 'hour' or not day.get('value', 0) > 0 or 'previewLights' not in expected:
        raise ValueError('The binary needs a resolved day and two advertised preview bindings.')
    rate = min(1e6, day['value'] * 3600 / 12)
    trip.send(f'clock speed {rate:.8f}\nclock play')
    frames = []
    for _ in range(8):
        motion = trip.wait(lambda e: e.get('changed') == 'motion' and 'applied' in e['to'])['to']
        clock, view = motion['clock'], motion['applied']
        sources = motion['illumination'][name]
        slots = view['terrain']['directionalLights']
        if not (clock['scope'] == view['epochScope'] == 'directional-light-preview'
                and not clock['paused'] and view['epochSeconds'] == clock['seconds']
                and view['sceneEpochSeconds'] == frame['epochSeconds']
                and same_view(frame, view) and view['sceneSerial'] == frame['sceneSerial']
                and view['scene'] == frame['scene'] and len(sources) == len(slots) == 2
                and all(source['id'] == original['id'] and source['epochSeconds'] == clock['seconds']
                        and slot['enabled'] and slot['shadow'] == original['shadow']
                        and math.dist(slot['towardWorld'], source['toward']) < 2e-6
                        for source, slot, original in zip(sources, slots, expected['directionalLights'], strict=True))):
            raise ValueError(f'Unmatched light pair at {clock}. See both.jsonl.')
        frames.append(dict(epoch=clock['seconds'], frame=view['lastRecordedFrame'], slots=slots, sources=sources))
    trip.capture('preview')
    trip.send('clock pause')
    trip.ready()
    final = rendered(trip)
    trip.capture('paused')
    trip.send('survey')
    report = trip.wait(lambda e: 'survey' in e)['survey']
    final_slots = report['terrain']['directionalLights']
    trip.check('Advance both lights together and keep the orbital viewpoint through a full pause',
               all(a['epoch'] < b['epoch'] and a['frame'] < b['frame'] for a, b in zip(frames, frames[1:]))
               and all(math.dist(a['towardWorld'], b['towardWorld']) > .1
                       for a, b in zip(frames[0]['slots'], frames[-1]['slots'], strict=True))
               and final['epochSeconds'] == report['clock']['seconds'] >= frames[-1]['epoch']
               and report['clock']['paused'] and 'epochScope' not in final and same_view(frame, final)
               and len(final_slots) == 2
               and all(slot['enabled'] and slot['shadow'] == original['shadow']
                       for slot, original in zip(final_slots, expected['directionalLights'], strict=True)),
               frames=frames, resolved=final, survey=report)


def capture(trip, env, log, label, ray, seed, name, site, expected, day=None):
    lat, lon = site
    address = f"{expected['ground']}@{lat:.7f},{lon:.7f},{2.3 * expected['terrain']['referenceRadiusM']:.2f},0,-90"
    with trip.session(env, log, label, '--with', 'companions', '--ray', ray, '--browse',
                      '--no-session', gui=True, seed=seed):
        trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
        trip.send(f'set exposure fixed 6\nclock set 0\nat {name}\ngo {name} {lat:.7f} {lon:.7f} orbit')
        trip.ready()
        trip.send(f'ray goto {address}')
        time.sleep(2)
        frame = rendered(trip)
        trip.capture(label)
        trip.send('survey')
        survey = trip.wait(lambda e: 'survey' in e)['survey']
        trip.send(f'site {name} {lat:.7f} {lon:.7f}')
        report = trip.wait(lambda e: 'site' in e.get('entry', {}).get('details', {}))['entry']['details']['site']
        scene = Path(frame['scene']).read_text()
        (trip.folder / f'{label}.scene').write_text(scene)
        trip.check(f'{label} · Inspect the same body, surface normal and frozen epoch',
                   report['body'] == survey['body'] == name and report['systemParts'] == survey['systemParts'] == ['companions']
                   and report['clock'] == survey['clock'] == dict(seconds=0, explicit=True, paused=True)
                   and report['sample']['seconds'] == 0 and same_view(frame, survey['camera'])
                   and all(v.get('epochSeconds') == 0 for v in (frame, frame['terrain'], survey['terrain'], survey['camera']))
                   and frame['exposureMode'] == 'fixed' and frame['exposureStops'] == 6
                   and frame['address'].split('@')[0] == expected['ground']
                   and abs(frame['heightM'] - 2.3 * expected['terrain']['referenceRadiusM']) < 1
                   and math.dist([lat, lon], [frame['latitudeDeg'], frame['longitudeDeg']]) < .00001,
                   rendered=frame, site=report, survey=survey)
        if day is not None:
            advance_pair(trip, name, frame, expected, day)
        return frame, survey, report


def compare_lights(trip, catalog, expected, center, both, control):
    frame, survey, site = both
    primary, alone, original = control
    actual = frame['terrain']['directionalLights']
    measured = survey['terrain']['directionalLights']
    up = unit(frame['position'])
    reference = (trip.folder / 'primary.scene').read_text().rstrip()
    scene = (trip.folder / 'both.scene').read_text().rstrip()
    base, _, extra = scene.rpartition('\n')
    for label in ('primary', 'both'):
        with (trip.folder / f'{label}.jsonl').open() as events:
            charts = [e['to'].get(center['frame']) for e in map(json.loads, events)
                      if e.get('changed') == 'illumination']
        chart = next((c for c in charts if c and c[0].get('epochSeconds') == 0), None)
        trip.check(f'{label} · Match Navigator illumination with the scene adapter',
                   chart == expected['illumination'], chart=chart)
    trip.check('Hold the camera, graph sources and primary fixed while masking the second light',
               same_view(primary, frame) and primary['pixels'] == frame['pixels']
               and center['frame'] == site['body'] and dot(up, frame['forward']) < -.999999
               and base.rstrip() == reference and extra.startswith('(directional ')
               and original['sources'] == site['sources'] and len(actual) == len(measured) == 2
               and 'directionalLights' not in primary['terrain'] and 'directionalLights' not in alone['terrain']
               and primary['terrain']['primaryEnabled'] and frame['terrain']['primaryEnabled']
               and math.dist(primary['terrain']['primaryTowardWorld'], actual[0]['towardWorld']) < 2e-6
               and any('only the primary' in n for n in alone['notes']))
    for i, (offer, light, source) in enumerate(zip(expected['directionalLights'], expected['illumination'],
                                                   center['targets'], strict=True)):
        name = source['id']
        graph = source['bodies.irradiance']
        local = site['sources'][i]
        toward = unit(source['bodies.offset']['value'])
        cosine = dot(up, toward)
        trip.check(f'{name} · Match physical flux, direction, display color, intensity and shadow mode',
                   name == offer['id'] == light['id'] == local['id']
                   and center['seconds'] == light['epochSeconds'] == 0
                   and catalog[name]['temperature']['value'] == light['temperatureK']
                   and source['bodies.offset']['unit'] == 'm'
                   and math.dist(offer['towardWorld'], toward) < 1e-5
                   and graph['unit'] == local['bodies.irradiance']['unit'] == 'W/m2'
                   and math.isclose(graph['value'], light['irradianceWm2'], rel_tol=1e-5)
                   and math.isclose(local['bodies.irradiance']['value'], graph['value'], rel_tol=.001)
                   and math.dist(toward, light['toward']) < 1e-5
                   and (cosine < -.25 if i == 0 else cosine > .49)
                   and abs(measured[i]['incidence'] - max(0, cosine)) < 2e-6
                   and all(v['slot'] == i and v['enabled'] and v['shadow'] == offer['shadow'] == ('primary', 'local-hard')[i]
                           and math.dist(v['towardWorld'], toward) < 2e-6
                           and math.dist(v['color'], offer['color']) < 2e-6
                           and math.isclose(v['intensity'], offer['intensity'], rel_tol=2e-6)
                           for v in (actual[i], measured[i])),
                   provider=source, adapter=offer, applied=measured[i], cosine=cosine)


def binary(app, folder, tmp, seeds):
    from PIL import Image, ImageChops, ImageStat

    parts = Path(os.environ.get('SPLATIVERSE_PARTS', app.parent.parent))
    ray = Path(os.environ.get('RAY', parts / 'ray/build/ray')).resolve()
    scenes = Path(os.environ.get('SCENES', parts / 'ray/scenes'))
    forms = sp.check_output([ray, '--forms'], text=True, timeout=15)
    (folder / 'forms.txt').write_text(forms)
    seed, name, site, catalog, expected, center = discover(body_tools(parts)[1], scenes, forms, folder, seeds)
    with (recording_display(folder, tmp) as (env, log, recorder), TemporaryDirectory() as private,
          (folder / 'checks.jsonl').open('x') as checks):
        trip = Trip(app, folder, tmp, checks)
        mask = control_launcher(private, ray, forms, 'directional')
        control = capture(trip, env, log, 'primary', mask, seed, name, site, expected)
        both = capture(trip, env, log, 'both', ray, seed, name, site, expected, catalog[name]['day'])
        compare_lights(trip, catalog, expected, center, both, control)
        # At 2.3 radii above the surface this crop is wholly inside the
        # primary's dark hemisphere and clear of the limb and HUD.
        with Image.open(folder / 'primary.png') as dark, Image.open(folder / 'both.png') as lit:
            w, h = lit.size
            half = h // 16
            box = (w // 2 - half, h // 2 - half, w // 2 + half, h // 2 + half)
            difference = ImageChops.subtract(lit.crop(box).convert('L'), dark.crop(box).convert('L'))
            stats = ImageStat.Stat(difference)
            trip.check('Measure new light and surface detail beyond the primary terminator',
                       dark.size == lit.size and stats.mean[0] > 2 and stats.stddev[0] > .5,
                       crop=box, gain=stats.mean[0], variation=stats.stddev[0])
        if recorder.poll() is not None:
            raise OSError('Display recording stopped early')

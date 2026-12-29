"""Measure a one-second regional ice boundary and rewind on 704/p2 at fixed exposure."""
import argparse
import json
import math
from pathlib import Path
import tempfile
import time

import numpy as np
from PIL import Image, ImageDraw

from region_flight import NOW, ROOT, SHEET, coarse_depth, coarse_map, matching, route
from runtime.deck import dot, local, pose
from runtime.exploration import Trip
from runtime.layers import column, matches_span, sphere
from runtime.program_capture import recording_display
from runtime.recovery import rendered

ICE = 'bodies.column-epoch-ice'
SUPPLY = 'bodies.column-ice-supply'


def boundary(trip):
    # Use the graph's orbital phase to locate the next transition.
    # Confirm the two adjacent integer timestamps before opening the globe.
    def trial(seconds):
        trip.send(f'clock set {seconds}')
        point = column(trip, 'p2', (80, 0))
        if point['seconds'] != seconds:
            raise ValueError('Clock did not reach the requested epoch')
        return point['fields'][ICE]

    start = trial(NOW)
    step = start['step']
    edge = NOW + ((step+1)/24 - start['yearFraction']) * start['yearSeconds']
    second = math.ceil(edge)
    before, after = trial(second-1), trial(second)
    trip.check('Bracket the next climate step with adjacent point readings',
               before['step'] == step and after['step'] == (step+1) % 24,
               initial=start, estimatedSeconds=edge, firstSecond=second, before=before, after=after)
    return second


def observe(trip, label, seconds, command, reference=None):
    sent = time.monotonic()
    trip.send(command)
    trip.ready()
    loaded = time.monotonic()
    trip.send('ray overlay navigation off\nray hud off')
    # Reapply the same inertial camera after each scene replacement. Keep
    # the probe at a fixed body longitude while the globe turns beneath it.
    if reference is None:
        view = route(sphere(rendered(trip), 'p2'))[1]
    else:
        view = [reference['camera'][k] for k in ('position', 'forward', 'up')]
    camera = pose(trip, *view)
    body = sphere(camera, 'p2')
    layer = body['sheet']
    longitude = local(body, [-x for x in view[1]])[1] if reference is None else reference['longitude']
    start = time.monotonic()
    point = column(trip, 'p2', (80, longitude))
    elapsed = time.monotonic() - start
    fields = point['fields']
    ice, supply, field = fields[ICE], fields[SUPPLY], fields[SHEET]
    probe = field['probe']
    equator = column(trip, 'p2', (0, longitude))['fields']
    gap = equator[SHEET]['probe']
    pixels = coarse_map(camera)
    sampled = coarse_depth(layer, pixels, 80, longitude)
    declination = math.degrees(math.asin(dot(body['axis'], body['lightTowardWorld'])))
    rate = layer['driftRadPerSec']
    trip.check(f'{label} holds the observer and matches the clock, light and wind',
               point['system'] == '704' and point['frame'] == 'p2'
               and point['seconds'] == camera['epochSeconds'] == seconds
               and camera['exposureMode'] == 'fixed' and camera['exposureStops'] == 0
               and (reference is None or matching(reference['camera'], camera, same_epoch=False))
               and matching(camera, rendered(trip))
               and body['lightStrength'] > 0 and body['picture']['status'] == 'loaded'
               and abs(declination-ice['solarDeclinationDeg']) < 1e-5
               and math.isclose(rate, 25/supply['referenceM'])
               and math.isclose(field['driftRadPerSec'], rate)
               and math.isclose(field['phaseRad'], math.remainder(seconds*rate, math.tau), abs_tol=1e-12)
               and math.isclose(layer['phaseRad'], field['phaseRad']),
               camera=camera, column=point, declinationDeg=declination,
               commandToReadyMs=1000*(loaded-sent), columnRoundTripMs=1000*elapsed)
    trip.check(f'{label} reads the loaded mask at 80°N and preserves the equatorial refusal',
               layer['status'] == 'loaded' and field['status'] == ice['status'] == 'available'
               and layer['rgbaSha256'] == field['rgbaSha256']
               and layer['precision'] == field['precision'] == 16
               and matches_span(layer, field) and layer['detail'] == dict(field['detail'], status='loaded')
               and math.isclose(layer['depth'], field['value'])
               and fields['bodies.column-ice-optics']['optics']['extinctionM2Kg'] == .25
               and field['regional'] == supply['regional'] and field['regional']['step'] == ice['step']
               and probe['supplyStatus'] == 'available' and math.isclose(sampled, probe['opticalDepth'], abs_tol=1e-8)
               and equator[SHEET] == dict(field, probe=gap)
               and gap['supplyStatus'] == equator[ICE]['status'] == 'unsupported' and gap['none']
               and gap['opticalDepth'] == gap['resolvedDepth'] == 0,
               probe=probe, sampledDepth=sampled, gap=gap)
    trip.capture(label)
    return dict(label=label, camera=camera, longitude=longitude, field=field, ice=ice, supply=supply)


def compare(folder, a, b):
    def frame(label):
        with Image.open(folder / (label+'.png')) as image:
            return np.asarray(image.convert('RGB'), dtype=np.int16)

    first, last = a['field'], b['field']
    start, end = a['camera'], b['camera']
    bodies = [sphere(c, 'p2') for c in (start, end)]
    x, y = a['label'], b['label']
    change = np.abs(frame(x)-frame(y))
    return dict(pair=[x,y], seconds=[start['epochSeconds'], end['epochSeconds']],
                steps=[a['ice']['step'], b['ice']['step']],
                sameMask=first['rgbaSha256'] == last['rgbaSha256'],
                sameDetail=first['detail'] == last['detail'],
                sameBase=bodies[0]['picture'] == bodies[1]['picture'],
                lightDirectionChange=math.dist(*(s['lightTowardWorld'] for s in bodies)),
                lightStrength=[s['lightStrength'] for s in bodies],
                turnDeg=math.remainder(bodies[1]['turnDeg']-bodies[0]['turnDeg'], 360),
                phaseAdvanceRad=math.remainder(last['phaseRad']-first['phaseRad'], math.tau),
                regionalKgM2=[r['supply']['value'] for r in (a,b)],
                localKgM2=[r['ice']['value'] for r in (a,b)],
                localDepth=[f['probe']['opticalDepth'] for f in (first,last)],
                meanAbsRgb=float(change.mean()), fractionOver16=float((change.max(axis=2) > 16).mean()))


def exercise(trip):
    trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
    edge = boundary(trip)
    trip.send(f'set exposure fixed 0\nclock set {edge-2}\nstate p2.level-ice-source regional\n'
              'state p2.level-east-wind 25 m/s\nstate p2.level-ice-extinction 0.25 m2/kg\nat p2')
    lead = observe(trip, 'lead', edge-2, 'go p2 globe')
    before = observe(trip, 'before', edge-1, f'clock set {edge-1}', lead)
    after = observe(trip, 'after', edge, f'clock set {edge}', lead)
    back = observe(trip, 'rewind', edge-1, f'clock set {edge-1}', lead)
    edit = observe(trip, 'pressure', edge-1, 'state p2.pressure 0.45 bar', lead)
    undo = observe(trip, 'undo', edge-1, 'undo', lead)

    # Report the size of the visible step without prescribing a blend or
    # a tolerance on image changes. Rewind must restore the physical inputs.
    pairs = [(lead,before), (before,after), (after,back), (before,back), (back,edit), (edit,undo), (before,undo)]
    results = [compare(trip.folder, a, b) for a, b in pairs]
    (trip.folder / 'changes.json').write_text(json.dumps(results, indent=2, allow_nan=False)+'\n')
    for row in results:
        print(json.dumps(row))
    rate = lead['field']['driftRadPerSec']
    trip.check('Advance the wind by one second within the step and across it in both directions',
               lead['supply'] == before['supply'] and results[0]['sameMask']
               and after['ice']['step'] == (before['ice']['step']+1) % 24
               and all(math.isclose(row['phaseAdvanceRad'], sign*rate, abs_tol=1e-12)
                       for row, sign in zip(results[:3], (1,1,-1), strict=True)), changes=results[:3])
    trip.check('Change the pressure source and restore the original readings on rewind and undo',
               edit['ice']['pressurePa'] != before['ice']['pressurePa']
               and edit['supply']['value'] != before['supply']['value'] and not results[4]['sameMask']
               and all(all(row[key] == before[key] for key in ('field', 'ice', 'supply'))
                       and sphere(row['camera'], 'p2') == sphere(before['camera'], 'p2')
                       for row in (back, undo)), changes=results[3:])

    w, h = lead['camera']['pixels']
    sheet = Image.new('RGB', (3*w, 2*(h+32)), '#101921')
    draw = ImageDraw.Draw(sheet)
    for index, row in enumerate((lead, before, after, back, edit, undo)):
        x, y = index%3*w, index//3*(h+32)
        label = row['label']
        title = f"{label.capitalize()}   /   {row['camera']['epochSeconds']} s   /   step {row['ice']['step']+1}/24"
        draw.text((x+12,y+6), title, font_size=16)
        with Image.open(trip.folder / (label+'.png')) as image:
            sheet.paste(image, (x,y+32))
    sheet.save(trip.folder / 'comparison.png')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--launcher', type=Path, default=ROOT / 'splat')
    parser.add_argument('--output', type=Path, help='Create a fresh evidence directory')
    args = parser.parse_args()
    folder = (args.output or ROOT / 'output' / time.strftime('step-%Y%m%d-%H%M%S')).resolve()
    folder.mkdir(mode=0o700, parents=True)
    print(folder, flush=True)
    with (tempfile.TemporaryDirectory() as tmp, recording_display(folder, tmp) as (env, log, _),
          (folder / 'checks.jsonl').open('x') as checks):
        env.update(RAY_LOG_FRAMES='1', PYTHONDONTWRITEBYTECODE='1')
        trip = Trip(args.launcher.absolute(), folder, tmp, checks)
        with trip.session(env, log, 'step', '--browse', '--no-session', gui=True, seed=704):
            exercise(trip)


if __name__ == '__main__':
    main()

"""Record paired views of 704/p2 from above the north pole to 80°N at epoch zero."""
import argparse
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import numpy as np
from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime.deck import local, pose
from runtime.exploration import Trip
from runtime.layers import column, sphere, timings, compare as check_layer
from runtime.program_capture import recording_display
from runtime.recovery import rendered

SHEET = 'bodies.column-ice-sheet'


def route(body):
    # Face down, with the subsolar meridian below the pole in both views.
    pole = np.array(body['axis'])
    sun = np.array(body['lightTowardWorld'])
    south = sun - pole * (pole @ sun)
    south /= np.linalg.norm(south)
    angle = math.radians(10)
    radial = pole * math.cos(angle) + south * math.sin(angle)
    north = pole * math.sin(angle) - south * math.cos(angle)

    def point(direction, distance, up):
        return body['center'] + direction * distance * body['radius'], -direction, up

    return point(pole, 1.66, -south), point(radial, 1.30, north)


def matching(a, b):
    return (math.dist(a['position'], b['position']) < .01
            and math.dist(a['forward'], b['forward']) < 1e-6
            and math.dist(a['up'], b['up']) < 1e-6
            and all(a[k] == b[k] for k in ('epochSeconds', 'pixels', 'spectralMapping',
                                            'focalLengthMm', 'exposureMode', 'exposureStops')))


def flight(trip, env, log, name, extinction):
    settings = Path(trip.tmp) / name
    settings.mkdir()
    private = dict(env, SPLATIVERSE_SETTINGS=str(settings))
    with trip.session(private, log, name, '--browse', '--no-session', gui=True, seed=704):
        trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
        trip.send('set exposure fixed 0\nclock set 0\n'
                  'state p2.level-ice-latitude 80 degree\n'
                  'state p2.level-east-wind 25 m/s\n'
                  f'state p2.level-ice-extinction {extinction} m2/kg\n'
                  'at p2\ngo p2 globe')
        trip.ready()
        trip.send('ray overlay navigation off\nray hud off')
        time.sleep(.5)
        body = sphere(rendered(trip), 'p2')
        start, end = route(body)
        longitude = local(body, -end[1])[1]
        sample = column(trip, 'p2', (80, longitude))
        fact = sample['fields'][SHEET]
        trial = sample['fields']['bodies.column-epoch-ice']
        layer = body.get('sheet')
        if extinction:
            margins = [column(trip, 'p2', (lat, longitude))['fields'][SHEET] for lat in (70, 88)]
            trip.check('At 70°N and 88°N the same mask has zero optical depth',
                       all(f.get('rgbaSha256') == fact.get('rgbaSha256')
                           and f.get('probe', {}).get('opticalDepth') == 0 for f in margins),
                       margins=margins)
            ok = (layer is not None and layer['status'] == 'loaded'
                  and fact['band'] == dict(latitudeDeg=80, step=trial['step'], iceKgM2=trial['value'])
                  and layer['rgbaSha256'] == fact['rgbaSha256']
                  and layer.get('detail') == (dict(fact['detail'], status='loaded') if 'detail' in fact else None)
                  and math.isclose(layer['depth'], fact['value']) and layer['depth'] > 0
                  and math.isclose(layer['radiusRatio'], fact['radiusRatio'])
                  and layer.get('thicknessRatio') == fact.get('thicknessRatio')
                  and layer['phaseRad'] == fact['phaseRad'] == 0
                  and math.isclose(layer['driftRadPerSec'], fact['driftRadPerSec']) and layer['driftRadPerSec'] > 0)
        else:
            ok = layer is None and fact['value'] == 0
        trip.check(f'{name} matches the stated column and light',
                   ok and fact['status'] == 'available' and sample['system'] == '704'
                   and trial['status'] == 'available' and trial['value'] > 0
                   and sample['frame'] == 'p2' and sample['seconds'] == 0
                   and body['picture']['status'] == 'loaded'
                   and float(-start[1] @ body['lightTowardWorld']) > 0, column=sample, body=body)
        first = pose(trip, *start)
        with trip.film('ice-' + name):
            trip.capture(name + '-pole')
            last = pose(trip, *end, duration=5)
            trip.capture(name + '-sunward')
        trip.check(f'{name} holds the same resource and epoch during the orbit',
                   all(sphere(c, 'p2') == body and c['sceneSerial'] == first['sceneSerial']
                       and c['epochSeconds'] == 0 and c['exposureMode'] == 'fixed'
                       and c['exposureStops'] == 0 and math.dist(c['forward'], p[1]) < 1e-6
                       for c, p in ((first, start), (last, end))), first=first, last=last)

        if extinction:
            trip.send('clock set 12957624')
            trip.ready()
            _, later = check_layer(trip, 'p2', 'opposite')
            trip.send('clock set 0')
            trip.ready()
            _, back = check_layer(trip, 'p2', 'restored')
            trip.check('Rebuild the season on a paused time change and restore it on rewind',
                       later['band']['step'] == 21 and 0 < later['value'] < fact['value']
                       and back['band'] == fact['band'] and back['value'] == fact['value']
                       and back['rgbaSha256'] == fact['rgbaSha256'])

    video, = trip.folder.glob('ice-' + name + '-*.mp4')
    subprocess.run([trip.app, 'review', video, '--verify', '--frames', '3'], check=True, env=private)
    views = timings(trip, name)
    moving = [v for v in views if v['navigation'] == 'journey']
    trip.check(f'{name} records the lead-in, orbital approach and pause',
               matching(views[0], first) and matching(views[-1], last) and len(moving) > 20
               and all(v['epochSeconds'] == 0 and v['sceneSerial'] == first['sceneSerial']
                       and v['exposureMode'] == 'fixed' and v['exposureStops'] == 0
                       and v['focalLengthMm'] == first['focalLengthMm'] for v in views),
               movingFrames=len(moving))
    return first, last, moving


def track(rows, body):
    # The two encoders can see different source frames. Interpolate each
    # moving segment at common journey progress, in units of the host radius.
    progress = [row['progress'] for row in rows]
    if progress[0] > .05 or progress[-1] < .95 or min(np.diff(progress)) < 0:
        raise ValueError('Incomplete journey progress in the camera log')
    position = (np.array([v['position'] for v in rows]) - body['center']) / body['radius']
    vectors = np.hstack((position, [v['forward'] for v in rows], [v['up'] for v in rows]))
    return np.array([np.interp(np.linspace(.05, .95, 91), progress, axis) for axis in vectors.T])


def compare(trip, clear, band):
    body = sphere(band[0], 'p2')
    base = dict(body)
    layer = base.pop('sheet')
    residual = abs(track(clear[2], body) - track(band[2], body))
    trip.check('Match the base map, illumination, held poses and moving cameras',
               base == sphere(clear[0], 'p2') and matching(clear[0], band[0]) and matching(clear[1], band[1])
               and float(residual.max()) < .002, maxPositionErrorRadii=float(residual[:3].max()),
               maxAxisComponentError=float(residual[3:].max()))

    w, h = band[0]['pixels']
    sheet = Image.new('RGB', (3*w, 2*(h+32)), '#101921')
    draw = ImageDraw.Draw(sheet)
    for i, view in enumerate(('pole', 'sunward')):
        a, b = [Image.open(trip.folder / f'{arm}-{view}.png').convert('RGB') for arm in ('clear', 'band')]
        diff = ImageChops.difference(a, b)
        for j, (label, image) in enumerate((('0 m²/kg', a), ('2 m²/kg', b), ('Absolute RGB difference', diff))):
            x, y = j*w, i*(h+32)
            draw.text((x+12, y+6), f'{view.capitalize()}   /   {label}', font_size=16)
            sheet.paste(image, (x, y+32))
        if i == 0:
            polar = np.asarray(diff)
    sheet.save(trip.folder / 'comparison.png')

    # Project the thin centre surface into the pole-on screenshot. Sample
    # only the sunward half and omit margins near either cell edge.
    focal = .5*w / math.tan(.5*math.radians(band[0]['horizontalFovDeg']))
    distance = math.dist(band[0]['position'], body['center']) / (body['radius'] * layer['radiusRatio'])
    y, x = np.ogrid[:h, :w]
    r = np.hypot(x+.5-w/2, y+.5-h/2)

    def radius(latitude):
        theta = math.radians(90-latitude)
        return focal*math.sin(theta)/(distance-math.cos(theta))

    def mean(south, north):
        return float(polar[(y >= h/2) & (r >= radius(north)) & (r <= radius(south))].mean())

    inside, outside = mean(76, 84), mean(69, 72)
    trip.check('Measure visible contrast over the band against lower latitudes',
               inside > 2 and inside > 5*outside, meanAbsRgb76to84=inside, meanAbsRgb69to72=outside)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--launcher', type=Path, default=ROOT / 'splat')
    parser.add_argument('--output', type=Path, help='Create a fresh evidence directory')
    args = parser.parse_args()
    folder = (args.output or ROOT / 'output' / time.strftime('zonal-%Y%m%d-%H%M%S')).resolve()
    folder.mkdir(mode=0o700, parents=True)
    print(folder, flush=True)
    with (tempfile.TemporaryDirectory() as tmp, recording_display(folder, tmp) as (env, log, _),
          (folder / 'checks.jsonl').open('x') as checks):
        env.update(RAY_LOG_FRAMES='1', PYTHONDONTWRITEBYTECODE='1')
        trip = Trip(args.launcher.absolute(), folder, tmp, checks)
        clear = flight(trip, env, log, 'clear', 0)
        band = flight(trip, env, log, 'band', 2)
        compare(trip, clear, band)


if __name__ == '__main__':
    main()

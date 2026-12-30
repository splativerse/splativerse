"""Record 704/p2 with zero extinction, the 80°N band and regional ice."""
import argparse
import hashlib
import math
from pathlib import Path
import re
import subprocess
import tempfile
import time

import numpy as np
from PIL import Image, ImageChops, ImageDraw

from zonal_flight import ROOT, SHEET, matching, route, track_error
from regional_ice import NOW, LATER
from runtime.deck import local, pose, shadow
from runtime.exploration import Trip
from runtime.layers import column, matches_span, sphere, timings
from runtime.program_capture import recording_display
from runtime.recovery import rendered
from runtime.shear import difference


def coarse_map(camera):
    """Read the actual scene picture and verify Ray decoded the same pixels."""
    scene = Path(camera['scene'])
    text = scene.read_text()
    path, = re.findall(r'\(sheet "([^"]+)"', text)
    layer = sphere(camera, 'p2')['sheet']
    if ('(precision 16)' in text) != (layer.get('precision') == 16):
        raise ValueError('The scene and Ray disagree on sheet precision')
    with Image.open(scene.parent / path) as image:
        rgba = image.convert('RGBA')
    if hashlib.sha256(rgba.tobytes()).hexdigest() != layer['rgbaSha256']:
        raise ValueError('The scene mask differs from the loaded sheet')
    if layer.get('precision') == 16:
        # The PNG still has eight bits per channel. Combine high and low
        # bytes before interpolation, without a luminance conversion.
        red, green, blue, alpha = np.asarray(rgba).transpose(2, 0, 1)
        if not np.array_equal(red, blue) or not np.all(alpha == 255):
            raise ValueError('Unexpected channel layout for the regional mask')
        return Image.fromarray(256*red.astype(np.uint16) + green)
    return rgba.convert('L')


def coarse_depth(layer, pixels, latitude, longitude):
    # Longitude wraps. The last half pixel at each pole stays constant.
    w, h = pixels.size
    x = (.5 + (math.radians(longitude)-layer['phaseRad'])/math.tau)*w - .5
    y = (.5 - latitude/180)*h - .5
    i, j = math.floor(x), math.floor(y)
    maximum = 65535 if layer.get('precision') == 16 else 255
    return layer['depth']/maximum * sum(
        pixels.getpixel((a % w, min(h-1, max(0, b)))) * (1-abs(a-x)) * (1-abs(b-y))
        for a in (i, i+1) for b in (j, j+1))


def inspect(trip, name, camera, seconds, longitude, *, speed=25):
    body = sphere(camera, 'p2')
    point = column(trip, 'p2', (80, longitude))
    fields = point['fields']
    fact, ice = fields[SHEET], fields['bodies.column-epoch-ice']
    extinction = 0 if name == 'clear' else .25
    trip.check(f'{name} reads the stated extinction at {seconds} s',
               point['system'] == '704' and point['frame'] == 'p2'
               and point['seconds'] == camera['epochSeconds'] == seconds
               and fields['bodies.column-ice-optics']['optics']['extinctionM2Kg'] == extinction
               and ice['status'] == fact['status'] == 'available' and ice['value'] > 0
               and body['picture']['status'] == 'loaded', column=point, camera=camera)
    if not extinction:
        trip.check('Transparent supply leaves only the base globe', fact['value'] == 0 and 'sheet' not in body)
        return

    layer = body['sheet']
    pixels = coarse_map(camera)
    probe = fact['probe']
    expected = coarse_depth(layer, pixels, 80, longitude)
    radius = body['radius'] * camera['metresPerUnit']
    trip.check(f'{name} matches Ray and the sampled mask at {seconds} s',
               layer['status'] == 'loaded' and layer['rgbaSha256'] == fact['rgbaSha256']
               and layer.get('precision') == fact.get('precision') == (16 if name == 'regional' else None)
               and pixels.size == (layer['width'], layer['height']) == (fact['width'], fact['height'])
               and layer['detail'] == dict(fact['detail'], status='loaded') and matches_span(layer, fact)
               and math.isclose(layer['depth'], fact['value']) and fact['value'] > 0
               and math.isclose(layer['driftRadPerSec'], fact['driftRadPerSec'])
               and math.isclose(radius * fact['driftRadPerSec'], speed, rel_tol=1e-5)
               and math.isclose(fact['phaseRad'], math.remainder(seconds*fact['driftRadPerSec'], math.tau))
               and math.isclose(layer['phaseRad'], fact['phaseRad'])
               and math.isclose(probe['latitudeDeg'], 80) and math.isclose(probe['longitudeDeg'], longitude)
               and math.isclose(probe['opticalDepth'], expected, abs_tol=1e-8),
               probe=probe, sampledDepth=expected)
    if name == 'band':
        trip.check('The selected band uses the 80°N ice trial',
                   fact['band'] == dict(latitudeDeg=80, step=ice['step'], iceKgM2=ice['value'])
                   and 'regional' not in fact)
        return

    region = fact['regional']
    trip.check('The regional layer uses a uniform slab and a supported northern source',
               pixels.size == (1024, 512) and 'band' not in fact and 'fractions' not in layer
               and 'upperPhaseRad' not in layer and probe['supplyStatus'] == 'available'
               and region['step'] == ice['step'] and 0 < region['available'] < 19
               and 0 < region['areaFraction'] < 1
               and math.isclose(region['centroidM'], (layer['radiusRatio']-1)*radius, rel_tol=1e-5),
               regional=region)
    return fact, pixels


def measure_shadow(trip, camera, pixels):
    # Pick a sunlit 60°N point by coarse slant depth before seeing any
    # ground pixels. Aim for a measurable shadow away from saturation.
    body = sphere(camera, 'p2')
    layer = body['sheet']
    axis = np.array(body['axis'])
    sun = np.array(body['lightTowardWorld'])
    south = -route(body)[0][2]
    east = np.cross(axis, south)

    def normal_at(angle):
        return math.sin(math.radians(60))*axis + .5*(math.cos(angle)*south + math.sin(angle)*east)

    def error(normal):
        return abs(coarse_depth(layer, pixels, *local(body, normal))/(normal @ sun) - .5)

    normal = min(map(normal_at, np.radians(range(-45, 46))), key=error)
    direction = local(body, normal)
    probe = column(trip, 'p2', direction)['fields'][SHEET]['probe']
    expected = coarse_depth(layer, pixels, *direction)
    inner = layer['radiusRatio'] - layer['thicknessRatio']/2
    eye = body['center'] + normal * body['radius'] * (1+inner)/2
    below = pose(trip, eye, -normal, axis - normal*(axis @ normal))
    trip.check('Look down from below a resolved regional column',
               inner > 1 and sphere(below, 'p2') == body and expected > 0
               and probe['supplyStatus'] == 'available'
               and math.isclose(expected, probe['opticalDepth'], abs_tol=1e-8),
               probe=probe, sampledDepth=expected, camera=below)
    trip.capture('p2-below')
    shadow(trip, 'p2', body, normal, below)


def replay(trip, start, initial, longitude, *, speed=25, initial_label='regional-sunward'):
    tropics = column(trip, 'p2', (0, longitude))['fields']
    outside = tropics[SHEET]
    probe = outside['probe']
    trip.check('The equatorial gap retains the unsupported supply reason',
               outside == dict(initial, probe=probe) and probe['opticalDepth'] == 0
               and probe['supplyStatus'] == tropics['bodies.column-epoch-ice']['status'] == 'unsupported'
               and bool(probe['none']), probe=probe)

    def visit(seconds, label):
        trip.send(f'clock set {seconds}')
        trip.ready()
        trip.send('ray overlay navigation off\nray hud off')
        end = route(sphere(rendered(trip), 'p2'))[1]
        camera = pose(trip, *end)
        fact, pixels = inspect(trip, 'regional', camera, seconds, longitude, speed=speed)
        trip.capture(label)
        return camera, fact, pixels

    _, later, _ = visit(LATER, 'opposite')
    back, restored, pixels = visit(NOW, 'restored')
    residual = difference(trip.folder, initial_label, 'restored')
    trip.check('Change seasons and restore the field, phase, probe and held view on rewind',
               initial['regional']['step'] != later['regional']['step']
               and initial['rgbaSha256'] != later['rgbaSha256'] and initial['phaseRad'] != later['phaseRad']
               and later.get('ascentWind') == initial.get('ascentWind')
               and later['driftRadPerSec'] == initial['driftRadPerSec'] and restored == initial
               and matching(start, back) and sphere(start, 'p2') == sphere(back, 'p2') and residual < 1,
               meanAbsRgb=residual)
    measure_shadow(trip, back, pixels)


def flight(trip, env, log, name):
    settings = Path(trip.tmp) / name
    settings.mkdir()
    private = dict(env, SPLATIVERSE_SETTINGS=str(settings))
    source = 'latitude 80 degree' if name == 'band' else 'source regional'
    extinction = 0 if name == 'clear' else .25
    with trip.session(private, log, name, '--browse', '--no-session', gui=True, seed=704):
        trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
        trip.send(f'set exposure fixed 0\nclock set {NOW}\nstate p2.level-ice-{source}\n'
                  'state p2.level-east-wind 25 m/s\n'
                  f'state p2.level-ice-extinction {extinction} m2/kg\nat p2\ngo p2 globe')
        trip.ready()
        trip.send('ray overlay navigation off\nray hud off')
        body = sphere(rendered(trip), 'p2')
        start, end = route(body)
        longitude = local(body, -end[1])[1]
        first = pose(trip, *start)
        with trip.film('ice-' + name):
            trip.capture(name + '-pole')
            last = pose(trip, *end, duration=5)
            trip.capture(name + '-sunward')
        result = inspect(trip, name, last, NOW, longitude)
        if name == 'regional':
            replay(trip, last, result[0], longitude)

    video, = trip.folder.glob('ice-' + name + '-*.mp4')
    subprocess.run([trip.app, 'review', video, '--verify', '--frames', '3'], check=True, env=private)
    views = timings(trip, name)
    moving = [v for v in views if v['navigation'] == 'journey']
    trip.check(f'{name} records the lead-in, polar approach and pause at fixed exposure',
               matching(views[0], first) and matching(views[-1], last) and len(moving) > 20
               and sphere(first, 'p2') == sphere(last, 'p2') == body
               and all(v['epochSeconds'] == NOW and v['sceneSerial'] == first['sceneSerial']
                       and v['exposureMode'] == 'fixed' and v['exposureStops'] == 0
                       and v['focalLengthMm'] == first['focalLengthMm'] for v in views),
               movingFrames=len(moving))
    return first, last, track_error(moving, body)


def compare(trip, flights):
    first, last, clear_error = flights['clear']
    for name in ('band', 'regional'):
        a, b, other_error = flights[name]
        body = dict(sphere(a, 'p2'))
        body.pop('sheet')
        error = float(np.maximum(clear_error, other_error).max())
        trip.check(f'{name} matches the clear map, light, held poses and camera path',
                   body == sphere(first, 'p2') and matching(a, first) and matching(b, last)
                   and error < 1e-6, maxComponentError=error)

    w, h = first['pixels']
    sheet = Image.new('RGB', (3*w, 2*(h+32)), '#101921')
    draw = ImageDraw.Draw(sheet)
    for i, view in enumerate(('pole', 'sunward')):
        for j, name in enumerate(flights):
            with Image.open(trip.folder / f'{name}-{view}.png') as image:
                x, y = j*w, i*(h+32)
                draw.text((x+12, y+6), f'{view.capitalize()}   /   {name}', font_size=16)
                sheet.paste(image, (x, y+32))
    sheet.save(trip.folder / 'comparison.png')

    # Project the sunward half of two annuli onto the polar camera.
    body = sphere(first, 'p2')
    focal = .5*w / math.tan(.5*math.radians(first['horizontalFovDeg']))
    distance = math.dist(first['position'], body['center']) / body['radius']
    y, x = np.ogrid[:h, :w]
    r = np.hypot(x+.5-w/2, y+.5-h/2)

    def radius(latitude):
        theta = math.radians(90-latitude)
        return focal*math.sin(theta)/(distance-math.cos(theta))

    def contrast(name, south, north):
        with Image.open(trip.folder / 'clear-pole.png') as a, Image.open(trip.folder / f'{name}-pole.png') as b:
            diff = np.asarray(ImageChops.difference(a.convert('RGB'), b.convert('RGB')))
        return float(diff[(y >= h/2) & (r >= radius(north)) & (r <= radius(south))].mean())

    inside, outside = contrast('band', 76, 84), contrast('band', 69, 72)
    regional = contrast('regional', 69, 72)
    trip.check('Only regional ice changes the view near 70°N while the band changes 80°N',
               inside > 1 and outside < .5 and regional > 1,
               band76to84=inside, band69to72=outside, regional69to72=regional)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--launcher', type=Path, default=ROOT / 'splat')
    parser.add_argument('--output', type=Path, help='Create a fresh evidence directory')
    parser.add_argument('--regional-only', action='store_true',
                        help='Run the regional flight, rewind and shadow without the paired orbital controls')
    args = parser.parse_args()
    folder = (args.output or ROOT / 'output' / time.strftime('regional-%Y%m%d-%H%M%S')).resolve()
    folder.mkdir(mode=0o700, parents=True)
    print(folder, flush=True)
    with (tempfile.TemporaryDirectory() as tmp, recording_display(folder, tmp) as (env, log, _),
          (folder / 'checks.jsonl').open('x') as checks):
        env.update(RAY_LOG_FRAMES='1', PYTHONDONTWRITEBYTECODE='1')
        trip = Trip(args.launcher.absolute(), folder, tmp, checks)
        if args.regional_only:
            flight(trip, env, log, 'regional')
        else:
            compare(trip, {name: flight(trip, env, log, name) for name in ('clear', 'band', 'regional')})


if __name__ == '__main__':
    main()

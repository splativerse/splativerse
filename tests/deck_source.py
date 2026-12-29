"""Compare source opacity with the recorded upper underside of each supplied deck.

From the application checkout run
python3 tests/deck_source.py DECK --curvature 0 .08

This diagnostic builds a temporary C++20 tile reader from sibling sources.
Hold the coarse envelope at the observer's probe throughout the patch. Integrate
the uncompressed bilinear tile through the logged pressure quarters, omitting
lighting, texture filtering beyond bilinear, compression and display mapping.
The thin control concentrates all depth at the profile's mean altitude.
Curvature is hypothetical. The depth-weighted mean horizontal displacement
is zero, but both vertical and slanted optical depths can change.
Each JSON line compares a source calculation against the same recorded PNG.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

from deck_columns import PATCHES, measure, project, vertical_detail
from deck_contrast import registration
from runtime.deck import DECKS
from runtime.layers import matches_span


def read_tile(reader, seed, world, detail):
    raw = subprocess.check_output([reader, str(seed), world])
    pixels = np.frombuffer(raw, np.uint8).reshape(detail['height'], detail['width'])
    rgba = np.repeat(pixels[..., None], 4, axis=2)
    rgba[..., 3] = 255
    if hashlib.sha256(rgba).hexdigest() != detail['rgbaSha256']:
        raise ValueError(f'{world} regenerated tile differs from the recording')
    return pixels / 255.


def rays(camera):
    # Project a pixel coordinate ramp with exactly the same rectification as
    # the image. The ray through each fractional column starts at the eye.
    top, bottom = PATCHES['upper']
    col = project(np.broadcast_to(np.arange(800.), (600, 800)), camera, top, bottom)
    row = np.arange(top, bottom)[:, None]
    fx = 400 / np.tan(np.deg2rad(camera['horizontalFovDeg'] / 2))
    fy = 300 / np.tan(np.deg2rad(camera['verticalFovDeg'] / 2))
    up, forward = np.array(camera['up']), np.array(camera['forward'])
    right = np.cross(forward, up)
    d = forward + ((col-399.5)/fx)[..., None]*right - ((row-299.5)/fy)[..., None]*up
    eye = np.subtract(camera['position'], camera['bodyCenter']) / camera['bodyRadius']
    return eye, d / np.linalg.norm(d, axis=-1, keepdims=True)


def bend(sheet, height, k):
    # The four exact averages of 4z(1-z) over equal height bins.
    mean = np.dot(sheet['fractions'], [5, 11, 11, 5])/12
    pitch = sheet['detail']['repeats']/(2*np.pi)*sheet['thicknessRatio']/sheet['radiusRatio']
    return k*pitch*(4*height*(1-height) - mean)


def radii(sheet, detail):
    """Quarter interfaces for one or more unfiltered, nonpolar columns."""
    width = sheet['thicknessRatio']
    centre = np.dot(sheet['fractions'], [.125, .375, .625, .875])
    inset = sheet.get('taper', 0.)*(1-detail)
    lo = sheet['radiusRatio'] + width*(centre*inset-.5)
    return lo[..., None] + (width*(1-inset))[..., None]*(np.arange(5)/4)


def sunlight(body, tile, shadow, normal, k):
    """Reconstruct the eight recorded light samples, including their varying coarse depth."""
    sheet = body['sheet']
    width, radius = sheet['thicknessRatio'], sheet['radiusRatio']
    mu = np.dot(normal, body['lightTowardWorld'])
    if not 0 < mu <= 1 or len(shadow['probes']) != 8:
        raise ValueError('Expected eight probes on a sunlit surface')
    cuts = np.sqrt((radius + width*(np.arange(5)/4-.5))**2 - 1 + mu*mu) - mu
    edges = np.linspace(cuts[0], cuts[-1], 9)
    t = (edges[1:] + edges[:-1])/2
    z = .5 + (np.sqrt(1 + 2*t*mu + t*t) - radius)/width

    def values(key):
        return np.array([p[key] for p in shadow['probes']])

    repeats = sheet['detail']['repeats']
    u = (.5 + values('longitudeDeg')/360)*repeats
    v = (.25 - values('latitudeDeg')/360)*repeats

    def detail(shift):
        indices = [v*tile.shape[0]-.5, (u+shift)*tile.shape[1]-.5]
        return map_coordinates(tile, indices, order=1, mode='grid-wrap')

    def depth(shift):
        return 2*values('opticalDepth')*detail(shift)

    if np.any(np.cos(np.deg2rad(values('latitudeDeg'))) < .1):
        raise ValueError('This diagnostic excludes the polar detail fade')
    bounds = radii(sheet, detail(0))
    if 'taper' in sheet:
        if k:
            raise ValueError('Compare taper and horizontal bending separately')
        if not (np.allclose(bounds[:, 0], values('baseRadiusRatio'), atol=1e-11, rtol=0)
                and np.allclose(bounds[:, -1], values('topRadiusRatio'), atol=1e-11, rtol=0)
                and np.allclose(sheet['taper']*(1-detail(0)), values('insetFraction'), atol=1e-9)):
            raise ValueError('Regenerated light path has different local support')
    local = np.sqrt(bounds**2 - 1 + mu*mu) - mu
    spans = np.maximum(0, np.minimum(edges[1:, None], local[:, 1:])
                       - np.maximum(edges[:-1, None], local[:, :-1]))
    weights = (4/(bounds[:, -1]-bounds[:, 0]))*(spans @ sheet['fractions'])

    if (not np.allclose(depth(0), values('resolvedDepth'), atol=1.e-6)
            or not np.isclose(np.exp(-weights @ depth(0)), shadow['expected'], atol=1.e-6)):
        raise ValueError('Regenerated light path disagrees with the recorded provider')
    return np.exp(-weights @ depth(bend(sheet, z, k)))


def source(body, camera, tile, probe, steps, curvatures):
    sheet = body['sheet']
    fractions = np.array(sheet['fractions'])
    width, radius = sheet['thicknessRatio'], sheet['radiusRatio']
    repeats = sheet['detail']['repeats']
    eye, direction = rays(camera)
    mu = direction @ eye
    bottom = radius - width/2
    if not (1 < np.linalg.norm(eye) < bottom and np.all(mu > 0)):
        raise ValueError('Expected outward rays below the ice and above the sphere')

    # Same body frame as runtime.deck.local and the directional probes.
    x, y, z = pole = np.array(body['axis'])
    zero = [0, 0, -1] if y < -1+1e-12 else [-x*z/(1+y), -z, 1-z*z/(1+y)]
    east = np.cross(pole, zero)

    def sample(point, shift=0):
        latitude = np.arcsin((point @ pole) / np.linalg.norm(point, axis=-1))
        if np.any(np.cos(latitude) < .1):
            raise ValueError('This diagnostic excludes the polar detail fade')
        longitude = np.arctan2(point @ east, point @ zero) - np.deg2rad(body['turnDeg'])
        u = (.5 + longitude/(2*np.pi))*repeats + shift
        v = (.25 - latitude/(2*np.pi))*repeats
        pixels = [v*tile.shape[0] - .5, u*tile.shape[1] - .5]
        return 2*probe['opticalDepth']*map_coordinates(tile, pixels, order=1, mode='grid-wrap')

    if not np.isclose(sample(eye[None, :])[0], probe['resolvedDepth'], atol=1e-6):
        raise ValueError('Regenerated depth disagrees with the unbent observer probe')

    def distance(r):
        return np.sqrt(mu*mu + r*r - eye@eye) - mu

    mean_radius = bottom + width * (fractions @ ((np.arange(4)+.5)/4))
    t = distance(mean_radius)
    # Slant factor at the single intersection is 1 / dot(unit normal, ray).
    tau = sample(eye + t[..., None]*direction) * mean_radius/(mu+t)
    yield 'thin', None, -np.expm1(-tau)

    cuts = [distance(bottom + width*i/4) for i in range(5)]
    for k in curvatures:
        tau = np.zeros_like(mu)
        for a, b, share in zip(cuts[:-1], cuts[1:], fractions, strict=True):
            delta = (b-a)/steps
            for i in range(steps):
                point = eye + (a + delta*(i+.5))[..., None]*direction
                height = (np.linalg.norm(point, axis=-1) - bottom)/width
                shift = bend(sheet, height, k)
                depth = sample(point, shift)
                if sheet.get('taper', 0):
                    # The compressed quarter can sit across a full-profile
                    # boundary. Clip all four to this ray interval.
                    bounds = radii(sheet, depth/(2*probe['opticalDepth']))
                    edges = np.sqrt(mu[..., None]**2 + bounds**2 - eye@eye) - mu[..., None]
                    start = (a + delta*i)[..., None]
                    spans = np.maximum(0, np.minimum(start + delta[..., None], edges[..., 1:])
                                       - np.maximum(start, edges[..., :-1]))
                    tau += 4*depth*(spans @ fractions)/(bounds[..., -1]-bounds[..., 0])
                else:
                    tau += 4*share*delta/width*depth
        yield 'profile', k, -np.expm1(-tau)


def horizontal(patch):
    # Use the same band pass and interior as the column excess measurement.
    return vertical_detail(patch)[:, 36:-36].ravel()


def compare(args, reader, seed, world):
    poses = registration(args.deck, world, frames={})
    camera, body = poses['underside'], poses['sphere']
    sheet = body['sheet']
    with (args.deck/'checks.jsonl').open() as log:
        checks = list(map(json.loads, log))
        field, = (r['column']['fields']['bodies.column-ice-sheet'] for r in checks
                  if 'column' in r and r['column']['frame'] == world)
        shadow, = (r for r in checks if 'probes' in r and r['camera']['body'] == world)
        below, = (r['below'] for r in checks if 'below' in r and r['below']['body'] == world)
    if ('fractions' not in sheet or not matches_span(sheet, field) or 'upperPhaseRad' in sheet
            or not np.isclose(sum(sheet['fractions']), 1) or min(sheet['fractions']) < 0
            or sheet.get('taper') != field.get('taper')
            or sheet['phaseRad'] != 0 or field['phaseRad'] != 0
            or sheet['detail'] != dict(field['detail'], status='loaded')
            or sheet['rgbaSha256'] != field['rgbaSha256']
            or camera['bodyCenter'] != body['center'] or camera['bodyRadius'] != body['radius']):
        raise ValueError(f'{world} requires a matching single-phase profile and camera')
    tile = read_tile(reader, seed, world, sheet['detail'])
    with Image.open(args.deck/f'{world}-underside.png') as image:
        if image.size != (800, 600):
            raise ValueError('Expected an 800 by 600 capture')
        luma = np.asarray(image.convert('RGB'), float) @ [.2126, .7152, .0722]
    patch = project(luma, camera, *PATCHES['upper'])
    observed = horizontal(patch)
    actual, _, _, png_peak, png_shift = measure(patch)[0]
    for kind, k, opacity in source(body, camera, tile, field['probe'], args.steps, args.curvature):
        sent = None if k is None else sunlight(body, tile, shadow, -np.array(below['forward']), k)
        predicted = horizontal(opacity)
        excess, _, _, peak, shift = measure(opacity)[0]
        corr = np.corrcoef(observed, predicted)[0, 1] if observed.std() and predicted.std() else None
        print(json.dumps(dict(seed=seed, body=world, patch='upper', model=kind, curvature=k, taper=sheet.get("taper"),
                              stepsPerQuarter=args.steps if k is not None else None,
                              coarseDepth=field['probe']['opticalDepth'], pngExcess=actual,
                              predictedTransmission=sent, recordedTransmission=shadow['measured'],
                              pngPeak=png_peak, pngShiftPx=png_shift, opacityExcess=excess,
                              opacityPeak=peak, opacityShiftPx=shift, correlation=corr), allow_nan=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('deck', type=Path)
    parser.add_argument('--steps', type=int, default=16, help='midpoints per pressure quarter')
    parser.add_argument('--curvature', type=float, nargs='+', default=[0.])
    siblings = Path(__file__).resolve().parents[2]
    parser.add_argument('--bodies', type=Path, default=siblings/'bodies')
    parser.add_argument('--latentverse', type=Path, default=siblings/'latentverse')
    args = parser.parse_args()
    if args.steps <= 0 or not np.isfinite(args.curvature).all():
        parser.error('Expected positive steps and finite curvatures')
    with tempfile.TemporaryDirectory() as tmp:
        reader = Path(tmp)/'deck_tile'
        subprocess.run(['c++', '-std=c++20', '-O1', '-I', args.latentverse, '-I', args.bodies,
                        Path(__file__).with_name('deck_tile.cpp'), args.latentverse/'graph.cpp',
                        '-o', reader], check=True)
        for seed, world, *_ in DECKS:
            compare(args, reader, seed, world)


if __name__ == '__main__':
    main()

"""Compare projected vertical streaks at identical deck holds, including above the opening."""
import argparse
import csv
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

from deck_contrast import registration, rms, same_except_taper

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.review import check_timeline

# Exclude HUD, bright disc, limb and address strip. The underside has two
# separate patches because the longest streaks lie above the bright opening.
PATCHES = {'approach': (368, 514), 'across': (92, 244), 'horizon': (92, 222),
           'underside': (344, 514), 'upper': (92, 209)}


def frames_from_movie(folder, world, indices):
    movie, = folder.glob(f'ice-{world}-*.mp4')
    video, = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
        'stream=width,height,nb_frames,avg_frame_rate', '-of', 'json', movie
    ]))['streams']
    if (video['width'], video['height']) != (800, 600):
        raise ValueError(f'{movie}: expected 800 by 600')
    with movie.with_suffix('.jsonl').open() as stream:
        check_timeline(stream, int(video['nb_frames']), Fraction(video['avg_frame_rate']))
    chosen = sorted(set(indices))
    select = '+'.join(f'eq(n\\,{frame})' for frame in chosen)
    pixels = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-i', movie, '-vf', 'select=' + select,
        '-fps_mode', 'passthrough', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'
    ])
    return dict(zip(chosen, np.frombuffer(pixels, np.uint8).reshape(-1, 600, 800, 3), strict=True))


def project(image, camera, top, bottom):
    # A radial column projects towards the vanishing point of the local
    # vertical. Use homogeneous coordinates so a view along the horizon
    # still works when the vanishing point goes to infinity.
    normal = np.subtract(camera['position'], camera['bodyCenter'])
    up, forward = np.array(camera['up']), np.array(camera['forward'])
    right = np.cross(forward, up)
    fx = 400 / np.tan(np.deg2rad(camera['horizontalFovDeg'] / 2))
    fy = 300 / np.tan(np.deg2rad(camera['verticalFovDeg'] / 2))
    x = np.arange(80, 720)
    mid = (top + bottom - 1) / 2
    dy = -fy * (normal @ up) - (mid - 299.5) * (normal @ forward)
    if abs(dy) < 1.e-10 * np.linalg.norm(normal) or not np.isfinite(dy) or dy == 0:
        raise ValueError('no measurable vertical extent at this pose')
    slope = (fx * (normal @ right) - (x - 399.5) * (normal @ forward)) / dy
    row = np.arange(top, bottom)[:, None]
    col = x + slope * (row - mid)
    if not np.all((4 <= col) & (col <= 795)):
        raise ValueError('projected patch leaves the image')
    return map_coordinates(image, np.broadcast_arrays(row, col), order=1)


def vertical_detail(patch):
    return (gaussian_filter(patch, (4, 2)) - gaussian_filter(patch, (4, 9)))[8:-8]


def alignment(field):
    """Search for a tilted stripe after rectifying the local vertical."""
    a = field[:-48, 48:-48]
    best = (None, None)
    # Prefer the smallest displacement when several scores are identical.
    for shift in sorted(range(-24, 25), key=abs):
        b = field[48:, 48+shift:48+shift+a.shape[1]]
        energy = np.mean(a*a) + np.mean(b*b)
        if energy > 2.e-12:
            score = 2*np.mean(a*b)/energy
            if best[0] is None or score > best[0]:
                best = score, shift
    return best


def measure(patch):
    # Compare structure 48 rows apart, directly along a column and
    # displaced by 24 pixels to each side. Keep absolute contrast too.
    field = vertical_detail(patch)
    a = field[:-48, 36:-36]
    b = field[48:, 36:-36]
    energy = (np.mean(a*a) + np.mean(b*b)) / 2
    neighbours = (field[48:, 12:-60] + field[48:, 60:-12]) / 2
    excess = np.mean(a * (b - neighbours)) / energy if energy > 1.e-12 else None
    bands = (gaussian_filter(patch, (2, 4)) - gaussian_filter(patch, (9, 4)))[8:-8]
    detail = (gaussian_filter(patch, 2) - gaussian_filter(patch, 9))[8:-8]
    return (excess, np.sqrt(energy), rms(bands), *alignment(field)), detail


def observations(folder, world, film):
    frames = {}
    poses = registration(folder, world, frames=frames)
    shots = frames_from_movie(folder, world, [frames[v] for v in PATCHES if v != 'upper']) if film else {}
    result = {}
    for name, limits in PATCHES.items():
        view = 'underside' if name == 'upper' else name
        number = frames[view]
        if film:
            rgb = shots[number]
        else:
            with Image.open(folder / f'{world}-{view}.png') as image:
                if image.size != (800, 600):
                    raise ValueError(f'{world}-{view}: expected 800 by 600')
                rgb = np.asarray(image.convert('RGB'))
        patch = project(rgb @ [.2126, .7152, .0722], poses[view], *limits)
        result[name] = (number, *measure(patch))
    return poses, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--film', action='store_true', help='decode the middle frame of each hold')
    parser.add_argument('--taper', action='store_true', help='Only allow a new local taper')
    args = parser.parse_args()
    rows = []
    for world in ('p5', 'p1'):
        poses, base = observations(args.baseline, world, args.film)
        other, test = observations(args.candidate, world, args.film)
        matched = same_except_taper(poses, other) if args.taper else poses == other
        if not matched:
            parser.error(f'{world}: camera or source changed')
        for region in PATCHES:
            old, before, reference = base[region]
            new, after, current = test[region]
            energy = np.mean(reference**2)
            gain = np.mean(reference * current) / energy if energy > 1.e-12 else None
            values = [v for pair in zip(before[:3], after[:3]) for v in pair] + [gain]
            values.extend(v for pair in zip(before[3:], after[3:]) for v in pair)
            rows.append([world, region, old, new, *('' if v is None else round(v, 5) for v in values)])
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['body', 'patch', 'baseFrame', 'testFrame', 'baseExcess', 'testExcess',
                     'baseColumnRMS', 'testColumnRMS', 'baseBandRMS', 'testBandRMS', 'detailGain',
                     'basePeak', 'testPeak', 'baseShiftPx', 'testShiftPx'])
    writer.writerows(rows)


if __name__ == '__main__':
    main()

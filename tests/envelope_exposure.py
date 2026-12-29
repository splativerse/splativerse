"""Check the clock replacement in a completed ./splat journey envelope recording."""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.review import check_timeline


CAMERA = ('body position forward up pixels horizontalFovDeg verticalFovDeg '
          'exposureMode exposureStops spectralMapping epochSeconds').split()


def read_film(path, pixels):
    stream, = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-of', 'json',
        '-show_entries', 'stream=avg_frame_rate,width,height,nb_frames', path
    ]))['streams']
    fps = float(Fraction(stream['avg_frame_rate']))
    w, h = pixels
    size = [stream['width'], stream['height']]
    if (size[0] < w or size[1] < h or (path.name != 'display.mp4' and size != pixels)
            or fps <= 0):
        raise ValueError(f'{path} unexpected video geometry or rate')
    # Ray opens at the private X display origin. Confirm the placement against
    # both clips below. Keep the globe and its texture, excluding HUD and clock.
    r = h // 3
    raw = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-xerror', '-i', path,
        '-vf', f'crop={2*r}:{2*r}:{w//2-r}:{h//2-r}:exact=1',
        '-fps_mode', 'passthrough', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'
    ])
    if not raw or len(raw) != int(stream['nb_frames']) * (2*r)**2:
        raise ValueError(f'{path} incomplete frames')
    return np.frombuffer(raw, np.uint8).reshape(-1, 2*r, 2*r), fps


def hold(folder, label, camera):
    clips = list(folder.glob(f'{label}-envelope-*.mp4'))
    if len(clips) != 1:
        raise ValueError(f'{folder} expected one {label} envelope recording')
    clip, = clips
    frames, fps = read_film(clip, camera['pixels'])
    lines = clip.with_suffix('.jsonl').read_text().splitlines()
    check_timeline(lines, len(frames), fps)
    if len(frames) < fps or any(row[key] != camera[key] for row in map(json.loads, lines)
                                for key in CAMERA + ['sceneSerial']):
        raise ValueError(f'{clip} short or mismatched camera hold')
    # The beginning of the clip can still include adaptation.
    return np.median(frames[-round(fps/2):], axis=0).astype(np.float32)


def measure(folder):
    with (folder / 'checks.jsonl').open() as stream:
        checks = list(map(json.loads, stream))
    if (not checks or not all(row['passed'] is True for row in checks)
            or checks[-1]['step'] != 'Change orientation while reusing the reference map'):
        raise ValueError(f'{folder} expected a completed passing envelope journey')
    cameras = [row['camera'] for row in checks if 'camera' in row]
    if len(cameras) != 2:
        raise ValueError(f'{folder} missing or ambiguous orbit camera checks')
    initial, later = cameras
    if (initial['sceneSerial'] == later['sceneSerial']
            or initial['epochSeconds'] == later['epochSeconds']
            or any(initial[k] != later[k] for k in
                   ('body', 'pixels', 'exposureMode', 'exposureStops', 'spectralMapping'))):
        raise ValueError(f'{folder} expected a new epoch and scene at unchanged exposure')
    first, last = [hold(folder, label, camera) for label, camera in
                   zip(('initial', 'later'), cameras)]
    w, h = initial['pixels']
    film, fps = read_film(folder / 'display.mp4', initial['pixels'])
    # The display recorder starts before Trip starts its checks clock.
    if fps < 6 or len(film) + 1 < fps * checks[-1]['seconds']:
        raise ValueError(f'{folder} short or undersampled display recording')

    # Locate both settled views by texture, even when the means are identical.
    # Allow compression noise, but require an unambiguous closer match.
    before, after = [np.abs(film - ref).mean(axis=(1, 2)) for ref in (first, last)]

    separation = float(np.abs(first - last).mean())
    if separation <= .3:
        raise ValueError(f'{folder} indistinguishable Ray holds')

    def matches(near, far):
        # A low-contrast rotation may move the two references by barely
        # more than the usual 0.3-level margin. Accept a smaller margin
        # only if it covers half that separation and the competing view
        # has more than twice the matching error.
        margin = far - near
        return (near < 2) & ((margin > .3) |
                            ((margin > separation / 2) & (margin > near)))

    def span(matches, label):
        count = math.ceil(fps / 2)
        runs = np.flatnonzero(np.convolve(matches, np.ones(count), 'valid') == count)
        if not len(runs):
            raise ValueError(f'{folder} no half-second display hold matching {label}')
        return int(runs[0]), int(runs[-1]) + count

    held = matches(before, after)
    start, change = span(held, 'initial')
    settled, end = span(matches(after, before), 'later')
    if not held[start:change].all() or change > settled or end - change < fps:
        raise ValueError(f'{folder} missing or unordered display transition')

    # Sample the middle of the illuminated chord, away from the terminator.
    # Use one aperture for the whole transition and both Ray references.
    r = len(first) // 2
    chord = np.flatnonzero(np.median(first[r-r//20:r+r//20], axis=0) > 5)
    if len(chord) < r:
        raise ValueError(f'{folder} no resolved lit disc')
    x = round(float(chord[0] + chord[-1] + 1) / 2)
    half = round(len(chord) / 10)
    patch = np.s_[r-half:r+half, x-half:x+half]
    means = np.array([frame[patch].mean() for frame in film])
    if min(means[start:end]) < 5:
        raise ValueError(f'{folder} blank frame inside replacement')
    peak = change + int(np.argmax(means[change:end]))
    reference = float(last[patch].mean())
    result = dict(displayFps=fps, heldFrame=change-1, held=means[change-1],
                  firstChangedFrame=change, firstChangedSeconds=change/fps,
                  firstChanged=means[change], peakFrame=peak, peak=means[peak],
                  settledFrame=end-1, settled=means[end-1],
                  rayInitial=float(first[patch].mean()), rayLater=reference,
                  overshoot=means[peak]-reference)
    matched = [({k: camera[k] for k in CAMERA}, checks[-1][key])
               for camera, key in zip(cameras, ('first', 'later'))]
    result = {k: round(v, 3) for k, v in result.items()}
    result['patch'] = dict(x=w//2-r+x-half, y=h//2-half, side=2*half)
    return matched, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--baseline', type=Path, help='Compare with a matching earlier journey')
    parser.add_argument('--max-overshoot', type=float, default=20,
                        help='Peak above settled Ray mean in 8-bit levels (default 20)')
    args = parser.parse_args()
    if not 0 <= args.max_overshoot <= 255:
        parser.error('choose an overshoot limit from 0 to 255')
    try:
        route, result = measure(args.folder)
        if args.baseline:
            previous, old = measure(args.baseline)
            if previous != route:
                raise ValueError('Baseline camera, epoch, light or globe differs')
            result['baseline'] = old
            result['overshootReduction'] = round(old['overshoot'] - result['overshoot'], 3)
    except (ValueError, KeyError, TypeError, OSError, ZeroDivisionError,
            subprocess.CalledProcessError) as error:
        parser.error(f'Invalid envelope evidence ({error})')
    print(json.dumps(result))
    if result['overshoot'] > args.max_overshoot:
        sys.exit('Clock replacement exceeded the display exposure limit')


if __name__ == '__main__':
    main()

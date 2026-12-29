"""Check the first daylight frames after the twilight cut in a woodland journey."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import statistics
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.review import check_timeline


def daylight(movie):
    rate = subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0',
        '-show_entries', 'stream=avg_frame_rate', '-of', 'csv=p=0', movie
    ], text=True)
    fps = float(Fraction(rate.strip()))
    # Exclude the HUD and timecode. Retain every frame including the cut.
    frames = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-i', movie, '-vf', 'scale=80:60,crop=60:40',
        '-pix_fmt', 'gray', '-f', 'rawvideo', '-'
    ])
    size = 60 * 40
    if len(frames) % size:
        raise ValueError('Incomplete video frame')
    lines = movie.with_suffix('.jsonl').read_text().splitlines()
    check_timeline(lines, len(frames) // size, fps)
    poses = list(map(json.loads, lines))
    start, = [i for i in range(1, len(poses))
              if abs(poses[i-1]['latitudeDeg'] - 58.7649019) < .001
              and abs(poses[i]['latitudeDeg'] - 22.6988859) < .001]
    window = poses[start:start+round(3*fps)]
    if len(window) < round(3*fps) or any(
            abs(p['pitchDeg'] + 85.94) > .1 or abs(p['longitudeDeg'] + 151.9988498) > .001
            or p['exposureMode'] != poses[start]['exposureMode'] for p in window):
        raise ValueError('Expected a three-second overhead hold')
    values = [sum(frames[i*size:(i+1)*size]) / size for i in range(start, start+len(window))]
    return dict(frame=start, mode=window[0]['exposureMode'], first=round(values[0], 1),
                peak=round(max(values[:round(1.5*fps)]), 1),
                settled=round(statistics.median(values[round(2*fps):]), 1))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--max-overshoot', type=float, help='Upper bound on peak minus settled luma')
    args = parser.parse_args()
    clip, = args.folder.glob('shore-*.mp4')
    result = daylight(clip)
    print(json.dumps(result))
    if args.max_overshoot is not None and result['peak'] - result['settled'] > args.max_overshoot:
        sys.exit('Daylight exposure overshoot exceeded the requested limit')

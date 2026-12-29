"""Check a recorded daytime walk with procedural weather and a saved observer."""
import argparse
import json
from pathlib import Path
import sys

from PIL import Image, ImageStat

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.region_metrics import renderer_lines


def return_light(folder, require_wind=False):
    # Only the opening walk emits walk-sky. Check readiness on the first
    # frame Ray releases, even if a later frame would pass.
    for line in renderer_lines(folder / 'return.jsonl'):
        words = line.split()
        if words[:1] != ['frame'] or 'recorded-frame' not in words or 'loading' in words:
            continue
        frame = int(words[words.index('recorded-frame') + 1])
        if 'walk-sky' not in words or words[words.index('walk-sky') + 1] != '2':
            raise ValueError(f'No local weather map confirmed at reveal on frame {frame}')
        break
    else:
        raise ValueError('No visible frame found in the restart log. Enable RAY_LOG_FRAMES.')

    checks = {r['step']: r for r in map(json.loads, (folder / 'checks.jsonl').read_text().splitlines())}
    early = checks['Restore the walking pose at first contact']['early']
    late = checks['Resume the observer before the pinned orbit']['camera']
    saved = checks['Save the coastal observer']['checkpoint']['camera']
    wind = {}
    if require_wind or 'windTimeSeconds' in saved or 'wind-us' in words:
        # The observer receipt echoes the save. Use the actual submission
        # before the camera query, which may already see advancing clouds.
        if 'windTimeSeconds' not in saved or 'wind-us' not in words:
            raise ValueError('Missing saved or submitted wind time')
        start = saved['windTimeSeconds']
        revealed = int(words[words.index('wind-us') + 1]) / 1e6
        if abs(start - revealed) > .000001:
            raise ValueError(f'Wind changed during restart from {start} to {revealed}')
        if not start <= early['windTimeSeconds'] < late['windTimeSeconds']:
            raise ValueError('Expected the wind clock to advance after reveal')
        wind = dict(savedWindSeconds=start, revealedWindSeconds=revealed,
                    settledWindSeconds=late['windTimeSeconds'])
    if (not all(r['passed'] for r in checks.values()) or
            any(early[k] != late[k] for k in ('exposureMode', 'exposureStops', 'timeSeconds', 'focalLengthMm'))):
        raise ValueError('Expected a successful revisit with unchanged time and lens settings')

    def luma(name):
        # These PNG readbacks follow the pose samples. They cannot establish
        # the exact brightness of the first frame on the physical display.
        with Image.open(folder / name) as image:
            area = (0, image.height // 4, image.width, 3 * image.height // 4)
            return ImageStat.Stat(image.crop(area).convert('L')).mean[0]

    first, settled = luma('return-first.png'), luma('return.png')
    return dict(revealedFrame=frame, first=first, settled=settled, difference=abs(first - settled), **wind)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--require-wind', action='store_true', help='Require a recorded wind clock at restart')
    parser.add_argument('--max-change', type=float, help='Absolute change in mean 8-bit luma')
    args = parser.parse_args()
    result = return_light(args.folder, args.require_wind)
    print(json.dumps(result))
    if args.max_change is not None and result['difference'] > args.max_change:
        raise SystemExit('Mean brightness change exceeded the requested limit')

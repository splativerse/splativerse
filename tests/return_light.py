"""Check a recorded daytime walk with procedural weather and a saved observer."""
import argparse
import json
from pathlib import Path
import sys

from PIL import Image, ImageStat

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.region_metrics import renderer_lines


def return_light(folder):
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
    return dict(revealedFrame=frame, first=first, settled=settled, difference=abs(first - settled))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--max-change', type=float, help='Absolute change in mean 8-bit luma')
    args = parser.parse_args()
    result = return_light(args.folder)
    print(json.dumps(result))
    if args.max_change is not None and result['difference'] > args.max_change:
        raise SystemExit('Mean brightness change exceeded the requested limit')

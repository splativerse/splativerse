"""Generate the closed outcrop, single-height control and animated camera route."""
import argparse
import json
from pathlib import Path
import subprocess

from study import generate
from check import inspect
from section import draw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='New or empty directory for scenes and results')
    parser.add_argument('--scenecheck', type=Path, help='Also load each scene in Ray’s CPU scene checker')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run without Python optimization so assertions are active')
    args.output.mkdir(parents=True, exist_ok=True)
    if any(args.output.iterdir()):
        parser.error('Choose a new or empty output directory')
    generate(args.output)
    result, sections = inspect(args.output)
    draw(args.output, sections, result)
    if args.scenecheck:
        for scene in sorted(args.output.glob('*.scene')):
            subprocess.run([args.scenecheck.resolve(), scene.resolve()], check=True)
    metrics = args.output / 'metrics.json'
    metrics.write_text(json.dumps(result, indent=2)+'\n')
    print('Checked four scenes and wrote', metrics)


if __name__ == '__main__':
    main()

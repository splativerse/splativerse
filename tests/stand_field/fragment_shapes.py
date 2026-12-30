"""Compare exported Lithos palettes at the same population revision."""
import argparse
from itertools import combinations
import json
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw


def silhouette(text):
    """Remove translation and scale independently on each projected axis."""
    lines = text.splitlines()
    xyz = np.array([row.split()[1:] for row in lines if row.startswith('v ')], float)
    faces = np.array([row.split()[1:] for row in lines if row.startswith('f ')], int) - 1
    assert xyz.shape == (162, 3) and faces.shape == (320, 3)
    assert xyz[:, 1].min() < 0 < xyz[:, 1].max()
    pixels = np.rint(255 * (xyz - xyz.min(0)) / np.ptp(xyz, axis=0)).astype(int)
    masks = []
    for axes in ([0, 1], [2, 1], [0, 2]):
        canvas = Image.new('1', (256, 256))
        draw = ImageDraw.Draw(canvas)
        for triangle in pixels[:, axes][faces]:
            draw.polygon(triangle.flatten().tolist(), fill=1)
        masks.append(np.array(canvas))
    return np.stack(masks)


def measure(files, names, folder):
    folder.mkdir()
    masks = []
    for name in names:
        material = name[:-3] + 'mtl'
        for asset in (name, material):
            (folder / asset).write_text(files[asset])
        masks.append(silhouette(files[name]))
    overlap = np.array([(a & b).sum((1, 2)) / (a | b).sum((1, 2))
                        for a, b in combinations(masks, 2)])
    return dict(median=float(np.median(overlap)), near=int((overlap >= .9).sum()),
                comparisons=overlap.size, objBytes=sum(len(files[n]) for n in names))


def publish(looks, body, catalogue, cache, plate, scenes):
    caps = 'planet bare ice air scatter-v1 scatter-sample scatter-layered scatter-prototypes scatter-stream scatter-solid-stream'
    command = [looks, body, '--scenes', scenes]
    if not plate:
        caps += ' ground height-map radius radius-sea-ice gas cover-zero thermal sea sea-full solid-facets'
        command.extend(['--maps', cache, '--plate', 'unused'])
    command.extend(['--ray-forms', caps + '\nsun toward'])
    return json.loads(subprocess.check_output(command, input=catalogue, timeout=60,
                      env=dict(os.environ, SPLATIVERSE_REGION_WORKER=str(looks))))


def compare(args, seed, body, plate):
    # Share one catalogue, even when the two builds have different system binaries.
    kept = seed == '190'
    catalogue = subprocess.check_output(
        [args.after / 'system', '-' if kept else seed, '--with', 'climate', '--with', 'biosphere'],
        input=(args.bodies / 'system/kept-190.jsonl').read_bytes() if kept else b'', timeout=30)
    with tempfile.TemporaryDirectory() as cache:
        pair = [publish(build / 'looks', body, catalogue, cache, plate, args.bodies / 'looks/scenes')
                for build in (args.before, args.after)]
    assert [scene['fragmentShape']['revision'] for scene in pair] == [1, 2]
    old, new = (scene['files'] for scene in pair)
    assert old.keys() == new.keys()
    names = sorted(k for k in old if k.startswith(('mineral-', 'ice-')) and k.endswith('.obj'))
    assert len(names) == (12 if plate else 24)
    scatter = 'surface.scatter.json'
    assert {k for k in old if old[k] != new[k]} == set(names) | {scatter}
    a, b = json.loads(old[scatter]), json.loads(new[scatter])
    assert a.pop('id') != b.pop('id') and a == b and len(a['prototypes']) <= 64
    folder = args.output / (seed + '-' + body)
    folder.mkdir()
    before = measure(old, names, folder / 'before')
    after = measure(new, names, folder / 'after')
    print(folder.name, 'close projections', before['near'], '->', after['near'], 'of', after['comparisons'])
    assert after['near'] < before['near'] and after['median'] < before['median']
    return dict(before=before, after=after)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('before', 'after', 'output'):
        parser.add_argument(arg, type=Path)
    parser.add_argument('--bodies', type=Path, default=Path(__file__).resolve().parents[3] / 'bodies')
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    sites = [('190', 'p12', True), ('190', 'p5', False), ('10', 'p13', False),
             ('5158', 'p3', True), ('17305', 'p2', True), ('9354', 'p6', True)]
    results = {s + '-' + b: compare(args, s, b, plate) for s, b, plate in sites}
    (args.output / 'comparison.json').write_text(json.dumps(results, indent=2) + '\n')


if __name__ == '__main__':
    main()

"""Plot the central image measurements from a completed shear or slip journey."""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image


def compare(folder, output):
    rows = [json.loads(line) for line in (folder/'checks.jsonl').read_text().splitlines()]
    if not all(row['passed'] for row in rows):
        raise ValueError('The journey has failed checks')
    fig, axes = plt.subplots(2, 3, figsize=(11, 6), layout='constrained')
    for group, name in zip(axes, ('p5', 'p1'), strict=True):
        samples = [r for r in rows if r['step'].startswith(name+' ')]
        change, = [r for r in samples if 'meanAbsoluteDifference' in r]
        rewind, = [r for r in samples if 'afterRewind' in r]
        camera, = [r['camera'] for r in samples if r['step'].endswith('at shear')]

        def centre(label):
            with Image.open(folder/f'{name}-{label}.png') as image:
                w, h = image.size
                assert [w, h] == camera['pixels']
                return np.array(image.convert('RGB'))[h//4:3*h//4, w//4:3*w//4].astype(float)

        rigid, split, restored = map(centre, ('rigid', 'shear', 'rewind'))
        delta = np.abs(split-rigid).mean(axis=2)
        np.testing.assert_allclose(delta.mean(), change['meanAbsoluteDifference'])
        np.testing.assert_allclose(np.abs(split-restored).mean(), rewind['afterRewind'])
        group[0].imshow(rigid/255)
        group[1].imshow(split/255)
        diff = group[2].imshow(delta, cmap='magma', vmin=0, vmax=24)
        group[0].set_title(f"{name}   ·   Rigid drift   ·   {camera['epochSeconds']:,} s")
        modelled = any('expectedRate' in row for row in samples)
        group[1].set_title('Torque-free ascent' if modelled else 'Stated upper wind')
        group[2].set_title(f"Mean change   {delta.mean():.2f}   ·   Rewind   {rewind['afterRewind']:.2f}")
        for ax in group:
            ax.set_axis_off()
    fig.colorbar(diff, ax=axes[:, 2], extend='max', label='Absolute RGB change per channel (0–255)')
    fig.savefig(output, dpi=144)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('journey', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    compare(args.journey, args.output)

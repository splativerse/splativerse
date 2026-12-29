"""Compare a bounded terrain guide from independent origins on either side of a cube edge."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import time

import numpy as np

from run import read, HERE
from charts import _seam, load_charts
from denoiser import condition
from train_sites import position, sample
from scales import CONTROLS, survey


SIDE = 73
DRAWS = 8
SITES = ('west', 'east', 'control')
LIMIT = .25  # metres of fine relief, experimental allowance only
# Coordinate of the first fine pixel relative to the western chart.
SHIFT = dict(west=(0, 0), east=(1, -1), control=(0, 0))


def collect(folder, probe):
    folder.mkdir(parents=True)
    charts, east = load_charts()
    records = dict(west=charts['seam'], east=(east, *_seam(east, 31)), control=charts['17305'])
    controls = {}
    for seed, body, expected in CONTROLS[:2]:
        grids = survey(seed, body, expected)
        controls[f'{seed}/{body}'] = dict(material=expected, pitchM=grids[0][1],
                                         local='unsupported', seaLevelM=None)
    (folder/'controls.json').write_text(json.dumps(controls, indent=2)+'\n')
    # Independent exponential maps. Align the 128 m parent phases, including
    # the extra row/column needed after shifting a chart by one fine sample.
    for name, (chart, path, cells) in records.items():
        latlon = [chart['anchor'][key+'Deg'] for key in ('latitude', 'longitude')]
        z, flow = read(chart)
        dx, dy = SHIFT[name]
        crop = (20+dy%2, 20+dx%2)
        points = [position(latlon, x-crop[1]-15, y-crop[0]-15)
                  for y in range(0, SIDE, 2) for x in range(0, SIDE, 2)]
        deadline = time.monotonic() + 60
        terrain = "1-plates-sea0.34" if name == "control" else "1-plates-sea0.5"
        p = np.concatenate([sample(probe, points[i:i+900], deadline, terrain)
                            for i in range(0, len(points), 900)])
        parents = p.reshape((SIDE+1)//2, -1)
        iy, ix = np.indices(z.shape) + np.array(crop)[:, None, None]
        keep = ((iy | ix) % 2 == 0)
        error = abs(parents[iy[keep]//2, ix[keep]//2] - z[keep]).max()
        assert error < .001, (name, error)
        np.savez(folder/(name+'.npz'), parents=parents, height=z, flow=flow, path=path,
                 cells=cells, origin=latlon, crop=crop, terrain=terrain)
        print(name, latlon, len(cells), 'members, parent mismatch (m)', error, flush=True)


def field(name, draw):
    # Shared noise addresses across the two windows. Crop globals from -22 to 52.
    y = 0 if name == 'east' else 2
    return np.random.default_rng(draw).normal(size=(75, 75))[y:y+SIDE, 2:]


def model_from(guide):
    with np.load(guide/'learned.npz') as w:
        return [w[f'arr_{i}'] for i in range(6)], w['factor'].item()


def context(folder, name):
    with np.load(folder/(name+'.npz')) as data:
        y, x = data['crop']
        coarse = np.zeros((SIDE, SIDE))
        coarse[::2, ::2] = data['parents']
    return coarse, np.s_[y:y+31, x:x+31]


def export(guide, folder, destination, reverse):
    model = model_from(guide)
    with destination.open('xb') as binary:
        binary.write(struct.pack('<II', SIDE, len(SITES)*DRAWS))
        for a in model[0]:
            a.astype('<f4').tofile(binary)
        for name in SITES[::-1] if reverse else SITES:
            coarse, _ = context(folder, name)
            features = condition(coarse[None])[2][0]
            for seed in range(DRAWS):
                noise = field(name, seed)
                noise[::2, ::2] = 0
                np.dstack([features, noise]).astype('<f4').tofile(binary)
    print(destination.name, destination.stat().st_size, hashlib.sha256(destination.read_bytes()).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('guide', type=Path)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--probe', type=Path, default=HERE.parents[2]/'ray/build/wind_fetch')
    args = parser.parse_args()
    os.environ["SPLATIVERSE_TERRAIN_PROBE"] = str(args.probe.resolve(strict=True))
    collect(args.folder, args.probe.resolve())
    for reverse, dest in enumerate(('forward.bin', 'reverse.bin')):
        export(args.guide, args.folder, args.folder/dest, reverse)

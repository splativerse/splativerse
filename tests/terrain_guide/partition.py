"""Repeat an observed survey offline on a fixed bed. Numerical passes have no duration."""
import argparse
import json
from pathlib import Path

import numpy as np

from slope_flux import Layer
from survey_flux import checked_layer


def partitions(layer, width, halo):
    """Yield the full read window and matching local and global write slices."""
    rows, cols = layer.dry.shape
    for y in range(0, rows, width):
        for x in range(0, cols, width):
            a, b = max(0, y-halo), max(0, x-halo)
            window = np.s_[a:y+width+halo, b:x+width+halo]
            core = np.s_[y:y+width, x:x+width]
            local = np.s_[y-a:y-a+width, x-b:x-b+width]
            fields = layer.bed, layer.dry, layer.density, layer.friction, layer.cohesion
            tile = Layer(*(field[window] for field in fields), layer.pitch, layer.gravity)
            yield tile, window, core, local


def run(layer, initial, steps, width=None, halo=2, refresh=1, reverse=False):
    """Spend a fixed numerical budget of four, at most a quarter per pass."""
    assert steps >= 16 and steps % refresh == 0
    mass = initial.copy()
    rate = 4 / steps
    tiles = list(partitions(layer, width, halo)) if width else []
    if reverse:
        tiles.reverse()
    for _ in range(0, steps, refresh):
        if width:
            # Read one generation, then discard each tile's private margin.
            out = np.full_like(mass, np.nan)
            for sub, window, core, local in tiles:
                work = mass[window]
                for _ in range(refresh):
                    work, _faces = sub.step(work, rate, fractional=True)
                out[core] = work[local]
            mass = out
        else:
            assert refresh == 1
            mass, _faces = layer.step(mass, rate, fractional=True)
        assert mass.min() >= 0 and np.isfinite(mass).all() and not mass[~layer.dry].any()
    return mass


def experiment(path):
    layer, start, survey = checked_layer(path)
    target = run(layer, start, 16)
    np.testing.assert_allclose(target.sum(), start.sum(), rtol=1.e-13)
    for width in (7, 16):
        for reverse in (False, True):
            actual = run(layer, start, 16, width, reverse=reverse)
            np.testing.assert_array_equal(target, actual)

    def diff(a, b):
        error = a-b
        return dict(sumKg=float(error.sum()), absoluteKg=float(np.abs(error).sum()),
                    worstKg=float(np.abs(error).max()), heightMm=float(np.abs(layer.vertical(error)).max()*1000))

    tiles = {}
    for halo, refresh in ((0, 1), (1, 1), (2, 1), (2, 2), (2, 4), (2, 16), (4, 2), (8, 4)):
        trial = run(layer, start, 16, 7, halo, refresh)
        if halo >= 2*refresh:
            np.testing.assert_array_equal(trial, target)
        tiles[f'{halo} cells every {refresh}'] = diff(trial, target)
    refined = {steps: run(layer, start, steps) for steps in (32, 64, 128, 256, 512, 1024)}
    for state in refined.values():
        np.testing.assert_allclose(state.sum(), start.sum(), rtol=1.e-13)
    errors = {steps: diff(state, refined[1024]) for steps, state in {16: target, **refined}.items()}
    return dict(stockKg=survey['stockKg'], change=diff(target, start), tiles=tiles, steps=errors)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site', type=Path, help='site.json from loose_survey.py --inventory')
    parser.add_argument('crossings', type=Path, help='Directory from loose_survey.py --crossings')
    args = parser.parse_args()
    result = {'inventory': experiment(args.site)}
    for name in ('west', 'east'):
        result[name] = experiment(args.crossings / name / 'site.json')
    print(json.dumps(result, allow_nan=False, indent=2))

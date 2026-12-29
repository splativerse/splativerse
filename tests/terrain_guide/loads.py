"""Can a coarse chart decide which sites exceed a stated resistance?"""
import argparse
import json
import math
from pathlib import Path

import numpy as np

from evaluate import cubic, linear
from transport import predict, CASES, PITCH
from catchments import query


def gravity(seed, host, lat, lon, radius):
    survey, = query(seed, host, [(lat, lon, radius)], life=False)
    row = survey['targets'][0]
    assert row['bodies.interface-phase']['value'] == 'solid'
    down, normal = [row['bodies.slope-'+part] for part in ('downhill', 'normal')]
    for v in (down, normal):
        assert v['status'] == 'available' and v['unit'] == 'm/s2'
        assert v['resolutionM'] == 2*radius
    a, b = down['value'], normal['value']
    assert math.isclose(a / b, row['bodies.site-grade']['value'])
    return math.hypot(a, b)


def grade(z):
    # The same interior parent centres in every case. Their four 64 m
    # neighbours are all hidden from the proposals.
    dx = z[:, 2:-1:2, 3::2] - z[:, 2:-1:2, 1:-2:2]
    dy = z[:, 3::2, 2:-1:2] - z[:, 1:-2:2, 2:-1:2]
    return np.hypot(dx, dy)/(2*PITCH)


def margin(slope, g, resistance):
    # Dry block on a tangent plane. A separate fixed force per kg
    # breaks the gravity cancellation in the friction-only control.
    return g*(slope - .12)/np.hypot(1., slope) - resistance


def compare(fields, g, resistance):
    expected = margin(fields["reference"], g, resistance) > 0
    report = dict(exceeded=int(expected.sum()), sites=expected.size, methods={})
    for key, slope in fields.items():
        if key == 'reference':
            continue
        excess = margin(slope, g, resistance)
        guessed = excess > 0
        # A fixed budget of 24 exact footprints per chart. Request only
        # the parent sites with the smallest predicted margin magnitude.
        picked = np.argsort(abs(excess).reshape(len(slope), -1), kind='stable')[:, :24]
        check = np.zeros_like(guessed)
        np.put_along_axis(check.reshape(len(slope), -1), picked, True, axis=1)
        errors = guessed != expected
        report['methods'][key] = dict(missed=int((errors & expected).sum()),
            extra=int((errors & ~expected).sum()), checked=int(check.sum()),
            remaining=int((errors & ~check).sum()))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pilot', type=Path)
    parser.add_argument('transport', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    with np.load(args.pilot/'training.npz') as data:
        held = data['height'][64:]
    with np.load(args.transport/'predictor.npz') as data:
        model = [data[f'arr_{i}'] for i in range(6)]
    assert held.shape == (16,31,31)
    dry = np.flatnonzero(held.min(axis=(1,2)) > 0)
    parent = held[dry, ::2, ::2]
    fields = dict(reference=grade(held[dry]), linear=grade(linear(parent)),
                  cubic=grade(cubic(parent)), learned=grade(predict(model,parent,CASES['fixed'])[0]))
    assert all(v.shape == (len(dry),14,14) and np.isfinite(v).all() for v in fields.values())
    hosts = {'5158/p3': gravity(5158, 'p3', 22.6957669, -151.4135428, 32),
             '1/p5.m1': gravity(1, 'p5.m1', 0, 0, 26582)}
    out = dict(gravityMps2=hosts, charts=(dry+64).tolist())
    for key, resistance in [('friction',0.), ('added',.02)]:
        out[key] = {host:compare(fields,g,resistance) for host,g in hosts.items()}
    assert out['friction']['5158/p3'] == out['friction']['1/p5.m1']
    assert out['added']['1/p5.m1']['exceeded'] < out['added']['5158/p3']['exceeded']
    with args.output.open('x') as dest:
        json.dump(out, dest, indent=2, allow_nan=False)
        dest.write('\n')
    print(len(dry), 'held-out dry charts. Results in', args.output)


if __name__ == '__main__':
    main()

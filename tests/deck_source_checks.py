"""Small analytic controls for the recorded deck diagnostics. No renderer required."""
import numpy as np

from deck_columns import alignment, measure
from deck_contrast import same_except_taper
from runtime.deck import local_span
from deck_source import bend, sunlight


def check_alignment():
    y, x = np.indices((117, 640))
    for offset in (-24, -9, 0, 7, 24):
        u = x - offset*y/48
        field = np.cos(u*.14) + .25*np.sin(u*.223)
        (_, _, _, peak, shift), _ = measure(field)
        assert shift == offset and peak > .9999, (offset, peak, shift)
    assert alignment(np.zeros((117, 640))) == (None, None)


def check_probe():
    sheet = dict(fractions=[.1, .2, .3, .4], radiusRatio=1.01, thicknessRatio=.005,
                 detail=dict(repeats=10))
    depth = .2
    probe = dict(latitudeDeg=0, longitudeDeg=20, opticalDepth=depth, resolvedDepth=depth)
    body = dict(sheet=sheet, lightTowardWorld=[1., 0., 0.])
    shadow = dict(probes=[probe.copy() for _ in range(8)], expected=np.exp(-depth))
    tile = np.full((16, 16), .5)
    z = (np.arange(4000)+.5)/4000
    for k in (-.08, 0, .08):
        # At normal incidence on a uniform map, pressure redistribution
        # and bending cannot change the transmitted fraction.
        sent = sunlight(body, tile, shadow, [1., 0., 0.], k)
        assert abs(sent - shadow['expected']) < 1.e-12
        displacement = bend(sheet, z, k).reshape(4, -1).mean(1)
        assert abs(displacement @ sheet['fractions']) < 1.e-10

    # The optical centroid for these asymmetric shares is 5/8.
    sheet['taper'] = .75
    for sample in shadow['probes']:
        sample.update(insetFraction=.375, baseRadiusRatio=1.0075+.005*.375*.625,
                      topRadiusRatio=1.0125-.005*.375*.375)
    assert abs(sunlight(body, tile, shadow, [1., 0., 0.], 0) - shadow['expected']) < 1.e-12
    local_span(sheet, shadow['probes'][0])
    moved = dict(shadow['probes'][0])
    for key in ('baseRadiusRatio', 'topRadiusRatio'):
        moved[key] += .0001
    try:
        local_span(sheet, moved)
    except ValueError as error:
        assert 'centroid' in str(error)
    else:
        raise AssertionError('Accepted a displaced column')
    shadow['probes'][1]['resolvedDepth'] = .1
    try:
        sunlight(body, tile, shadow, [1., 0., 0.], 0)
    except ValueError as error:
        assert 'light path' in str(error)
    else:
        raise AssertionError('Accepted a probe from a different tile')


def check_pair():
    sheet = dict(fractions=[.1, .2, .3, .4], detail=dict(rgbaSha256='original'))
    before = dict(sphere=dict(sheet=sheet))
    after = dict(sphere=dict(sheet=dict(sheet, taper=0)))
    assert same_except_taper(before, after)
    assert not same_except_taper(before, before)
    after['sphere']['sheet']['detail'] = dict(rgbaSha256='different')
    assert not same_except_taper(before, after)


if __name__ == '__main__':
    check_pair()
    check_alignment()
    check_probe()

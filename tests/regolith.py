"""Compare the same five terrain taps on two worlds with Life enabled and disabled."""
import math

from catchments import query

# Hollow, crest, sea. Dry centres match in elevation and grade within each pair.
PAIRS = (
    (5158, 'p3', [(22.701522538731, -151.415901924789), (22.702898500911, -151.416174903712),
                  (22.692889051517, -151.416038245810)]),
    (17305, 'p2', [(39.283839900789, -70.953190735745), (39.286089954446, -70.945569555398),
                   (39.272800402517, -70.921843100000)]),
)


def check(seed, body, sites):
    samples = [(lat, lon, 32) for lat, lon in sites]
    if seed == 5158:
        samples.extend((2.151630100181, -134.994618263594, r) for r in (8, 16, 32, 64, 128))
    live = query(seed, body, samples)
    bare = query(seed, body, samples[::-1], life=False)
    grades, elevations, support = [], [], []
    peak = []
    assert len(live) == len(bare) == len(samples)
    for i, (a, b) in enumerate(zip(live, reversed(bare))):
        row, other = a['targets'][0], b['targets'][0]
        for name in ('depth', 'in', 'out', 'rooting'):
            field = 'bodies.regolith-' + name
            assert row[field] == other[field] and row[field]['resolutionM'] == 2*samples[i][2]
        along, normal = ('bodies.slope-downhill', 'bodies.slope-normal')
        for field in (along, normal):
            assert row[field] == other[field] and row[field]['unit'] == 'm/s2'
            if i == 2:
                assert row[field]['status'] == 'inapplicable'
            else:
                assert row[field]['resolutionM'] == 2*samples[i][2]
        if i != 2:
            assert math.isclose(row[along]['value']/row[normal]['value'], row['bodies.site-grade']['value'])
        if i >= len(sites):
            assert row['bodies.soil-rooting']['value'] == 1
            peak.append(row['bodies.regolith-rooting']['value'])
            continue
        grid = row['bodies.landscape-spacing']['grid']
        n, z, sea = grid['side'], grid['groundM'], grid['seaLevelM']
        j, k = len(z)//2, n//2
        tips = [z[t] for t in (j-k, j+k, j-n*k, j+n*k)]
        wet = z[j] <= sea
        assert wet == (i == 2)
        # These four dry land samples have no submerged tips or saturated fluxes.
        if not wet:
            assert all(t > sea and (t > z[j] if i == 0 else t < z[j]) for t in tips)
            grades.append(row['bodies.site-grade']['value'])
            elevations.append(z[j])
        depth = row['bodies.regolith-depth']['value']
        incoming = row['bodies.regolith-in']['value']
        outgoing = row['bodies.regolith-out']['value']
        assert math.isclose(depth, (0 if wet else .5) + incoming - outgoing)
        roots = row['bodies.regolith-rooting']
        if wet:
            assert incoming > 0 and outgoing == 0 and roots['status'] == 'inapplicable'
            assert row['bodies.soil-rooting']['value'] is None
        else:
            assert row['bodies.soil-rooting']['value'] == 1
            assert math.isclose(depth, .5 + 8*row['bodies.site-curvature']['value'])
            assert math.isclose(roots['value'], min(1., 2*depth))
            support.append(roots['value'])
    if peak:
        assert peak[0] < .32 and peak[-1] > .95 and all(a < b for a, b in zip(peak, peak[1:]))
        print('Peak at 8–128 m radius  ', *(f'{v:.2%}' for v in peak))
    assert abs(grades[0]-grades[1]) < .00005 and abs(elevations[0]-elevations[1]) < .3
    assert support[0] == 1 and 0 < support[1] < 1
    print(f'{seed}/{body}   hollow {support[0]:.2%}   crest {support[1]:.2%}   sea inapplicable')


if __name__ == '__main__':
    for world in PAIRS:
        check(*world)

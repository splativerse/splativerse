"""Compare opt-in surface providers at a fixed native terrain survey."""
from collections import Counter
import json
import os
from pathlib import Path
from statistics import median
from unittest.mock import patch

from explain import worker
from stand import SITES, decode, measure, requests


def compare(seed, body, sea, home, binaries):
    with patch.dict(os.environ):
        os.environ.pop('SPLATIVERSE_SURFACE_PROFILE', None)
        old = measure.manifest(seed, body, binaries)
        os.environ['SPLATIVERSE_SURFACE_PROFILE'] = 'habitat-v1'
        new = measure.manifest(seed, body, binaries)
    source = json.loads(new)
    pool = source.get('pool')
    assert source['chipSupplyRevision'] == 1 and pool == json.loads(old).get('pool')
    if pool:
        assert source['placementRevision'] == source['morphologyRevision'] == 4
        assert len(source['palette']) == len(json.loads(old)['palette'])
    pages = list(requests(home, measure.landscape(sea, *home), pool))
    inspect = [dict(p, inspectCanopy=True) for p in pages]
    looks = binaries / 'looks'
    baseline = worker(looks, old, inspect)
    trial = worker(looks, new, inspect)
    replay = worker(looks, new, pages[::-1])[::-1]
    # Isolate supply from plant cover changes. These are in-memory worker
    # inputs for the comparison, never installed as application resources.
    del source['chipSupplyRevision']
    prior_supply = worker(looks, json.dumps(source), pages)
    counts = Counter()
    covers, before, after = [], [], []
    chips = [Counter(), Counter()]
    for control, candidate, repeat, previous in zip(baseline, trial, replay, prior_supply, strict=True):
        cells = candidate.pop('canopyCells', None)
        assert candidate == repeat
        _, original = decode(control, pool)
        _, current = decode(candidate, pool)
        _, prior = decode(previous, pool)
        if pool:
            for a, b in zip(control['canopyCells'], cells, strict=True):
                if a is None:
                    assert b is None
                    continue
                assert (a['cover'], a['expected']) == (b['cover'], b['expected'])
                assert b['established'] <= b['admitted'] <= b['limit'] <= 12
                covers.append(b['cover'])
                before.append(a['established'])
                after.append(b['established'])
            assert sum(c['established'] for c in cells if c) == sum(
                item['properties'].get('stratum') == 'canopy' for item in current)
        plants = {item['id']: item for item in original if 'lineageId' in item['properties']}
        for item in current:
            props = item['properties']
            if 'lineageId' in props:
                counts[props.get('morphology', props['form'])] += 1
            if item['id'] in plants:
                prev = plants[item['id']]
                assert prev['nominalXZ'] == item['nominalXZ']
                assert prev['properties']['heightM'] == props['heightM']
        other = []
        for rows, bins in zip((prior, current), chips, strict=True):
            rest = []
            for item in rows:
                if item['properties'].get('layer') == 'chip':
                    x, z = item['nominalXZ']
                    bins[tuple(item['home']), int(x//16), int(z//16)] += 1
                else:
                    rest.append(item)
            other.append(rest)
        assert other[0] == other[1]
    return dict(pool=pool, forms=counts, cells=len(after), cover=median(covers) if covers else None,
                established=[median(before), median(after)] if after else None,
                chips=[sum(b.values()) for b in chips],
                fullChipCells=[sum(n == 8 for n in b.values()) for b in chips])


if __name__ == '__main__':
    binaries = Path(os.environ.get('SPLATIVERSE_PARTS', measure.BODIES.parent)) / 'bodies/build/bin'
    results = {}
    for seed, (body, sea, home, _, _) in SITES.items():
        results[seed] = compare(seed, body, sea, home, binaries)
    seed, body, sea, *home = measure.SITES['Hillside']
    results['Hillside'] = compare(seed, body, sea, home, binaries)
    assert results['5158']['established'][1] > results['Hillside']['established'][1]
    assert not results['9354']['forms'] and results['9354']['chips'][1]
    print(json.dumps(results, indent=2, sort_keys=True))

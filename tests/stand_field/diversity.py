"""Compare established and sterile placement pages with and without fine relief."""
from collections import Counter, defaultdict
import hashlib
import json
import numpy as np

from stand import SITES, decode, latitude_longitude, measure, requests
from explain import worker


def inspect(seed, body, sea, home):
    manifest = measure.manifest(seed, body)
    source = json.loads(manifest)
    pool = source.get('pool')
    assert source['terrainRevision'] == f'1-plates-sea{sea}'
    lattice = measure.landscape(sea, *home)
    pages = list(requests(home, lattice, pool))
    original = worker(measure.LOOKS, manifest, pages)
    assert worker(measure.LOOKS, manifest, pages[::-1])[::-1] == original
    # Retain the same cell centres, grades, five wet taps, halo and manifest.
    coarse = [{k: v for k, v in p.items() if k not in ('profileM', 'reliefM')} for p in pages]
    control = worker(measure.LOOKS, manifest, coarse)
    layers, occupied = defaultdict(list), defaultdict(Counter)
    lineage, forms = Counter(), Counter()
    ids, stones, control_stones = set(), {}, {}
    wet, grades = 0, []
    digest = hashlib.sha256()
    for page, result, baseline in zip(pages, original, control, strict=True):
        summary, items = decode(result, pool)
        _, reference = decode(baseline, pool)
        digest.update(bytes.fromhex(summary['digest']))
        assert not summary['limited']
        assert [x for x in items if 'lineageId' in x['properties']] == [
            x for x in reference if 'lineageId' in x['properties']]
        control_stones.update((x['id'], x) for x in reference if 'material' in x['properties'])
        wet += sum(c[6] > 0 for c in page['cells'])
        grades.extend(c[5] for c in page['cells'])
        for item in items:
            identity, props = item['id'], item['properties']
            assert identity not in ids
            ids.add(identity)
            x, z = item['nominalXZ']
            cell = int(z // 16) * 8 + int(x // 16)
            owner = tuple(item['home']), cell
            if 'lineageId' in props:
                if 'parentId' in item:
                    group = 'shoot'
                else:
                    lineage[props['lineageId']] += 1
                    forms[props.get('morphology', props['form'])] += 1
                    group = props['stratum']
                height = props['heightM']
            else:
                stones[identity] = item
                group = props['layer']
                height = props['heightM'] if 'heightM' in props else props['thicknessM'] - props['burialM']
            layers[group].append(height)
            occupied[group][owner] += 1
    common = stones.keys() & control_stones.keys()
    return dict(seed=seed, body=body, home=home, centre=latitude_longitude(home, (64, 64)),
                pool=pool, lineages=lineage, forms=forms, digest=digest.hexdigest(),
                cells=64*len(pages), cellsWithWetTaps=wet, medianGrade=float(np.median(grades)),
                addedStones=len(stones)-len(common), removedStones=len(control_stones)-len(common),
                changedStones=sum(stones[key] != control_stones[key] for key in common),
                layers={k: dict(count=len(v), occupiedCells=len(occupied[k]),
                                cellsByCount=Counter(occupied[k].values()),
                                heightM=np.percentile(v, [5, 50, 95]).tolist()) for k, v in layers.items()})


if __name__ == '__main__':
    results = {}
    for seed, (body, sea, home, _, _) in SITES.items():
        results[seed] = inspect(seed, body, sea, home)
    for site in ('Inland', 'Coast', 'Hillside'):
        seed, body, sea, *home = measure.SITES[site]
        results[site] = inspect(seed, body, sea, tuple(home))
    print(json.dumps(results, indent=2, sort_keys=True))

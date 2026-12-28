"""Run python3 -m runtime.coast_compare > coast.json in the application checkout.

Requires Bodies with Life, Ray --forms and wind_fetch. Uses SPLATIVERSE_PARTS,
RAY, SCENES and SPLATIVERSE_TERRAIN_PROBE as for splat. No session or display.
"""
import argparse
import base64
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess as sp


# Saved coast controls on the substitute plate maps, in degrees north and east.
WALK = (39.2745271, -70.9218431)  # rounded on-foot address, slightly east of the survey
CONTROLS = ((17305, 'p2', (39.2745271, -70.9218432), 'established'),
            (5158, 'p3', (22.6957669, -151.4135428), 'established'),
            (9354, 'p6', (26.9645536, -74.8165918), 'sterile'))
OFFSETS = (-32, 0, 16, 32, 40, 48, 56, 64, 80)


def require(ok, problem):
    if not ok:
        raise ValueError(problem)


def check_site(result, body, established):
    target, = result['targets']
    shore = result['shoreline']
    require(result['seconds'] == shore['seconds'] == 0 and result['parent'] == shore['body'] == target['id'] == body
            and result['radius'] == shore['radiusM'] == 8 and result['resolutionM'] == shore['cellM'] == 2,
            'Different sample host, time or footprint')
    points = shore['points']
    centre, = [p for p in points if p['name'] == 'center']
    wet = target['ray.terrain.wet-share']['value']
    require(len(points) == 5 and wet == sum(p['seaCovered'] for p in points)/5, 'Wet stencil mismatch')
    contact = target['bodies.land-contact']
    pool, cover, growth = (target['life.' + k] for k in ('pool', 'cover', 'growth'))
    require(pool['status'] == ('available' if established else 'inapplicable')
            and bool(pool['value']) == established, 'Pool and occupancy disagree')
    members = cover.get('members', [])
    shapes = growth.get('shapes', [])
    if centre['seaCovered']:
        require(all(o['status'] == 'inapplicable' and o['value'] is None for o in (contact, cover, growth))
                and not members and not shapes, 'Inundated land must be inapplicable')
    else:
        require(all(o['status'] == 'available' for o in (contact, cover, growth))
                and math.isclose(math.hypot(*contact['value']), shore['referenceRadiusM'] + centre['groundM'],
                                 abs_tol=1e-5, rel_tol=0), 'Missing or inconsistent ground support')
        require(len(cover['value']) == 2 and all(0 <= total <= 1 and math.isclose(
            total, sum(m['fraction'] for m in members if m['stratum'] == layer))
            for layer, total in zip(('ground', 'canopy'), cover['value'])), 'Invalid stratum shares')
        require(growth['value'] == len(shapes) and {s['id'] for s in shapes} <= {m['id'] for m in members},
                'Viable forms must belong to the community')
        if not established:
            require(cover['value'] == [0, 0] and not members and not shapes, 'Growth on sterile land')
    return dict(body=body, locationDeg=[centre['latitudeDeg'], centre['longitudeDeg']], wetShare=wet,
                centreWet=centre['seaCovered'], groundAboveSeaM=centre['groundM']-centre['seaLevelM'],
                support=contact['status'], pool=pool['value'], cover=cover['value'],
                coverResolutionM=cover['resolutionM'], status=cover['status'], reason=cover.get('none'),
                members=members, viable=growth['value'], viableForms=Counter(s['form'] for s in shapes))


def proxies(scene, site, terrain, probe):
    """Measure proposed roots at the survey filter, before the renderer's contact test."""
    file = 'coast.scatter.json'
    receipt = scene.get('scatter')
    if not site['pool']:
        require(not receipt and file not in scene.get('files', {}) and '(bare ' in scene['scene']
                and '(scatter ' not in scene['scene'], 'Sterile scene enabled vegetation')
        return None
    require(receipt and f'(scatter "{file}")' in scene['scene'], f"Missing scatter. {scene.get('said')}")
    for key, expected in (('pool', site['pool']), ('centre', site['locationDeg']), ('cover', site['cover'])):
        require(receipt[key] == expected, f"Scatter {key} {receipt[key]} differs from sample {expected}")
    resource = json.loads(scene['files'][file])
    items = resource['instances']
    population = scene.get('lifePopulation')
    if population:
        require(population['host'] == site['body'] and population['pool'] == site['pool']
                and population['count'] >= len(items), 'Display lost its source population')
    require(len(resource.get('prototypes', [])) == receipt.get('prototypeCount', 0),
            'Mesh catalogue and receipt differ')
    require(receipt['id'] == resource['id'] and receipt['supplied'] == len(items) > 0
            and len({p['id'] for p in items}) == len(items) == sum(receipt['lineages'].values()),
            'Inconsistent scatter identity or counts')
    grid = json.loads(scene['files']['coast.mix.json'])
    require(grid['id'] == receipt['surfaceMixId'] == scene['surfaceMix']['id']
            and [grid['latitudeDeg'],grid['longitudeDeg']] == site['locationDeg']
            and grid['side'] == 353 and grid['widthM'] == 176,
            'The surface grid does not describe the sampled coast')
    values = base64.b64decode(grid['rg8'], validate=True)
    require(len(values) == 2*grid['side']**2, 'Incomplete material grid')
    # Recover local coordinates from the published spherical positions.
    # The tangent projection error over 88 m is well below one micrometre.
    lat, lon = map(math.radians,site['locationDeg'])
    side = grid['side']
    def fines(item):
        a = math.radians(item['latitudeDeg'])
        b = math.radians(item['longitudeDeg']) - lon
        m = 6371000 * (side-1) / grid['widthM']
        x = (side-1)/2 + m*math.cos(a)*math.sin(b)
        z = (side-1)/2 + m*(math.sin(a)*math.cos(lat)-math.cos(a)*math.cos(b)*math.sin(lat))
        require(0 <= x < side-1 and 0 <= z < side-1, 'Tuft outside the material grid')
        i,j = int(x),int(z)
        return sum(values[2*((j+dz)*side+i+dx)]*wx*wz
                   for dx,wx in enumerate((1-(x-i),x-i))
                   for dz,wz in enumerate((1-(z-j),z-j)))/255
    low = {'grass', 'sward', 'meadow', 'tall-grass'}
    low.update(p['model'] for p in resource.get('prototypes', []) if not p['trunkRadiusM'])
    support = [fines(p) for p in items if p['model'] in low]
    require(not support or min(support) >= .18-1e-7, 'Tuft established on excluded soil')
    wet = Counter()
    for start in range(0, len(items), 1024):
        group = items[start:start+1024]
        locations = [[p['latitudeDeg'], p['longitudeDeg']] for p in group]
        samples = json.loads(sp.check_output([probe, '--footprints', terrain, '8', '2'],
                                             input=json.dumps(locations).encode(), timeout=45))
        for plant, sample, location in zip(group, samples, locations, strict=True):
            point, = [p for p in sample['points'] if p['name'] == 'center']
            require([point['latitudeDeg'], point['longitudeDeg']] == location and point['terrain'] == terrain,
                    'Root survey order or terrain changed')
            if point['seaCovered']:
                wet[plant['model']] += 1
    local = {m['id'] for m in site['members']}
    return dict(receipt=receipt, minTuftFines=min(support,default=None), models=Counter(p['model'] for p in items), wetRootsByModel=wet,
                centreLineagesAbsentFromPatch=sorted(local - receipt['lineages'].keys()),
                additionalPatchLineages=sorted(receipt['lineages'].keys() - local))


def compare(tools, scenes, forms, env, seed, body, centre, occupancy):
    catalogue = sp.check_output([tools/'system', str(seed), '--with', 'climate', '--with', 'biosphere'], timeout=30)
    row, = [r for r in map(json.loads, catalogue.splitlines()) if r.get('id') == body]
    require(row['biosphere']['value'] == occupancy and row['sea-phase']['value'] == 'liquid',
            f'Changed control {seed}/{body}')
    revision = hashlib.sha256(catalogue).hexdigest()

    def sample(location):
        lat, lon = location
        point = dict(id='site', kind='scene', parent=body, asset='survey/reference',
                     latitude=lat, longitude=lon, height=0)
        data = catalogue.rstrip()+b'\n'+json.dumps(point).encode()
        result = json.loads(sp.check_output([tools/'sample', '--with=biosphere', 'site', '0', '0', '0', '0', '8',
                                             '--resolution=2', f'--reality={seed}', '--revision='+revision, body],
                                            input=data, env=env, timeout=30))
        require(result['reality'] == str(seed) and result['revision'] == revision
                and result['anchor'] == dict(latitudeDeg=lat, longitudeDeg=lon, heightM=0),
                f'Different sample identity at {seed}/{body} {location}')
        return result

    origin = sample(centre)
    shore = origin['shoreline']
    lat, lon = centre
    # Keep the latitude fixed as in the CLI transect, with the same seven decimal places.
    radius = shore['referenceRadiusM']*math.cos(math.radians(lat))
    locations = [(lat, round(lon+math.degrees(m/radius), 7)) for m in OFFSETS]
    # Retain the original CLI comparison on both the walking and sterile controls.
    if centre == CONTROLS[0][2] or occupancy == 'sterile':
        locations.append(WALK)
    forward = {p: sample(p) for p in locations}
    require(forward[centre] == origin, f'Coast changed during the transect on {seed}/{body}')
    for p in reversed(locations):
        require(sample(p) == forward[p], f'Order-dependent survey at {seed}/{body} {p}')
    sites = [check_site(forward[p], body, occupancy == 'established') for p in locations]
    start = sites[OFFSETS.index(0)]
    matched = {}
    if WALK in locations:
        require(not sites[-1]['centreWet'], 'The reference walking site must be dry')
        matched['matchedDrySite'] = sites[-1]
        if occupancy == 'established':
            matched['walkOffsetEastM'] = math.radians(WALK[1]-lon)*radius
            matched['walkCoverDelta'] = [a-b for a, b in zip(sites[-1]['cover'], start['cover'])]
    require(all(s['pool'] == start['pool'] for s in sites) and not start['centreWet']
            and any(0 < s['wetShare'] < 1 and not s['centreWet'] for s in sites) and any(s['centreWet'] for s in sites),
            'Missing wet margin or inconsistent pool')
    if occupancy == 'established':
        require(start['viable'] > 1 and min(start['cover']) > 0, 'Expected mixed growth at the coast')
    scene = json.loads(sp.check_output([tools/'looks', body, '--place', 'coast', '--scenes', scenes,
                                       '--ray-forms', forms], input=catalogue, env=env, timeout=45))
    patch = proxies(scene, start, shore['terrain'], env['SPLATIVERSE_TERRAIN_PROBE'])
    return dict(seed=seed, body=body, occupancy=occupancy, revision=revision, orderIndependent=True,
                terrain=shore['terrain'], referenceRadiusM=shore['referenceRadiusM'], centreDeg=centre,
                physicalRadius=row['radius'], physicalSeaFraction=shore['bodySeaFraction'],
                terrainSeaFraction=shore['seaFraction'],
                footprintRadiusM=shore['radiusM'], filterM=shore['cellM'], proxy=patch,
                transect=[dict(eastM=m, **s) for m, s in zip(OFFSETS, sites)], **matched)


def compare_journey(folder, worlds):
    """Check the independent terrain probe against a completed walk and restart."""
    with (folder/'checks.jsonl').open() as stream:
        checks = list(map(json.loads, stream))
    require(checks and all(c['passed'] for c in checks), 'The journey contains failed or missing checks')
    visits = [c['survey'] for c in checks if 'survey' in c]
    checkpoint = next((i for i, c in enumerate(checks) if 'checkpoint' in c), None)
    require(checkpoint is not None and any('survey' in c for c in checks[:checkpoint])
            and any('survey' in c for c in checks[checkpoint+1:]),
            'Expected surveys before and after restart')
    match = next((w for w in worlds if str(w['seed']) == visits[0]['system']
                  and w['body'] == visits[0]['body']), None)
    require(match and match['proxy'], 'Journey did not visit a surveyed inhabited world')
    proposed = match['proxy']['receipt']
    wet = sum(match['proxy']['wetRootsByModel'].values())
    initial = visits[0]['terrain']['scatter']
    for visit in visits:
        patch = visit['terrain']['scatter']
        require(visit['terrain']['surfaceMix']['id'] == proposed['surfaceMixId'],
                'The rendered ground material differs from the independent survey')
        require((visit['system'], visit['body']) == (str(match['seed']), match['body'])
                and patch['id'] == proposed['id'] and patch['supplied'] == proposed['supplied']
                and patch.get('prototypeCount', 0) == proposed.get('prototypeCount', 0)
                and patch['accepted'] == initial['accepted']
                and patch['accepted'] + wet + patch['capacityDropped'] == patch['supplied'],
                'Journey placement, wet exclusions or tile capacity differ from the surveyed patch')
    return dict(surveys=len(visits), id=initial['id'], accepted=initial['accepted'],
                wetRoots=wet, capacityDropped=initial['capacityDropped'],
                separationM=math.dist(visits[0]['camera']['position'], visits[-1]['camera']['position']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--journey', type=Path, help='compare against a completed coast-orbit directory')
    opts = parser.parse_args()
    parts = Path(os.environ.get('SPLATIVERSE_PARTS', Path(__file__).resolve().parents[2]))
    tools = parts/'bodies/build/bin'
    ray = Path(os.environ.get('RAY', parts/'ray/build/ray')).resolve()
    scenes = Path(os.environ.get('SCENES', parts/'ray/scenes'))
    env = dict(os.environ, QT_QPA_PLATFORM='offscreen', SPLATIVERSE_SURFACE_PATCH='1')
    env.setdefault('SPLATIVERSE_TERRAIN_PROBE', str(ray.with_name('wind_fetch')))
    forms = sp.check_output([ray, '--forms'], text=True, env=env, timeout=15)
    worlds = [compare(tools, scenes, forms, env, *control) for control in CONTROLS]
    pools = [w['proxy']['receipt']['pool'] for w in worlds if w['proxy']]
    require(len(set(pools)) == 2, 'The established controls share a lineage pool')
    evidence = dict(journey=compare_journey(opts.journey, worlds)) if opts.journey else {}
    print(json.dumps(dict(**evidence, worlds=worlds, seconds=0, coverOrder=['ground', 'canopy'],
                          wetShare='Fraction wet among five probes. Area fraction unknown.',
                          proxyScope='Proposed roots across the patch. Wet centres use the survey filter. '
                                     'Only journey observations include Ray acceptance.'), indent=2))


if __name__ == '__main__':
    main()

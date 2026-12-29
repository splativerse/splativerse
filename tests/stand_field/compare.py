"""Join one recorded revisit or sterile journey to a stand.json worker survey."""
import argparse
import json
import math
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def counts(groups, field):
    result = {}
    for group in groups:
        key = json.dumps(group['properties'], sort_keys=True)
        result[key] = result.get(key, 0) + group[field]
    return result


def check_page(site, camera):
    page = site['page']
    stream = camera['terrain']['surfaceStream']
    pick = stream['selection']
    require(stream['home'] == site['home'] == pick['home'], 'wrong home page')
    require(pick['frame'] == camera['lastRecordedFrame'], 'selection from a different frame')
    for key in ('digest', 'supplied', 'secondarySupplied', 'limited', 'omitted'):
        require(stream[key] == page[key], f'worker and camera disagree on {key}')
    require(not stream['omitted'] and not stream['limited'], 'incomplete delivery')
    supplied = counts(page['groups'], 'supplied')
    accepted = counts(stream['groups'], 'accepted')
    require(sum(supplied.values()) == page['supplied'], 'incomplete worker groups')
    require(sum(accepted.values()) == stream['accepted'] and
            all(0 < n <= supplied.get(k, 0) for k, n in accepted.items()),
            'accepted counts outside supplied groups')
    require(counts(pick['groups'], 'accepted') == accepted, 'selection lost accepted groups')
    for g in pick['groups']:
        require(0 <= g['meshes'] <= g['rayTree'] <= g['accepted'] and
                0 <= g['splats'] <= g['accepted'] - g['meshes'], 'invalid selection counts')
    require(pick['nearest']['id'] == stream['nearest']['id'], 'selection belongs to another record')
    return stream


def compare(study, folder):
    with (folder / 'checks.jsonl').open() as source:
        rows = [json.loads(line) for line in source]
    for row in rows:
        require(row['passed'], row['step'])
    steps = {row['step']: row for row in rows}
    sterile = 'Observe an explicitly sterile liquid coast'
    first = sterile if sterile in steps else 'Inspect contact'
    seed = steps[first]['survey']['system']
    world = study[seed]

    def inspect(step, kind, representation=None):
        row = steps[step]
        survey = row.get('survey')
        camera = (survey or row)['camera']
        site = world[kind]
        stream = check_page(site, camera)
        selected = stream['selection']['nearest']
        if representation:
            require(selected['representation'] == representation, f'{step} expected {representation}')
            counter = 'meshes' if representation == 'mesh' else 'splats'
            properties = stream['nearest']['properties']
            require(any(g[counter] and g['properties'].items() <= properties.items()
                        for g in stream['selection']['groups']), f'{step} no matching submitted group')
        if survey:
            require(survey['system'] == seed and survey['body'] == world['body'] and
                    survey['properties']['biosphere']['value'] == world['biosphere'] and
                    survey['clock']['seconds'] == 0, f'{step} survey context changed')
            sampled = survey['terrain']['surfaceStream']
            for key in ('home', 'digest', 'supplied', 'accepted', 'groups', 'nearest'):
                require(sampled[key] == stream[key], f'{step} survey and camera disagree on {key}')
            nearby = sampled['nearby']
            offset = math.dist(nearby['nominalXZ'], site['nominalXZ'])
            require(nearby['complete'] and offset < .05, f'{step} incomplete or displaced search')
        if kind == 'gap':
            # Acceptance can remove the closest supplied centre. Compare the
            # closed disk, allowing for the small change in landing position.
            radius = site['radiusNominalM']
            distance = nearby['nearest']['distanceNominalM']
            require(row['radiusNominalM'] == radius and not any(site['disks'][str(radius)].values())
                    and site['nearest']['distanceNominalM'] > radius
                    and min(distance, nearby['radiusNominalM']) > radius + offset,
                    f'{step} empty disk unconfirmed')
            return stream, distance
        nearest = site['nearest']
        require(all(stream['nearest'][k] == nearest[k] for k in ('id', 'nominalXZ', 'properties')),
                f'{step} nearest placement changed')
        if survey:
            require(nearby['nearest']['id'] == nearest['id'], f'{step} nearer neighbour found')
        return stream, camera['heightM']

    label = f"{seed}/{world['body']}"
    if first == sterile:
        stream, _ = inspect(sterile, 'sterile')
        require(world['biosphere'] == 'sterile' and world['sterile']['page']['population'] is None
                and all(g['properties'].get('material') == 'mineral' for g in stream['groups']),
                'sterile control contains living placements')
        return f"{label} sterile minerals {stream['accepted']}/{stream['supplied']} accepted/supplied"

    contact, height = inspect(first, 'flower', 'mesh')
    require(contact['nearest']['properties']['morphology'] == 'flowering-herb', 'expected a flower')
    for offset, form in ((20, 'splats'), (6, 'mesh')):
        step = f'Approach contact from {offset} m above the walking pose'
        _, held = inspect(step, 'flower', form)
        require(abs(held - height - offset) < .1, f'{step} wrong height')
    gap, distance = inspect('Inspect gap', 'gap')
    back, _ = inspect('Inspect gap-return', 'gap')
    returned, _ = inspect('Inspect revisited', 'flower', 'mesh')
    restored, _ = inspect('Restore the same ground and graph inputs', 'flower', 'mesh')
    for before, after in ((contact, returned), (gap, back)):
        require(all(after[k] > before[k] for k in ('generation', 'renderGeneration', 'released', 'renderRetired')),
                'missing independent region release and renderer retirement')
        require(before['nearest'] == after['nearest'] and before['groups'] == after['groups'],
                'accepted placements changed on return')
    require(contact['groups'] == restored['groups'], 'accepted groups changed on restart')
    return (f"{label} {contact['nearest']['id']} {contact['accepted']}/{contact['supplied']} accepted/supplied"
            f"  20 m splats, 6 m mesh  gap {gap['accepted']}/{gap['supplied']}"
            f"  nearest {distance:.3f}/{world['gap']['nearest']['distanceNominalM']:.3f} nominal m")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('study', type=Path, help='worker stand.json')
    parser.add_argument('journey', type=Path, help='directory containing checks.jsonl')
    args = parser.parse_args()
    try:
        print(compare(json.loads(args.study.read_text()), args.journey))
    except (KeyError, OSError, ValueError) as error:
        parser.error(f'{args.journey} failed ({error})')

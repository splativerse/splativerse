"""Check the centre page block totals and the two complete sterile searches."""
from pathlib import Path
import csv
import json
import math
import sys

from measure import HERE, SITES

journey = Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'woodland'
with (HERE/'summary.csv').open() as stream:
    expected = {tuple(SITES[r['site']][-3:]):r for r in csv.DictReader(stream) if r['mode']=='source'}
with (HERE/'blocks.csv').open() as stream:
    blocks=[(float(r['x'])-256,float(r['z'])-256,r['id']) for r in csv.DictReader(stream)
            if r['mode']=='source' and r['site']=='Sterile']
checked=set()
with (journey/'checks.jsonl').open() as stream:
    for row in map(json.loads,stream):
        data=row.get('survey',row.get('camera',{}))
        page=data.get('terrain',{}).get('surfaceStream',{})
        home=tuple(page.get('home',[]))
        if home not in expected or not page.get('renderResident') or not page.get('groups'):
            continue
        ref=expected[home]
        count=sum(g['accepted'] for g in page['groups'] if g['properties'].get('layer')=='block')
        assert count==int(ref['centralBlocks']), (row['step'], count, ref)
        checked.add(ref['site'])
        if ref['site']!='Sterile':
            continue
        nearby=page['nearby']
        assert nearby['complete'] and nearby['groupsOmitted']==0
        xz=nearby['nominalXZ']
        distance,key=min((math.dist((x,z),xz),k) for x,z,k in blocks)
        assert distance<256
        found=[g for g in nearby['groups'] if g['properties'].get('layer')=='block']
        if distance<=16:
            assert len(found)==1 and found[0]['id']==key and math.isclose(found[0]['distanceNominalM'],distance)
        else:
            assert not found
        checked.add(row['step'].split()[-1])
        print(row['step'], f'{distance:.4f} nominal m', key)
assert {'Sterile','Hillside','Inland','bare','gap'}<=checked, checked
print('All three resident centre pages agree.')

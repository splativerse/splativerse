"""Optional mesh telemetry must agree across a visit and restart."""
from io import StringIO
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.exploration import Trip
from runtime.home import check_optical_pieces
from runtime.neighbors import complete_hits


def check(expected, **views):
    log = StringIO()
    trip = Trip(None, None, None, log)
    try:
        check_optical_pieces(trip, 'Compare prepared meshes', **views)
    except ValueError:
        assert expected is False
    else:
        assert expected is not False
    if expected is None:
        assert not log.getvalue()
    else:
        entry = json.loads(log.getvalue())
        assert entry['passed'] is expected
        assert entry['opticalPieces'] == {k: v.get('opticalPieces') for k, v in views.items()}


def view(groups, triangles):
    return dict(opticalPieces=dict(groups=groups, triangles=triangles))


sample = view(3, 12)
check(None, contact={}, revisited={})
check(None, saved={}, first={}, settled={})
check(True, contact=sample, revisited=sample)
check(True, saved=sample, first=sample, settled=sample)
check(False, contact={}, revisited=sample)
check(False, contact=sample, revisited={})
check(False, saved=sample, first={}, settled=sample)
check(False, saved=sample, first=sample, settled={})
check(False, saved=sample, first=view(3, 11), settled=sample)
check(False, contact=sample, revisited=view(2, 12))
for invalid in (view(0, 0), view(4, 3), view(True, 2), view(1, 2.0), dict(opticalPieces=None)):
    check(False, contact=invalid, revisited=invalid)


# A cross-region survey compares provider facts and ownership. Distances
# can change as the observer settles. Incomplete coverage cannot pass.
a = dict(id='a', home=[1, 4, 8], revision='source/1', distanceNominalM=.2)
b = dict(id='b', home=[1, 5, 8], revision='source/1', distanceNominalM=.3)
near = dict(complete=True, required=2, searched=2, radiusNominalM=16, nearest=a, groups=[a, b])
hits = complete_hits(dict(nearby=near))
assert list(hits) == ['a', 'b'] and 'distanceNominalM' not in hits['a']
assert hits['a']['home'] != hits['b']['home']
corner = dict(near, required=3, searched=3, cubeVertex=True)
assert complete_hits(dict(nearby=corner)) == hits
for change in [dict(complete=False), dict(searched=2), dict(groupsOmitted=1)]:
    assert not complete_hits(dict(nearby={**corner, **change}))
for change in [dict(groups=[]), dict(nearest=b), dict(searched=1), dict(groupsOmitted=1),
               dict(cubeVertex=True), dict(complete=False), dict(groups=[a, a]),
               dict(groups=[a, dict(b, distanceNominalM=.1)]), dict(radiusNominalM=.25)]:
    assert not complete_hits(dict(nearby={**near, **change}))

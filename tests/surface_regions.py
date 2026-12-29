"""Check prepared meshes, accepted contacts and complete gap searches."""
from contextlib import nullcontext
from io import StringIO
import json
from pathlib import Path
import sys
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.exploration import Trip
from runtime.home import check_optical_pieces
from runtime.neighbors import complete_hits
from runtime.surface_regions import gap_contact, regenerated, revisit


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


# The nearest accepted placement across the boundary beats the home-page
# record. A missing neighbour or a truncated response cannot prove a gap.
page = dict(nearby=near, home=b['home'], digest='page', nearest=b, accepted=23,
            generation=3, released=1, renderGeneration=10, renderRetired=5,
            failures=0, renderResident=True)
assert gap_contact(page, .2) == hits['a']
assert gap_contact(page, .21) is None
assert gap_contact(dict(page, omitted=1), .1) is None
for change in (dict(complete=False), dict(searched=1), dict(groupsOmitted=1), dict(groups=[])):
    assert gap_contact(dict(page, nearby={**near, **change}), .1) is None
after = dict(page, generation=8, released=5, renderGeneration=15, renderRetired=7)
assert regenerated(page, after)
for key in ('generation', 'released', 'renderGeneration', 'renderRetired'):
    assert not regenerated(page, {**after, key: page[key]})
assert not regenerated(page, dict(after, digest='different'))


def replay(gap, returned=after):
    """Use the real route and check the order of flights without a renderer."""
    def survey_at(lon, region):
        return dict(body='p3', camera=dict(address='land@1,2,0,0,-89', latitudeDeg=1,
                                           longitudeDeg=lon, heightM=10),
                    terrain=dict(surfaceStream=region,
                                 walkSupport=dict(grounded=True, source='mesh', clearanceM=1.8)))

    contact = survey_at(2, page)
    remote = survey_at(1.95, dict(page, home=[1, 4, 9]))
    result = survey_at(2, after)
    reports = [contact, remote, result]
    if gap:
        reports = [contact, survey_at(2.001, page), remote, survey_at(2.001, returned), result]
    trip = Mock()
    trip.check.side_effect = Trip(None, None, None, StringIO()).check
    trip.film.return_value = nullcontext()
    trip.capture.return_value = 100
    trip.fly.return_value = dict(navigation='flight', heightM=350000)
    trip.camera.side_effect = [dict(contact['camera'], heightM=h, pitchDeg=-89) for h in (30, 16)]
    with patch('runtime.surface_regions.survey', side_effect=reports), patch('runtime.surface_regions.time.sleep'):
        assert revisit(trip, {}, contact, landing=(1, 2), gap=gap) is result
    return [call.args[0] for call in trip.fly.call_args_list]


ordinary = replay(None)
assert len(ordinary) == 4
gap = (1, 2.001, .18)
flights = replay(gap)
assert len(flights) == 8 and [flights[i] for i in (0, 4, 5, 7)] == ordinary
assert flights[3] == flights[6] == 'ray fly-to land@1.0000000,2.0010000,0,0,-89 surface'
changed = dict(a, id='changed')
try:
    replay(gap, dict(after, nearby=dict(near, nearest=changed, groups=[changed, b])))
except ValueError as exc:
    assert 'Recover the same gap' in str(exc)
else:
    raise AssertionError('Accepted a different nearest ID on return')

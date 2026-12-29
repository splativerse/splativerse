"""Optional mesh telemetry must agree across a visit and restart."""
from io import StringIO
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.exploration import Trip
from runtime.home import check_optical_pieces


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

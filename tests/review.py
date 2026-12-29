"""Check fixed-rate recording alignment without a video decoder."""
from contextlib import redirect_stdout
from fractions import Fraction
from io import StringIO
from tempfile import TemporaryDirectory
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.review import check_timeline, review


def check(rows):
    return check_timeline(map(json.dumps, rows), 3, Fraction(30))


frames = [dict(frameNumber=n, lastRecordedFrame=frame, timeMs=round(n*1000/30))
          for n, frame in enumerate([100, 100, 103])]
assert check(frames) == 1
assert check([dict(row, sceneSerial=i) for i, row in enumerate(frames)]) == 0
assert check([dict(interface='Navigator', frameNumber=i, timeMs=row['timeMs'])
              for i, row in enumerate(frames)]) == 0
for invalid in (frames[:2], frames[::-1], frames + frames[:1],
                [frames[0], dict(frames[1], timeMs=37), frames[2]]):
    try:
        check(invalid)
    except ValueError:
        continue
    raise AssertionError(invalid)

# Spatial clips can have a selected body without a surface candidate.
with TemporaryDirectory() as folder:
    movie = Path(folder) / "spatial.mp4"
    movie.touch()
    log = movie.with_suffix(".jsonl")
    log.write_text(json.dumps(dict(interface="Navigator", observer={}, timeMs=0,
                                   step="select", scope="star", held="p4.m1")) + "\n")
    with redirect_stdout(StringIO()) as output:
        review([str(movie)])
    assert "host=star  candidate=p4.m1  observer=pending" in output.getvalue()

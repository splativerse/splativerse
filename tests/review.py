"""Check fixed-rate recording alignment without a video decoder."""
from fractions import Fraction
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.review import check_timeline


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

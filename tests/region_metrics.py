"""GPU reports arrive late. Match by originating frame and scene."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.region_metrics import analyse, renderer_lines


def record(scene, frame, delayed):
    return f'frame 16 1 2 3 9 scene-serial {scene} recorded-frame {frame} gpu-frame {frame-2} gpu-us {delayed} field-splats {frame}'


def view(frame):
    return json.dumps(dict(sceneSerial=2,lastRecordedFrame=frame,terrain=dict(
        surfaceStream=dict(home=[1,2,3],resident=20,pending=3,digest='ok'))))


lines = [record(2,5,2000),record(2,7,3800),record(1,7,12000)]
clip = [view(5),view(5),view(7)]
out = analyse(lines,[('clip',clip)])['clip']
assert out['samples'] == 2 and out['paired'] == 1 and out['homes'] == [[1,2,3]]
assert out['metrics']['gpuMs']['p95'] == 3.8
assert out['metrics']['field-splats']['maximum'] == 5
try:
    analyse(lines,[('none',[view(88)])])
except ValueError:
    pass
else:
    raise AssertionError('Missing telemetry was treated as measured')


with TemporaryDirectory() as directory:
    events = Path(directory)/'orbit.jsonl'
    plain = events.with_suffix('.log')
    rows = [dict(changed='motion'), dict(ray={}), dict(ray='startup'), *(dict(ray=l) for l in lines)]
    events.write_text('\n'.join(map(json.dumps, rows)))
    plain.write_text('\n'.join(lines))
    for path in (events, plain):
        assert analyse(renderer_lines(path), [('clip', clip)])['clip'] == out

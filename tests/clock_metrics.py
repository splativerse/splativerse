"""Check clock analysis against small synthetic receipts and out-of-order diagnostics."""
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.clock_metrics import analyse


def sample(frame, seconds, speed, direction, segment=None, scene=1):
    view = dict(sceneSerial=scene, lastRecordedFrame=frame, epochSeconds=seconds,
                pixels=[100, 50], horizontalFovDeg=90, terrain=dict(primaryTowardWorld=direction))
    if segment:
        start, extra, maximum = segment
        view['epochSegment'] = {'from': start, 'intermediateFrames': extra, 'maxStepSeconds': maximum}
    return dict(changed='motion', to=dict(clock=dict(seconds=seconds, speed=speed), applied=view))


def check(*events, **options):
    return analyse(map(json.dumps, events), **options)


north, east = [0, 1, 0], [1, 0, 0]
first = sample(10, 0, 60, north)
second = sample(14, 6, 60, east, (0, 2, 2))
last = sample(15, 1, -60, north)
legacy = check(first, sample(14, 6, 60, east))['overall']
assert legacy['epochSegments'] == 0 and legacy['heldIntervals'] == 3
assert legacy['timing']['intervalMs'] is None and legacy['stalls'] is None
assert math.isclose(legacy['maxStepPixels']['p95'], 50 * math.sqrt(2))

report = check(
    first,
    dict(ray='frame 300 5 6 7 8 | scene-serial 2 recorded-frame 12'),
    second,
    dict(ray='frame 40 1 2 3 9 | scene-serial 1 recorded-frame 12'),
    last,
    dict(ray='frame 13 2 3 4 9 | scene-serial 1 recorded-frame 15 gpu-frame 12 gpu-us 3500'),
    dict(ray='frame 20 9 9 9 9 gpu-trees 0.5 | scene-serial 1 recorded-frame 18 '
             'gpu-mark-frame 12 gpu-frame 15 gpu-us 4700'),
    stall_ms=30, pixel_limit=25)
overall = report['overall']
assert overall['endpoints'] == 3 and overall['epochSegments'] == 1
assert overall['frameIntervals'] == 5 and overall['intermediateFrames'] == 2 and overall['heldIntervals'] == 1
assert overall['timing']['cpuWallMs'] == dict(count=2, p50=7.5, p95=9, maximum=9)
assert overall['overPixelLimit'] == overall['stalls'] == 1
forward, reverse = report['bySpeed']
assert forward['speed'] == 60 and reverse['speed'] == -60
assert forward['timing']['gpuMs']['p95'] == 3.5 and forward['timing']['gpu-treesMs']['p95'] == .5
assert reverse['timing']['gpuMs']['p95'] == 4.7 and not reverse['stalls']
assert math.isclose(forward['maxStepPixels']['p95'], 50 * math.sqrt(2) / 3)
assert forward['overPixelLimit'] == 0 and reverse['overPixelLimit'] == 1
assert check(first, sample(14, 6, -60, east))['overall']['directionMismatches'] == 1

paused = dict(changed='session', to=dict(clock=dict(paused=True)))
assert not check(first, paused, second)['overall']['pairs']
assert not check(first, sample(1, 4, 60, east, scene=2))['overall']['pairs']
assert not check(first, sample(14, 6, 60, east, (1, 2, 2)))['overall']['pairs']
for bad in (sample(9, 6, 60, north), sample(12, 6, 60, east, (0, 2, 2))):
    try:
        check(first, bad)
    except ValueError:
        continue
    raise AssertionError('Accepted impossible frame counts')

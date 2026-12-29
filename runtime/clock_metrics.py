"""Measure confirmed surface clock motion and renderer timing from a journey's orbit.jsonl.

Run python3 -m runtime.clock_metrics PATH [--json] from the application checkout.
PATH can name the journey folder or its event log. Set RAY_LOG_FRAMES=1 when
recording to include timings. A stall is a renderer interval over --stall-ms.
CPU wall time adds frame preparation, recording and submission. GPU times
are joined to the original frame by number. Missing timings appear as null.
Each interval belongs to the signed speed reported by its ending receipt.
A reversal can leave one request in flight, counted under directionMismatches.

Pixel estimates use the primary light direction chord and the camera's centre
projection scale. Each pair contributes its largest estimated step, using
maxStepSeconds for a blended segment or the entire jump on older recordings.
These estimates omit camera movement, off-axis distortion and presentation.
"""

import argparse
from bisect import bisect_right
from collections import defaultdict
import json
import math
from pathlib import Path
from statistics import median


def _stats(values):
    if not values:
        return None
    ordered = sorted(values)
    return dict(count=len(values), p50=median(ordered), p95=ordered[math.ceil(.95 * len(values)) - 1],
                maximum=ordered[-1])


def _frame(frames, text):
    # The GPU figures arrive several frames late. Never assign them to
    # the current CPU frame or to the most recently received clock message.
    words = text.split()
    if 'recorded-frame' not in words or 'scene-serial' not in words:
        return False
    scene = int(words[words.index('scene-serial') + 1])

    def frame(key):
        return frames[scene][int(words[words.index(key) + 1])]

    interval, prepare, record, submit = map(float, words[1:5])
    frame('recorded-frame').update(intervalMs=interval, cpuWallMs=prepare + record + submit)
    if 'gpu-frame' in words and 'gpu-us' in words:
        frame('gpu-frame')['gpuMs'] = float(words[words.index('gpu-us') + 1]) / 1000
    if 'gpu-mark-frame' in words:
        marks = frame('gpu-mark-frame')
        for name in ('trees', 'air', 'camera', 'sea', 'shadow'):
            key = 'gpu-' + name
            if key in words:
                marks[key + 'Ms'] = float(words[words.index(key) + 1])
    return True


def _pair(previous, view, speed):
    gap = view['lastRecordedFrame'] - previous['lastRecordedFrame']
    if gap < 1:
        raise ValueError('frame numbers must advance within one scene')
    delta = view['epochSeconds'] - previous['epochSeconds']
    span = abs(delta)
    segment = view.get('epochSegment')
    extra = segment['intermediateFrames'] if segment is not None else 0
    step = segment['maxStepSeconds'] if segment is not None else span
    if (not isinstance(extra, int) or not 0 <= extra < gap or not 0 <= step <= span + 1e-8
            or step * (1 + extra) + 1e-8 < span):
        raise ValueError('inconsistent epoch segment')
    values = dict(frames=gap, intermediate=extra, held=gap - (1 + extra if span else 0),
                  mismatch=delta * speed < 0)
    start, end = previous['direction'], view['direction']
    if start and end and view.get('pixels') and 0 < view.get('horizontalFovDeg', 0) < 180:
        focal = view['pixels'][0] / (2 * math.tan(math.radians(view['horizontalFovDeg']) / 2))
        jump = math.dist(start, end) * focal
        values.update(jump=jump, step=jump * step / span if span else 0)
    return values


def _group(endpoints, frames, numbers, stall_ms, pixel_limit):
    pairs = []
    samples = defaultdict(list)
    for speed, previous, view in endpoints:
        if previous is None:
            continue
        pairs.append(_pair(previous, view, speed))
        scene = view['sceneSerial']
        ids = numbers.get(scene, [])
        lo = bisect_right(ids, previous['lastRecordedFrame'])
        hi = bisect_right(ids, view['lastRecordedFrame'])
        for frame in ids[lo:hi]:
            for key, value in frames[scene][frame].items():
                samples[key].append(value)

    steps = [p['step'] for p in pairs if 'step' in p]
    passes = sorted(k for k in samples if k.startswith('gpu-'))
    timing = {key: _stats(samples[key]) for key in ('intervalMs', 'cpuWallMs', 'gpuMs', *passes)}
    return dict(endpoints=len(endpoints), epochSegments=sum('epochSegment' in v for _, _, v in endpoints),
                pairs=len(pairs), frameIntervals=sum(p['frames'] for p in pairs),
                intermediateFrames=sum(p['intermediate'] for p in pairs),
                heldIntervals=sum(p['held'] for p in pairs),
                directionMismatches=sum(p['mismatch'] for p in pairs),
                framesPerEndpoint=_stats([p['frames'] for p in pairs]),
                endpointPixels=_stats([p['jump'] for p in pairs if 'jump' in p]),
                maxStepPixels=_stats(steps),
                overPixelLimit=sum(px > pixel_limit for px in steps) if steps else None,
                stalls=sum(ms > stall_ms for ms in samples['intervalMs']) if timing['intervalMs'] else None,
                timing=timing)


def analyse(stream, stall_ms=1000 / 30, pixel_limit=1.0):
    """Read one log, preserving only timing counters and applied endpoint data."""
    if not (0 < stall_ms < math.inf and 0 < pixel_limit < math.inf):
        raise ValueError('limits must be finite and positive')
    frames = defaultdict(lambda: defaultdict(dict))
    endpoints, previous, unindexed = [], None, 0
    for line in stream:
        event = json.loads(line)
        if isinstance(event.get('ray'), str) and event['ray'].startswith('frame '):
            if not _frame(frames, event['ray']):
                unindexed += 1
        if event.get('changed') == 'session' and event['to'].get('clock', {}).get('paused'):
            previous = None
        if event.get('changed') != 'motion':
            continue
        motion = event['to']
        clock, view = motion['clock'], motion.get('applied')
        if not view or clock.get('paused'):
            previous = None
            continue
        if clock['seconds'] != view['epochSeconds']:
            raise ValueError('clock and renderer epochs differ')
        # A complete camera receipt can include the entire distant system.
        # Keep only fields used by the diagnostic for long recordings.
        endpoint = {key: view[key] for key in ('sceneSerial', 'lastRecordedFrame', 'epochSeconds')}
        endpoint.update(direction=view.get('terrain', {}).get('primaryTowardWorld'),
                        pixels=view.get('pixels'), horizontalFovDeg=view.get('horizontalFovDeg', 0))
        if 'epochSegment' in view:
            endpoint['epochSegment'] = view['epochSegment']
        if previous and (view['sceneSerial'] != previous['sceneSerial'] or
                         ('epochSegment' in view and view['epochSegment']['from'] != previous['epochSeconds'])):
            previous = None  # scene change or missed receipt
        endpoints.append((clock.get('speed', 1), previous, endpoint))
        previous = endpoint
    if not endpoints:
        raise ValueError('no applied clock samples')
    numbers = {scene: sorted(rows) for scene, rows in frames.items()}
    groups = defaultdict(list)
    for item in endpoints:
        groups[item[0]].append(item)
    limits = dict(stallMs=stall_ms, pixelLimit=pixel_limit)
    return dict(limits=limits, unindexedFrames=unindexed,
                overall=_group(endpoints, frames, numbers, stall_ms, pixel_limit),
                bySpeed=[dict(speed=speed, **_group(rows, frames, numbers, stall_ms, pixel_limit))
                         for speed, rows in groups.items()])


def display(report):
    limits = report['limits']
    print(f"Limit {limits['pixelLimit']:g} centre px, stall above {limits['stallMs']:.3f} ms")
    for row in (report['overall'], *report['bySpeed']):
        label = f"{row['speed']:+g}x" if 'speed' in row else 'All'
        print(f"{label}  {row['endpoints']} endpoints, {row['epochSegments']} segments, "
              f"{row['pairs']} matched pairs, {row['directionMismatches']} direction mismatches")
        print(f"  {row['frameIntervals']} intervals, {row['intermediateFrames']} intermediate frames, "
              f"{row['heldIntervals']} held")
        if row['maxStepPixels']:
            print(f"  p95 primary movement at centre  {row['endpointPixels']['p95']:.3f} px per update, "
                  f"{row['maxStepPixels']['p95']:.3f} px largest step, {row['overPixelLimit']} over limit")
        print('  Renderer timings unavailable' if row['stalls'] is None else f"  Stalls  {row['stalls']}")
        for key, data in row['timing'].items():
            if data:
                print(f"  {key:14} {data['count']:5d} frames  p50 {data['p50']:.3f}  "
                      f"p95 {data['p95']:.3f}  max {data['maximum']:.3f}")
    if report['unindexedFrames']:
        print(f"Skipped {report['unindexedFrames']} frame lines without scene and frame numbers.")


def timings(trip, name, *, prefix="ice-"):
    """Pair one recorded clip with the matching scene and frame in its session log."""
    frames = defaultdict(lambda: defaultdict(dict))
    # Playback suppresses high-frequency text in the terminal. The structured
    # session log retains each handoff, including delayed GPU measurements.
    with (trip.folder / (name+'.jsonl')).open() as log:
        for event in map(json.loads, log):
            line = event.get('ray')
            if isinstance(line, str) and line.startswith('frame '):
                _frame(frames, line)
    path, = trip.folder.glob(prefix+name+'-*.jsonl')
    seen = set()
    views = []
    with path.open() as clip:
        for view in map(json.loads, clip):
            views.append(view)
            seen.add((view['sceneSerial'],view['lastRecordedFrame']))
    records = [frames[s][f] for s,f in seen]
    trip.check(name + ' pairs each distinct recorded frame with GPU timing',
               len(views) > 10 and all('gpuMs' in r and 'intervalMs' in r for r in records),
               rows=len(views), distinct=len(seen),
               intervalMs=_stats([r['intervalMs'] for r in records if 'intervalMs' in r]),
               gpuMs=_stats([r['gpuMs'] for r in records if 'gpuMs' in r]))
    return views


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    parser.add_argument('--stall-ms', type=float, default=1000 / 30)
    parser.add_argument('--pixel-limit', type=float, default=1.)
    parser.add_argument('--json', action='store_true')
    options = parser.parse_args()
    path = options.path / 'orbit.jsonl' if options.path.is_dir() else options.path
    try:
        with path.open() as stream:
            report = analyse(stream, options.stall_ms, options.pixel_limit)
    except (OSError, ValueError, TypeError, KeyError, IndexError) as error:
        parser.error(f'Cannot analyse {path} ({error})')
    if options.json:
        print(json.dumps(report, indent=2, allow_nan=False))
    else:
        display(report)


if __name__ == '__main__':
    main()

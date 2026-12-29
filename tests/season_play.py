"""Follow 704/p2 through a regional ice change and back without pausing."""
import argparse
from bisect import bisect_right
import json
import math
from pathlib import Path
import subprocess
import tempfile
import time

from region_flight import ROOT, inspect, matching
from season_step import boundary, observe
from runtime.attachment import frame_mode, relative, same_relative
from runtime.deck import local, pose
from runtime.exploration import Trip
from runtime.layers import sphere, timings
from runtime.program_capture import recording_display
from runtime.recovery import rendered
from runtime.shear import difference


def play(trip):
    trip.wait(lambda e: e.get('changed') == 'startup' and e['to'] == {}, 45)
    second = boundary(trip)
    trip.send(f'set exposure fixed 0\nclock set {second-1}\nstate p2.level-ice-source regional\n'
              'state p2.level-east-wind 25 m/s\nstate p2.level-ice-extinction 0.25 m2/kg\nat p2')
    before = observe(trip, 'before', second-1, 'go p2 globe')
    after = observe(trip, 'after', second, f'clock set {second}', before)
    # The first integer in the new step is almost a second past the
    # transition. Compare fractional playback epochs to the orbital phase.
    ice = before['ice']
    edge = second-1 + ((ice['step']+1)/24 - ice['yearFraction']) * ice['yearSeconds']
    a, b = before['field'], after['field']
    trip.check('Resolve two distinct regional masks one second apart',
               second == 343708 and second-1 < edge < second
               and a['rgbaSha256'] != b['rgbaSha256'] and a['value'] != b['value']
               and a['detail'] == b['detail'], transitionSeconds=edge)

    trip.send(f'clock set {second-3}')
    trip.ready()
    trip.send('ray overlay navigation off\nray hud off')
    start = pose(trip, *(before['camera'][k] for k in ('position', 'forward', 'up')))
    frame_mode(trip, 'p2', 'focus')

    def advance(direction, label):
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            event = trip.wait(lambda e: e.get('changed') == 'motion' and 'applied' in e['to'])
            if direction * (event['to']['applied']['epochSeconds'] - edge) >= 1:
                trip.capture(label)
                return
        raise TimeoutError(f'No confirmed {label} crossing. See season.jsonl')

    with trip.film('ice-season'):
        trip.send('clock speed 1\nclock play')
        advance(1, 'forward')
        trip.send('clock speed -1')
        advance(-1, 'reverse')
    trip.send('clock pause')
    trip.ready()
    trip.send('ray overlay navigation off\nray hud off')
    paused = rendered(trip)
    inspect(trip, 'regional', paused, paused['epochSeconds'], before['longitude'])
    trip.capture('paused')
    return start, before, after, edge, paused


def matches_sheet(offered, layer, seek, seconds):
    reference = sphere(seek['camera'], 'p2')['sheet']
    phase = math.remainder(seconds * reference['driftRadPerSec'], math.tau)
    return (offered['status'] == 'available' and offered['actual'] == 'sheet'
            and offered['epochSeconds'] == seconds and offered['regional'] == seek['field']['regional']
            and all(offered[k] == layer[k] for k in ('width', 'height', 'rgbaSha256', 'precision', 'depth',
                                                     'albedo', 'radiusRatio', 'thicknessRatio',
                                                     'driftRadPerSec', 'phaseRad'))
            and all(offered['detail'][k] == layer['detail'][k]
                    for k in ('width', 'height', 'rgbaSha256', 'repeats'))
            and layer == dict(reference, phaseRad=layer['phaseRad'])
            and math.isclose(layer['phaseRad'], phase, rel_tol=0, abs_tol=1e-10))


def check_playback(trip, start, before, after, edge, paused):
    # Include any last samples confirmed while stopping the movie or
    # resolving the pause. The camera log alone omits the loaded sheets.
    with (trip.folder / 'season.jsonl').open() as log:
        motions = [e['to'] for e in map(json.loads, log)
                   if e.get('changed') == 'motion' and 'applied' in e['to']]
    views = [m['applied'] for m in motions]
    frames = [v['lastRecordedFrame'] for v in views]
    epochs = [v['epochSeconds'] for v in views]
    sides = [t >= edge for t in epochs]
    peak = epochs.index(max(epochs))
    trip.check('Cross the step exactly once each way and hold both masks during playback',
               all(i < j for i, j in zip(frames, frames[1:]))
               and all(i < j for i, j in zip(epochs[:peak], epochs[1:]))
               and all(i > j for i, j in zip(epochs[peak:], epochs[peak+1:]))
               and sides[:2] == sides[-2:] == [False, False]
               and sides[:peak].count(True) >= 2 and sides[peak+1:].count(True) >= 2,
               epochs=epochs, frames=frames)

    initial = relative(views[0], motions[0]['focusFrame'])
    samples = []
    for motion, view, side in zip(motions, views, sides, strict=True):
        clock, focus = motion['clock'], motion['focusFrame']
        body = sphere(view, 'p2')
        seek = after if side else before
        layer = body['sheet']
        ok = (not clock['paused'] and clock['frame'] == 'focus'
              and clock['focusId'] == focus['id'] == view['distant']['focusId'] == 'p2'
              and clock['scope'] == view['epochScope'] == 'focus-rotation-preview'
              and clock['seconds'] == focus['epochSeconds'] == view['epochSeconds']
              and view['sceneEpochSeconds'] == start['epochSeconds']
              and view['sceneSerial'] == start['sceneSerial'] and view['distant']['focusSubmitted']
              and body['lightStrength'] == focus['lightStrength'] > 0
              and math.dist(body['lightTowardWorld'], focus['lightTowardWorld']) < 1e-9
              and math.dist(body['axis'], focus['axis']) < 1e-9
              and abs(math.remainder(body['turnDeg']-focus['turnDeg'], 360)) < 1e-8
              and same_relative(initial, relative(view, focus))
              and all(view[k] == start[k] for k in ('focalLengthMm', 'focusDistance', 'aperture',
                                                    'spectralMapping', 'exposureMode', 'exposureStops'))
              and body['picture'] == sphere(seek['camera'], 'p2')['picture']
              and matches_sheet(motion['sheet'], layer, seek, view['epochSeconds']))
        samples.append(dict(seconds=view['epochSeconds'], frame=view['lastRecordedFrame'], matched=ok,
                            step=motion['sheet']['regional']['step'],
                            mask=layer['rgbaSha256'], depth=layer['depth'], phaseRad=layer['phaseRad']))
    # The starting camera uses the seek's inertial pose two seconds
    # earlier, so its body longitude is already slightly different.
    lat0, lon0 = local(sphere(start, 'p2'), [-v for v in start['forward']])
    lat, lon = local(sphere(views[0], 'p2'), [-v for v in views[0]['forward']])
    trip.check('Match every submitted mask, wind, light and attached camera to the same epoch',
               abs(lat-lat0) < 1e-5 and abs(math.remainder(lon-lon0, 360)) < 1e-5
               and all(s['matched'] for s in samples), samples=samples)
    last = views[-1]
    live, full = sphere(last, 'p2'), sphere(paused, 'p2')
    trip.check('Resolve the last confirmed view and layer in a fresh scene on pause',
               paused['sceneSerial'] != last['sceneSerial'] and 'epochScope' not in paused
               and matching(last, paused) and math.dist(live['axis'], full['axis']) < 1e-9
               and math.dist(live['lightTowardWorld'], full['lightTowardWorld']) < 1e-9
               and all(live[k] == full[k] for k in ('picture', 'sheet', 'turnDeg', 'lightStrength')),
               camera=paused)

    for label, wanted, other in [('forward', 'after', 'before'), ('reverse', 'before', 'after')]:
        correct = difference(trip.folder, label, wanted)
        stale = difference(trip.folder, label, other)
        trip.check(f'The {label} image is closer to the matching seek',
                   correct < stale, meanAbsRgb=correct, otherMeanAbsRgb=stale)

    movie, = trip.folder.glob('ice-season-*.mp4')
    subprocess.run([trip.app, 'review', movie, '--verify', '--frames', '3'], check=True, timeout=30)
    rows = timings(trip, 'season')
    # The encoder can hold an image or skip a submitted frame. Match
    # each source to the most recent confirmed update by Ray frame ID.
    cameras = [start, *views]
    indices = [bisect_right(frames, r['lastRecordedFrame']) for r in rows]
    trip.check('Record the lead-in and both transitions in one continuous Ray movie',
               indices[0] == 0 and 0 < indices[-1] and not sides[indices[-1]-1]
               and any(i and sides[i-1] for i in indices)
               and all(r['sceneSerial'] == start['sceneSerial'] and matching(r, cameras[i])
                       for r, i in zip(rows, indices, strict=True)),
               movieFrames=len(rows), recordedUpdates=len(set(indices))-1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--launcher', type=Path, default=ROOT / 'splat')
    parser.add_argument('--output', type=Path, help='Create a fresh evidence directory')
    args = parser.parse_args()
    folder = (args.output or ROOT / 'output' / time.strftime('play-%Y%m%d-%H%M%S')).resolve()
    folder.mkdir(mode=0o700, parents=True)
    print(folder, flush=True)
    with (tempfile.TemporaryDirectory() as tmp, recording_display(folder, tmp) as (env, log, _),
          (folder / 'checks.jsonl').open('x') as checks):
        env.update(RAY_LOG_FRAMES='1', PYTHONDONTWRITEBYTECODE='1')
        trip = Trip(args.launcher.absolute(), folder, tmp, checks)
        with trip.session(env, log, 'season', '--browse', '--no-session', gui=True, seed=704):
            playback = play(trip)
        check_playback(trip, *playback)


if __name__ == '__main__':
    main()

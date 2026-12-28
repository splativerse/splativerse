"""Replay saved system controls and an independent local tracing scene."""
import math
import os
from pathlib import Path
import statistics
import time
import subprocess as sp

from PIL import Image

from .exploration import Trip
from .program_capture import recording_display
from .recovery import rendered


def tracing_cost(lines):
    # Ray frame log: interval, prepare, record, submit, GPU milliseconds.
    rows = []
    for line in lines:
        if not line.startswith('frame '):
            continue
        fields = line.split()
        if len(fields) >= 6 and float(fields[5]) > 0:
            rows.append(float(fields[5]))
    if len(rows) < 60:
        raise ValueError('Missing steady GPU samples in cornell.log')
    values = sorted(rows[-60:])
    return dict(samples=len(values), medianMs=statistics.median(values),
                p95Ms=values[math.ceil(.95 * len(values)) - 1])


def standalone(trip, env, log):
    parts = Path(env.get('SPLATIVERSE_PARTS', trip.app.parent.parent))
    ray = Path(env.get('RAY', parts / 'ray/build/ray'))
    scene = Path(env.get('SCENES', parts / 'ray/scenes')) / 'showcase/cornell.scene'
    frame = trip.folder / 'cornell.png'
    trace = trip.folder / 'cornell.log'
    with trace.open('x') as output:
        sp.run([ray, '--view', '--scene', scene, '--frames', '100', '--screenshot', frame],
               env=dict(env, RAY_LOG_FRAMES='1'), stdout=output, stderr=log, stdin=sp.DEVNULL,
               timeout=240, check=True)
    with Image.open(frame) as image:
        pixels = image.size
        # The fixed scene sees the red wall directly, the green wall only
        # in the spheres, and the luminous panel as small highlights.
        small = image.convert('RGB').resize((200, 150))
        samples = list(small.get_flattened_data() if hasattr(small, 'get_flattened_data') else small.getdata())
        red = sum(r > 55 and r > g * 1.4 for r, g, _ in samples)
        green = sum(g > 32 and g > r * 1.4 for r, g, _ in samples)
        highlights = sum(min(rgb) > 150 for rgb in samples)
    trip.check('Standalone Cornell geometry and GPU tracing time',
               red > 100 and green > 15 and highlights > 0, highlights=highlights,
               pixels=pixels, red=red, green=green, gpu=tracing_cost(trace.read_text().splitlines()))


def reference_views(app, folder, tmp):
    with recording_display(folder, tmp) as (env, log, _), (folder / 'checks.jsonl').open('x') as checks:
        trip = Trip(app, folder, tmp, checks)
        standalone(trip, env, log)
        for seed, body in [(190, 'p12'), (278, 'p4'), (1797, 'p4')]:
            with trip.session(env, log, str(seed), '--no-session', seed=seed):
                trip.send(f'go {body} orbit')
                trip.ready()
                time.sleep(.85)
                camera = rendered(trip)
                path = Path(camera['scene'])
                (folder / f'{seed}.scene').write_bytes(path.read_bytes())
                trip.check(f'Open saved system {seed}, {body} orbit',
                           path.stem == body and camera['frame'] == 'world'
                           and abs(camera['heightM'] - 5_000_000) < 1
                           and trip.capture(f'{seed}-orbit') > 10, camera=camera)
                if seed == 190:
                    trip.send('go p12 coast')
                    trip.wait(lambda e: e.get('entry', {}).get('command') == 'go p12 coast'
                              and e['entry'].get('done'), 45)
                    time.sleep(1)
                    camera = rendered(trip)
                    trip.check('Reach the kept shoreline', 0 < camera['heightM'] < 100
                               and trip.capture('coast') > 10, camera=camera)

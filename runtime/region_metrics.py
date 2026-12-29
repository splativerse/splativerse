"""Join surface observations to their renderer log, or measure a journey folder.

The metrics section uses distinct camera frames with both interval and GPU
measurements for timing. The renderer section spans consecutive Ray frames
inside the clip, including those between camera samples. Qt frame handoff
precedes presentation.
"""
import argparse
from collections import defaultdict
from contextlib import contextmanager
import json
from pathlib import Path
import stat
from threading import Event, Thread

from .clock_metrics import _frame, _stats


def _drm_peaks(proc, clients):
    # Multiple FDs can reference one DRM client. Separate clients may share
    # buffers, so keep per-client peaks instead of summing their allocations.
    scale = {'KiB': 1, 'MiB': 1024, 'GiB': 1024**2}
    for fd in (proc / 'fdinfo').glob('*'):
        try:
            fields = dict(line.split(':', 1) for line in fd.read_text(errors='replace').splitlines()
                          if line.startswith('drm-') and ':' in line)
            device = fields['drm-pdev'].strip()
            client = fields['drm-client-id'].strip()
        except (OSError, KeyError):
            continue
        for key in ('drm-resident-vram', 'drm-memory-vram'):
            parts = fields.get(key, '').split()
            if len(parts) == 2 and parts[1] in scale and parts[0].isdigit():
                peaks = clients.setdefault((device, client), dict(device=device, client=client))
                peaks[key] = max(peaks.get(key, 0), int(parts[0]) * scale[parts[1]])


def _sample_ray(parent, processes):
    # Navigator starts Ray directly. Its separate --commands probe, the
    # compositor and the movie encoder are outside this measurement.
    try:
        children = (parent / 'task' / parent.name / 'children').read_text().split()
    except OSError:
        return
    for pid in children:
        proc = parent.parent / pid
        try:
            if b'--control-stdin' not in (proc / 'cmdline').read_bytes().split(b'\0'):
                continue
            status = (proc / 'status').read_text().splitlines()
            row = processes.setdefault(pid, dict(pid=int(pid), samples=0, peakRssKiB=None, drmPeaksKiB={}))
            row['samples'] += 1
            for line in status:
                if line.startswith('VmHWM:'):
                    row['peakRssKiB'] = max(row['peakRssKiB'] or 0, int(line.split()[1]))
            _drm_peaks(proc, row['drmPeaksKiB'])
        except OSError:
            continue  # A child may exit during a poll.


@contextmanager
def measure_session(pid, events, *, enabled=True):
    """Record observed Linux VmHWM and sampled DRM counters for each Ray child.

    Covers the session, including startup. A short-lived process or allocations
    after the final poll can be missed. No observed Ray yields an empty list.
    """
    if not enabled:
        yield
        return
    parent = Path('/proc') / str(pid)
    processes = {}
    stop = Event()
    poll_ms = 250

    def monitor():
        while not stop.is_set():
            _sample_ray(parent, processes)
            stop.wait(poll_ms / 1000)

    thread = Thread(target=monitor, daemon=True)
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join()
        for row in processes.values():
            row['drmPeaksKiB'] = list(row['drmPeaksKiB'].values())
        with events.with_suffix('.resources.json').open('x') as stream:
            json.dump(dict(pollMs=poll_ms, ray=list(processes.values())), stream, indent=2)
            stream.write('\n')


def disk_usage(folder):
    """Apparent size and allocated blocks of unique regular files in the output."""
    if not folder.is_dir():
        raise ValueError(f'No journey directory at {folder}')
    seen = set()
    logical = allocated = 0
    for path in folder.rglob('*'):
        info = path.lstat()
        key = info.st_dev, info.st_ino
        if stat.S_ISREG(info.st_mode) and key not in seen:
            seen.add(key)
            logical += info.st_size
            allocated += 512 * info.st_blocks
    return dict(files=len(seen), logicalBytes=logical, allocatedBytes=allocated)


def _handoffs(frames, observations):
    """Bracket the worst renderer interval with its actual movie observations."""
    intervals = []
    gpu = []
    expected = 0
    worst = None
    for (scene, first, start), (other, last, end) in zip(observations, observations[1:]):
        if scene != other:
            continue
        if last <= first:
            raise ValueError('Camera frame numbers must advance within a scene')
        expected += last - first
        rows = frames.get(scene, {})
        previous = rows.get(first, {}).get('handoff-ns')
        for frame in range(first + 1, last + 1):
            row = rows.get(frame, {})
            stamp = row.get('handoff-ns')
            if stamp is not None and previous is not None and stamp > previous:
                ms = (stamp - previous) / 1e6
                intervals.append(ms)
                if 'gpuMs' in row:
                    gpu.append(row['gpuMs'])
                if worst is None or ms > worst['intervalMs']:
                    worst = dict(sceneSerial=scene, recordedFrame=frame, intervalMs=ms,
                                 gpuMs=row.get('gpuMs'), movieFromMs=start, movieToMs=end)
            previous = stamp
    return dict(expected=expected, handoffIntervalMs=_stats(intervals), gpuMs=_stats(gpu), worst=worst)


def analyse(log, clips):
    frames = defaultdict(lambda: defaultdict(dict))
    for line in log:
        if not line.startswith('frame ') or not _frame(frames, line):
            continue
        words = line.split()
        scene = int(words[words.index('scene-serial') + 1])
        frame = int(words[words.index('recorded-frame') + 1])
        for key in ('field-splats', 'small-splats', 'small-meshes', 'handoff-ns'):
            if key in words:
                frames[scene][frame][key] = int(words[words.index(key) + 1])

    result = {}
    for name, clip in clips:
        homes, counts, seen = [], defaultdict(list), set()
        observations = []
        repeats = 0
        for line in clip:
            view = json.loads(line)
            page = view.get('terrain', {}).get('surfaceStream')
            if not page:
                continue
            key = view['sceneSerial'], view['lastRecordedFrame']
            if key in seen:
                repeats += 1
                continue
            seen.add(key)
            observations.append((*key, view.get('timeMs')))
            if page.get('digest') and (not homes or homes[-1] != page['home']):
                homes.append(page['home'])
            for field in ('pending', 'resident', 'failures', 'omitted', 'limited'):
                if field in page:
                    counts[field].append(page[field])
            times = frames.get(key[0], {}).get(key[1], {})
            if 'gpuMs' in times and 'intervalMs' in times:
                for field in ('gpuMs', 'intervalMs', 'field-splats', 'small-splats', 'small-meshes'):
                    if field in times:
                        counts[field].append(times[field])
        if not counts['gpuMs']:
            raise ValueError(f'No paired surface and renderer samples for {name}. Check the session and RAY_LOG_FRAMES.')
        result[name] = dict(samples=len(seen), paired=len(counts['gpuMs']), homes=homes,
                            repeatedSamples=repeats, renderer=_handoffs(frames, observations),
                            metrics={k: _stats(v) for k,v in counts.items()})
    return result


def renderer_lines(path):
    """Preserve event boundaries when the session also recorded structured output."""
    with path.open() as log:
        if path.suffix != '.jsonl':
            yield from log
            return
        for line in log:
            event = json.loads(line)
            if isinstance(event.get('ray'), str):
                yield event['ray']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--disk', type=Path, metavar='FOLDER', help='Measure completed output files only')
    parser.add_argument('log', type=Path, nargs='?', help='Session events (.jsonl) or plain renderer log')
    parser.add_argument('clips', type=Path, nargs='*', help='Camera JSONL files from that session')
    args = parser.parse_args()
    if args.disk:
        if args.log:
            parser.error('--disk takes only a journey directory')
        try:
            print(json.dumps(disk_usage(args.disk), indent=2))
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
        return
    if not args.clips:
        parser.error('Supply a session log and at least one camera JSONL file')

    def streams():
        for path in args.clips:
            with path.open() as clip:
                yield str(path), clip

    print(json.dumps(analyse(renderer_lines(args.log), streams()), indent=2))


if __name__ == '__main__':
    main()

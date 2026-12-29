"""GPU reports arrive late. Match by originating frame and scene."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.region_metrics import _sample_ray, analyse, disk_usage, measure_session, renderer_lines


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
assert out['repeatedSamples'] == 1
assert out['renderer'] == dict(expected=2, handoffIntervalMs=None, gpuMs=None, worst=None)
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


# A slow frame can fall between two recorded samples. Don't bridge a
# missing timestamp or a scene cut, or require delayed GPU feedback for it.
def handoff(scene, frame, ms):
    return record(scene, frame, 1000) + f' handoff-ns {ms * 1000000}'


def camera(scene, frame, ms):
    return json.dumps(dict(json.loads(view(frame)), sceneSerial=scene, timeMs=ms))


timed = [handoff(2, 4, 1), handoff(2, 5, 200), handoff(2, 6, 275), handoff(2, 7, 280),
         record(2, 8, 7700), handoff(2, 9, 430), handoff(1, 1, 2000), handoff(1, 2, 2010)]
movie = [camera(2, 5, 0), camera(2, 5, 40), camera(2, 7, 80), camera(2, 9, 120),
         camera(1, 1, 160), camera(1, 2, 200)]
report = analyse(timed, [('clip', movie)])['clip']
assert report['paired'] == 2 and report['samples'] == 5
delivery = report['renderer']
assert delivery['expected'] == 5
assert delivery['handoffIntervalMs'] == dict(count=3, p50=10, p95=75, maximum=75)
assert delivery['gpuMs']['count'] == 2 and delivery['gpuMs']['maximum'] == 7.7
assert delivery['worst'] == dict(sceneSerial=2, recordedFrame=6, intervalMs=75,
                                 gpuMs=7.7, movieFromMs=0, movieToMs=80)


with TemporaryDirectory() as directory:
    root = Path(directory)
    parent = root / '12'
    (parent / 'task/12').mkdir(parents=True)
    (parent / 'task/12/children').write_text('13 14 15')
    probe = root / '13'
    probe.mkdir()
    (probe / 'cmdline').write_bytes(b'ray\0--commands\0')
    (probe / 'status').write_text('VmHWM: 5000 kB')
    ray = root / '14'
    (ray / 'fdinfo').mkdir(parents=True)
    (ray / 'cmdline').write_bytes(b'ray\0--control-stdin\0coast.scene\0')
    (ray / 'status').write_text('VmRSS: 128 kB\nVmHWM: 512 kB')
    fd = ray / 'fdinfo/7'
    fields = 'drm-pdev: 0000:01:00.0\ndrm-client-id: 4\ndrm-resident-vram: 20 KiB'
    fd.write_text(fields)
    (ray / 'fdinfo/8').write_text(fields)
    rows = {}
    _sample_ray(parent, rows)
    (ray / 'status').write_text('VmHWM: 640 kB')
    fd.write_text(fields.replace('20 KiB', '32 MiB'))
    _sample_ray(parent, rows)
    assert list(rows) == ['14'] and rows['14']['samples'] == 2
    assert rows['14']['peakRssKiB'] == 640
    client, = rows['14']['drmPeaksKiB'].values()
    assert client['drm-resident-vram'] == 32 * 1024

    sampled = Event()

    def poll(pid_path, processes):
        _sample_ray(parent, processes)
        sampled.set()

    with patch('runtime.region_metrics._sample_ray', poll), measure_session(12, root / 'orbit.jsonl'):
        assert sampled.wait(2)
    measured, = json.loads((root / 'orbit.resources.json').read_text())['ray']
    assert measured['peakRssKiB'] == 640 and measured['drmPeaksKiB'] == [client]

    journey = root / 'journey'
    journey.mkdir()
    with measure_session(12, journey / 'orbit.jsonl', enabled=False):
        pass
    assert not list(journey.iterdir())
    (journey / 'outside').symlink_to(parent, target_is_directory=True)
    (journey / 'sample').write_bytes(b'clip')
    (journey / 'copy').hardlink_to(journey / 'sample')
    assert disk_usage(journey) == dict(files=1, logicalBytes=4,
                                       allocatedBytes=512 * (journey / 'sample').stat().st_blocks)

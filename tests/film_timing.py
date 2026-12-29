"""Check that closing a clip waits for the GPU result of its last camera frame."""
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.exploration import Trip


def result(scene, frame):
    line = f'frame 10 1 2 3 4 | gpu-frame {frame} gpu-us 500 scene-serial {scene} recorded-frame 44'
    return (json.dumps(dict(ray=line)) + '\n').encode()


with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    events, camera = folder / 'session.jsonl', folder / 'stand-123.jsonl'
    camera.write_text('{"sceneSerial":2,"lastRecordedFrame":38}\n{"sceneSerial":2,"lastRecordedFrame":41}\n')
    events.write_bytes(result(2, 41))
    trip = Trip(None, folder, tmp, None)
    trip.proc = Mock()
    trip.proc.poll.return_value = None
    with events.open('rb') as trip.events, events.open('ab', buffering=0) as writer:
        start = trip.events.seek(0, 2)
        writer.write(result(1, 41) + result(2, 38) + result(2, 41)[:8])
        # The last GPU result arrives in two writes. Ignore a reused frame
        # number in another scene, and leave the session cursor untouched.
        def finish(_):
            writer.write(result(2, 41)[8:])

        with patch('runtime.exploration.time.sleep', side_effect=finish) as wait:
            trip.finish_timing(camera, start)
            wait.assert_called_once()
        assert trip.events.tell() == start
        # A missing measurement may time out but must never be synthesized.
        before = events.read_bytes()
        with patch('runtime.exploration.time.monotonic', side_effect=[0, 3]):
            trip.finish_timing(camera, len(before))
        assert events.read_bytes() == before

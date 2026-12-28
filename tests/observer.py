"""Exercise session policy without waiting for graphics or touching user settings."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import select
import subprocess as sp
from tempfile import TemporaryDirectory
import time

app = Path(__file__).resolve().parents[1] / 'splat'

viewer = r'''#!/usr/bin/env python3
import base64, json, sys
from pathlib import Path
if '--commands' in sys.argv:
    print("  view-sample\n  restore-view TOKEN\n  viewpoint PLACE")
    sys.exit()
if '--forms' in sys.argv:
    print("planet seed landforms sea snow bare ice\nsun azimuth elevation toward\ndistant at r axis turn color light picture rings\nfar-lights\nsurface-gravity")
    sys.exit()
if '--control-stdin' not in sys.argv:
    sys.exit()
file = sys.argv[-1]
if file == 'broken':
    sys.exit(1)
sample = dict(sample='rendered', lastRecordedFrame=8, timeSeconds=14, paused=True,
              frame='scene', position=[1,2,3], target=[0,0,0], up=[0,1,0], forward=[0,0,-1])
print("Opening " + file, flush=True)
for row in sys.stdin:
    cmd = json.loads(row)
    if cmd[0] == 'is-the-scene-there':
        print("Rejected scene command: There is no command is-the-scene-there.", flush=True)
    if cmd[0] == 'view-sample':
        print(json.dumps(dict(sample,scene=file)), flush=True)
    if cmd[0] == 'restore-view':
        assert json.loads(base64.urlsafe_b64decode(cmd[1]+'==')) == sample
        print("Ray restored view", flush=True)
'''


@contextmanager
def session(*args, home='190'):
    cmd = [app, *([home] if home else []), '--window', '/bin/true', '--ray', root / 'viewer', '--scenes', root / 'scenes',
           '--settings', root / 'private', '--json', *args]
    with sp.Popen(cmd, stdin=sp.PIPE, stdout=sp.PIPE, bufsize=0,
                  env=dict(os.environ, XDG_RUNTIME_DIR=str(root))) as proc:
        data = b''

        def wait(key, value):
            nonlocal data
            until = time.monotonic() + 15
            while time.monotonic() < until:
                if b'\n' not in data:
                    if not select.select([proc.stdout], [], [], .2)[0]:
                        continue
                    chunk = os.read(proc.stdout.fileno(), 65536)
                    if not chunk:
                        break
                    data += chunk
                    continue
                row, data = data.split(b'\n', 1)
                event = json.loads(row)
                if event.get("refused") and "broken" not in args:
                    raise AssertionError(event["refused"])
                if event.get(key) == value:
                    return event
            raise AssertionError((key, value, args, proc.poll()))

        try:
            yield wait
            proc.stdin.write(b'quit yes\n')
            assert proc.wait(timeout=6) == 0
        finally:
            if proc.poll() is None:
                proc.kill()


with TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / 'scenes').mkdir()
    parts = Path(os.getenv('SPLATIVERSE_PARTS', app.parent.parent))
    scenes = Path(os.getenv('SCENES', parts / 'ray/scenes'))
    (root / 'scenes/planet').symlink_to((scenes / 'planet').resolve(), target_is_directory=True)
    (root / 'viewer').write_text(viewer)
    (root / 'viewer').chmod(0o700)
    scene = root / 'scenes' / 'studio.scene'
    scene.write_text('local test')
    with session('--scene', scene) as wait:
        wait('said', 'Ray shows studio.')
    checkpoint, = (root / 'private').glob('sessions/*/session.json')
    good = checkpoint.read_bytes()
    assert json.loads(good)['anchor'] == dict(kind='scene', path='studio.scene')
    with session() as wait:
        assert wait('changed', 'checkpoint')['to']['status'] == 'restoring'
        assert wait('changed', 'checkpoint')['to']['status'] == 'restored'
    assert checkpoint.read_bytes() == good
    with session('--scene', 'broken') as wait:
        wait('changed', 'running')
        assert wait('changed', 'running')['to'] is False
    assert checkpoint.read_bytes() == good
    with session('--no-session') as wait:
        wait('said', 'Ray shows p12.')
    assert checkpoint.read_bytes() == good
    scene.write_text('different revision')
    with session() as wait:
        wait('from', 'session')
        wait('said', 'Ray shows p12.')
    assert checkpoint.read_bytes() == good
    checkpoint.write_bytes(b'{"partial":')
    with session() as wait:
        wait('from', 'session')
        wait('said', 'Ray shows p12.')
    assert checkpoint.read_bytes() == b'{"partial":'
    with session('--fresh') as wait:
        wait('said', 'Ray shows p12.')
    assert json.loads(checkpoint.read_bytes())['anchor']['body'] == 'p12'
    print('Scene restore, explicit launch, failed load, revision, damaged checkpoint and fresh start passed.')

    # A private orbit pin chooses the generated home. Restore its own observer
    # on both restarts, even when that observer is in a standalone scene.
    generator = parts / 'bodies/build/bin/system'
    pin = root / 'private/startup.json'
    opening = dict(version=1, profile='local', seed='17305', body='p2', view='orbit', parts=[],
                   generatorSha256=hashlib.sha256(generator.read_bytes()).hexdigest())
    pin.write_text(json.dumps(opening))
    with session('--scene', scene, home='17305') as wait:
        wait('said', 'Ray shows studio.')
    generated, = [p for p in (root / 'private').glob('sessions/*/session.json') if p != checkpoint]
    saved = generated.read_bytes()
    for _ in range(2):
        with session(home=None) as wait:
            assert wait('changed', 'checkpoint')['to']['status'] == 'restoring'
            assert wait('changed', 'checkpoint')['to']['status'] == 'restored'
    with session('--no-session', home=None) as wait:
        wait('said', 'Ray shows p2.')
    pin.unlink()
    with session('--no-session', home=None) as wait:
        wait('said', 'Ray shows p12.')
    assert generated.read_bytes() == saved
    print('Pinned observer resumed twice, --no-session opened its orbit and clearing restored the default.')

"""Check the orbit detector without starting Ray or opening a display."""
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.ray_controls import verify

first = dict(frameNumber=0, body='p8', bodyCenter=[1, 2, 3], position=[101, 2, 3],
             pointer='picker', address='a', forward=[-1, 0, 0])
turn = dict(first, frameNumber=1, pointer='look', position=[1, 102, 3], forward=[0, -1, 0], address='b')
final = dict(turn, frameNumber=2, pointer='picker')

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    (folder / 'controls-test.mp4').write_bytes(b'fixture')

    def visit(*rows):
        with (folder / 'controls-test.jsonl').open('w') as stream:
            for pose in rows:
                print(json.dumps(pose), file=stream)
        verify(folder, final)

    visit(first, turn, final)
    for wrong in (dict(turn, position=first['position']), dict(turn, position=[1, 150, 3]),
                  dict(turn, body='p4'), dict(turn, pointer='picker')):
        try:
            visit(first, wrong, final)
        except ValueError:
            continue
        raise AssertionError(f'Should reject {wrong}')

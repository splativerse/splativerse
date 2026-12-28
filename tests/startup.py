"""Check which launchers are allowed to choose an initial view."""
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

splat = Path(__file__).resolve().parents[1] / 'splat'


def command(*args):
    with patch.object(sys, 'argv', [str(splat), *args]), patch.dict('os.environ'), patch('os.execv') as run:
        runpy.run_path(str(splat), run_name='__main__')
        run.assert_called_once()
        return run.call_args.args[1]


for system, body in [('190', 'p12'), ('278', 'p4'), ('1797', 'p4')]:
    default = command(system)
    assert '--navigator' in default and default.count('--start-orbit') == 1
    assert default[default.index('--shown') + 1] == body
    browse = command(system, '--browse')
    assert '--navigator' in browse and '--start-orbit' not in browse and '--browse' not in browse

for args in (['--terminal'], ['--headless', '--socket', 'example'], ['--scene', 'test.scene'],
             ['--scene=test.scene'], ['--resume'], ['--run', 'explorer', '--exit-after']):
    assert '--start-orbit' not in command('190', *args), args

for source in ('kinds', 'sun', '42', 'custom.jsonl'):
    assert '--start-orbit' not in command(source)
    assert command(source).count('--restore') == 1
    assert '--restore' not in command(source, '--browse')
    assert '--restore' not in command(source, '--no-session')
    assert '--restore' not in command(source, '--scene', 'cornell')
assert '--start-orbit' in command('190','--fresh')
assert '--restore' in command('190','--terminal','--restore')
print('Kept orbits, browse mode and caller-selected starts passed.')

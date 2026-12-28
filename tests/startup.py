"""Check which launchers are allowed to choose an initial view."""
from contextlib import redirect_stderr
import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import runpy
import sys
from unittest.mock import patch

splat = Path(__file__).resolve().parents[1] / 'splat'
sys.path.insert(0, str(splat.parent))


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


with TemporaryDirectory() as tmp, patch.dict('os.environ', SPLATIVERSE_SETTINGS=tmp, SPLATIVERSE_PARTS=tmp):
    private = Path(tmp)
    generator = private / 'bodies/build/bin/system'
    generator.parent.mkdir(parents=True)
    generator.write_text('''#!/usr/bin/env python3
import json, sys
assert sys.argv[2:6] == ['--with','climate','--with','places']
print(json.dumps(dict(id='star',kind='star',seed=int(sys.argv[1]))))
print(json.dumps(dict(id='p2',kind='planet')))
print(json.dumps(dict(id='b1',kind='belt')))
if sys.argv[6:] == ['--with','companions']:
    print(json.dumps(dict(id='p2.m1',kind='moon')))
''')
    generator.chmod(0o700)
    pin = private / 'startup.json'
    home = dict(version=1, profile='local', seed='190', body='p2', view='orbit',
                generatorSha256=hashlib.sha256(generator.read_bytes()).hexdigest())
    default = command()
    assert default == command('190') and default[1].name == 'kept-190.jsonl'
    pin.write_text(json.dumps(home))
    ordinary = command()
    assert ordinary[1] == '190' and ordinary[ordinary.index('--shown')+1] == 'p2'
    assert '--start-orbit' in ordinary and '--fresh' not in ordinary
    assert command('190') == default
    for flag in ('--no-session', '--restore', '--fresh'):
        launch = command(flag)
        assert flag in launch and launch[1] == '190' and '--start-orbit' in launch
    for args in (['--browse'], ['--terminal'], ['--headless', '--socket', 'example']):
        launch = command(*args)
        assert launch[1] == '190' and '--start-orbit' not in launch
    for args in (['--scene', 'test.scene'], ['--resume'], ['--run', 'explorer']):
        assert command(*args)[1] == default[1]
    direct = command('--shown', 'p5', '--start-orbit')
    assert direct[1] == default[1] and direct.count('--shown') == 1 and '--fresh' in direct
    assert command('--settings', private.as_posix() + '/other')[1] == default[1]
    pin.write_text(json.dumps(dict(home, body='p2.m1', parts=['companions'])))
    assert '--with=companions' in command()
    assert command('--with', 'companions')[1] == '190'

    def rejected(reason, *args):
        original = pin.read_bytes()
        log = io.StringIO()
        with redirect_stderr(log):
            result = command(*args)
        assert result[1] == default[1] and reason in log.getvalue(), log.getvalue()
        assert pin.read_bytes() == original
        return result

    assert '--with=other' in rejected('--with', '--with', 'other')
    rejected('profile', '--profile', 'alternate')
    for edits, reason in ((dict(body='p99'), 'p99'), (dict(body='b1'), 'planet or moon'),
                          (dict(seed='-1'), 'seed'), (dict(seed=str(2**64)), 'seed'),
                          (dict(version=2), 'format'), (dict(body='p2 orbit'), 'body ID'),
                          (dict(parts=['--rules']), 'parts'), (dict(generatorSha256='0'*64), 'changed')):
        pin.write_text(json.dumps(dict(home, **edits)))
        rejected(reason)
    pin.write_text('{')
    rejected('skipping startup pin')
    pin.write_text(json.dumps(home))
    generator.unlink()
    rejected('unavailable')
    pin.unlink()
    assert command() == default
    print('Pin precedence, generated 190, parts, stale or invalid target and missing generator passed.')

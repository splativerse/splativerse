"""Exercise graph probe bounds and the installed authored scene lookup."""
import os
from pathlib import Path
import signal
import sys
import unittest
from unittest.mock import patch

app = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(app))
from runtime.module_probe import check_scene, run_json
from runtime.profiles import selection


def python(code):
    return [Path(sys.executable), '-c', code]


class ModuleProbe(unittest.TestCase):
    def test_local(self):
        parts = Path(os.environ.get('SPLATIVERSE_PARTS', app.parent))
        command = selection('local', parts)
        self.assertEqual(run_json([*command, '--schema'])['module'], 'scene')
        self.assertEqual(check_scene(command), dict(id='cornell', asset='showcase/cornell',
                                                   origin='stated', format='latentverse.observation/1'))

    def test_false_scene_claims(self):
        source = dict(format='latentverse.observation/1', id='cornell', kind='scene', parent='world',
                      property='asset', value='showcase/cornell', origin='stated')
        path = [dict(id='world', kind='frame'), dict(id='cornell', kind='scene')]
        for reply in [dict(source=dict(source, value='showcase/minimal'), path=path),
                      dict(source=dict(source, origin='derived'), path=path),
                      dict(source=source, path=path[::-1]), dict(source=None)]:
            with self.subTest(reply=reply), patch('runtime.module_probe.run_json', return_value=reply):
                with self.assertRaisesRegex(ValueError, 'Cornell'):
                    check_scene(['scene'])

    def test_literal_argv_and_empty_stdin(self):
        code = 'import json,sys; print(json.dumps(dict(arg=sys.argv[1], data=sys.stdin.read())))'
        literal = 'a b $HOME *'
        self.assertEqual(run_json([*python(code), literal]), dict(arg=literal, data=''))

    def test_missing_executable_or_input(self):
        missing = app / 'no-such-probe'
        with self.assertRaisesRegex(ValueError, 'cannot run probe'):
            run_json([missing])
        with self.assertRaisesRegex(ValueError, 'cannot run probe'):
            run_json(python("print('{}')"), source=missing)

    def test_invalid_reply(self):
        for data in [b'', b'{}{}', b'[]', b'{"n":NaN}', b'{"n":1e999}', b'{"s":"\xff"}', b'[' * 2000]:
            with self.subTest(data=data), self.assertRaisesRegex(ValueError, 'JSON'):
                run_json(python(f'import sys; sys.stdout.buffer.write({data!r})'))

    def test_failure_even_with_json(self):
        code = "import sys; print('{}'); print('bad input', file=sys.stderr); sys.exit(4)"
        with self.assertRaisesRegex(ValueError, 'status 4 .*bad input'):
            run_json(python(code))

    def test_combined_limit(self):
        command = python("import sys; print('{}'); sys.stderr.write('ok')")
        self.assertEqual(run_json(command, limit=5), {})
        with self.assertRaisesRegex(ValueError, 'exceeded 4 bytes'):
            run_json(command, limit=4)
        for fd in (1, 2):
            with self.subTest(fd=fd), self.assertRaisesRegex(ValueError, 'exceeded'):
                run_json(python(f"import os; os.write({fd}, b'x' * 1000000)"), limit=65536)

    def test_timeout_reaps_child_even_after_eof(self):
        for setup in ('', 'os.close(1); os.close(2);'):
            code = f'import os,time; {setup} time.sleep(3)'
            with self.subTest(setup=setup), patch('os.killpg', wraps=os.killpg) as kill:
                with self.assertRaisesRegex(ValueError, 'timed out'):
                    run_json(python(code), timeout=0.15)
                kill.assert_called_once()
                pid, stop = kill.call_args.args
                self.assertEqual(stop, signal.SIGKILL)
                with self.assertRaises(ChildProcessError):
                    os.waitpid(pid, os.WNOHANG)


if __name__ == '__main__':
    unittest.main()

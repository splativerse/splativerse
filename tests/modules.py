"""End-to-end checks for read-only discovery, registration and observations."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

app = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(app))
from runtime.module_probe import check_sample
from runtime.modules import inspect_selection


def module(*args, parts=None, reject=False, text=False):
    env = dict(os.environ, DISPLAY='', WAYLAND_DISPLAY='', RAY='/missing-ray')
    env.pop('SPLATIVERSE_TERRAIN_PROBE', None)
    if parts:
        env['SPLATIVERSE_PARTS'] = str(parts)
    command = [app / 'splat', 'module', *args]
    if not text:
        command.append('--json')
    proc = subprocess.run(command, env=env, capture_output=True, text=True,
                          timeout=15, stdin=subprocess.DEVNULL)
    if bool(proc.returncode) != reject or proc.stderr:
        raise AssertionError(proc)
    if text:
        return proc.stdout
    result = json.loads(proc.stdout)
    if result['format'] != 'splat.module/1' or ('error' in result) != reject:
        raise AssertionError(result)
    return result


class Modules(unittest.TestCase):
    @patch('runtime.modules.run_json')
    def test_named_capability_uses_declared_owner(self, run):
        forms = [dict(name='mesh', fields=['vertices'])]
        run.return_value = dict(format='latentverse.schema/1', module='sample', version=1,
                                root=dict(kind='planet', id='p'), kinds=['planet'],
                                properties=[], edges=[], providers=[],
                                extensions=[dict(name='x.compute', requires=[])],
                                capabilities=[dict(provider='x.compute', forms=forms),
                                              dict(provider='other.compute', forms=forms)])
        profile = dict(graph='bodies.sample', modules=['shader-x'])
        for owner in ('x.compute', 'other.compute'):
            report = inspect_selection(profile, ['sample'], 'capabilities', owner)
            row, = report['items']
            self.assertEqual((row['role'], row['id']), ('capability', owner))
            self.assertEqual(row['capabilities']['forms'], forms)
            self.assertEqual(report['observation'], 'untested')
            self.assertIsNone(report['active'])
        row, = inspect_selection(profile, ['sample'], 'dependencies', 'x.compute')['items']
        self.assertEqual(row['role'], 'extension')
        with self.assertRaisesRegex(ValueError, 'no observation fixture'):
            inspect_selection(profile, ['sample'], 'test', 'x.compute')
        with self.assertRaisesRegex(ValueError, 'not selected or registered'):
            inspect_selection(profile, ['sample'], 'capabilities', 'compute')

    def test_discovery_does_not_imply_active_use(self):
        report = module('list')
        self.assertEqual(report['graph'], 'latentverse.scene')
        self.assertEqual(report['registration'], 'passed')
        self.assertEqual(report['observation'], 'untested')
        self.assertIsNone(report['active'])
        self.assertEqual(module('verify', '--all')['evidence']['asset'], 'showcase/cornell')

    def test_atlas_subsets(self):
        for profile in ('planet', 'atlas'):
            rows = module('--profile', profile, 'dependencies', 'bodies.planets')['items']
            self.assertEqual(len(rows), 1)
            self.assertTrue(rows[0]['selected'])
            self.assertIn('scene', [r['kind'] for r in rows[0]['requires']])
            self.assertEqual(module('verify', '--all', '--profile', profile)['evidence']['children'], 0)
        module('info', 'bodies.planets', reject=True)
        module('test', 'bodies.planets', '--profile', 'planet', reject=True)

    def test_region_inventory(self):
        report = module('list', '--profile', 'region')
        self.assertEqual(report['items'][0]['capabilities']['providers'],
                         sum(r['role'] == 'provider' for r in report['items']))
        self.assertIn('selector', {r['role'] for r in report['items']})
        self.assertLess(len(module('list', '--profile', 'region', text=True).splitlines()), 8)
        self.assertIn('bodies.height', module('list', '--profile', 'region', '-v', text=True))
        row, = module('capabilities', 'bodies.height', '--profile', 'region')['items']
        self.assertTrue(row['revision'])
        self.assertEqual(row['capabilities']['unit'], 'm')

    def test_zero_and_unknown_are_distinct(self):
        result = module('verify', '--all', '--profile', 'region')
        readings = result['evidence']['readings']
        self.assertEqual(readings['bodies.sea-covered']['status'], 'available')
        self.assertEqual(readings['bodies.sea-covered']['value'], 0)
        self.assertEqual(readings['bodies.loose-depth']['status'], 'unknown')
        self.assertIsNone(readings['bodies.loose-depth']['value'])
        self.assertTrue(readings['bodies.loose-depth']['reason'])
        selected = module('test', 'bodies.height', '--profile', 'region')
        self.assertEqual(list(selected['evidence']['readings']), ['bodies.height'])

    def test_broken_observation(self):
        provider = dict(name='bodies.height', revision='1', unit='m')
        item = dict(provider='bodies.height', revision='1', unit='m', status='available', value=100)
        for change in (dict(unit='km'), dict(value=0), dict(status='missing'), dict(revision='2')):
            response = dict(frame='gallery', radius=0,
                            targets=[{'id': 'satellite', 'bodies.height': dict(item, **change)}])
            with self.subTest(change=change), patch('runtime.module_probe.run_json', return_value=response):
                with self.assertRaisesRegex(ValueError, 'bodies.height'):
                    check_sample(['sample'], [provider])

    def test_missing_and_falsely_advertised_inputs(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertIn('scene', module('list', parts=root, reject=True)['error'])
            exe = Path(root) / 'latentverse/build/scene'
            exe.parent.mkdir(parents=True)
            exe.write_text("#!/bin/sh\necho '{}'\n")
            exe.chmod(0o755)
            self.assertIn('invalid registration', module('check', 'latentverse.scene',
                                                          parts=root, reject=True)['error'])
            profile = Path(root) / 'bad.json'
            profile.write_text(json.dumps(dict(graph='/bin/echo', modules=[])))
            self.assertIn('unknown graph provider', module('list', '--profile', profile,
                                                            parts=root, reject=True)['error'])


if __name__ == '__main__':
    unittest.main()

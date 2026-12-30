"""Exercise real graph processes across isolated profile changes and failed restores."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

APP = Path(__file__).resolve().parents[1]
PARTS = Path(os.environ.get('SPLATIVERSE_PARTS', APP.parent))


class Lifecycle(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.profile = self.root / 'selection.json'
        self.env = dict(os.environ, DISPLAY='', WAYLAND_DISPLAY='')
        for key in ('SPLATIVERSE_INSTALLATIONS', 'SPLATIVERSE_TERRAIN_PROBE'):
            self.env.pop(key, None)

    def cli(self, *args, reject=False):
        p = subprocess.run([APP / 'splat', *args], env=self.env, text=True, timeout=15,
                           stdin=subprocess.DEVNULL, capture_output=True)
        self.assertEqual(bool(p.returncode), reject, (p.stdout[:300], p.stderr))
        self.assertNotIn('Traceback', p.stderr)
        if args[0] == 'module':
            self.assertFalse(p.stderr)
            result = json.loads(p.stdout)
            self.assertEqual('error' in result, reject)
            return result
        return p.stderr if reject else json.loads(p.stdout)

    def edit(self, *args, **kw):
        return self.cli('module', *args, '--json', '--profile', self.profile, **kw)

    def pin(self, name, *args, **kw):
        return self.cli('module', 'pin', '--profile', name, '--output', self.profile,
                        '--json', *args, **kw)

    def test_preview_change_and_restore(self):
        world = APP / 'worlds/anchored.jsonl'
        source = ('--world', world)
        query = ('graph', '--profile', self.profile, *source, '--sample',
                 'gallery', '0', '0', '0', '0', '0', 'satellite')
        self.pin('region', *source, '--dry-run')
        self.assertFalse(self.profile.exists())
        self.pin('region', *source)
        original = self.profile.read_bytes()
        first = self.cli(*query)
        change = ('disable', 'bodies.biosphere', *source)
        plan = self.edit(*change, '--dry-run')
        self.assertTrue(plan['removed'])
        self.assertEqual(original, self.profile.read_bytes())
        saved = self.edit(*change)
        self.assertEqual(saved['removed'], plan['removed'])
        self.assertNotEqual(first, self.cli(*query))
        self.assertEqual(self.edit('rollback', *source)['added'], saved['removed'])
        self.assertEqual(first, self.cli(*query))
        self.edit(*change)
        self.edit('enable', 'bodies.biosphere', *source)
        self.assertEqual(first, self.cli(*query))

    def test_dependent_world_and_unknown_selector(self):
        world = self.root / 'world.jsonl'
        world.write_text('{"id":"home","kind":"planet"}\n')
        self.pin('atlas', '--world', world)
        original = self.profile.read_bytes()
        for action, name in [('disable', 'bodies.planets'), ('enable', 'bodies.invalid')]:
            self.edit(action, name, '--world', world, reject=True)
            self.assertEqual(original, self.profile.read_bytes())
        self.assertEqual(self.cli('graph', '--profile', self.profile, '--world', world,
                                  '--path', 'home')[-1]['kind'], 'planet')

    def test_world_drift_is_not_an_update(self):
        world = self.root / 'world.jsonl'
        shutil.copyfile(APP / 'worlds/showcase.jsonl', world)
        self.pin('local', '--world', world)
        original = self.profile.read_bytes()
        self.cli('graph', '--profile', self.profile, '--resolve', 'cornell', reject=True)
        world.write_bytes(world.read_bytes() + b'\n')
        message = self.cli('graph', '--profile', self.profile, '--world', world, '--resolve',
                           'cornell', reject=True)
        self.assertIn('worldSha256', message)
        self.edit('update', 'latentverse.scene', '--world', world, reject=True)
        self.assertEqual(original, self.profile.read_bytes())

    def test_incompatible_build_and_rollback(self):
        self.pin('local')
        original = self.profile.read_bytes()
        executable = self.root / 'renamed'
        manifest = self.root / 'host.json'
        manifest.write_text(json.dumps({'format': 'splat.installations/1',
                                        'graphs': {'latentverse.scene': {'executable': 'renamed'}}}))
        self.env['SPLATIVERSE_INSTALLATIONS'] = str(manifest)
        executable.write_text('#!/bin/sh\necho "{}"\n')
        executable.chmod(0o700)
        self.assertIn('executableSha256', self.edit('list', reject=True)['error'])
        self.edit('update', 'latentverse.scene', reject=True)
        self.assertEqual(original, self.profile.read_bytes())
        # Identical resolver behaviour behind a different trusted executable.
        executable.write_text(f'#!/bin/sh\nexec "{PARTS}/latentverse/build/scene" "$@"\n')
        self.edit('update', 'latentverse.scene')
        self.edit('verify', '--all')
        self.edit('rollback', reject=True)
        self.env.pop('SPLATIVERSE_INSTALLATIONS')
        self.edit('rollback')
        self.assertEqual(json.loads(original)['current'], json.loads(self.profile.read_bytes())['current'])

    def test_unmanaged_files_are_preserved(self):
        self.profile.write_text('{"graph":"bodies.atlas","modules":["bodies.planets"]}')
        prior = self.profile.read_bytes()
        self.pin('local', reject=True)
        self.edit('disable', 'bodies.planets', reject=True)
        self.edit('rollback', reject=True)
        self.assertEqual(prior, self.profile.read_bytes())


if __name__ == '__main__':
    unittest.main()

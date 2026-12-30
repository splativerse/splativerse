"""Exercise profile pins with local files and no graph processes."""
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.profile_pin import fingerprint, require_pin


class ProfilePin(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.program = self.root / 'sample'
        self.program.write_bytes(b'program')
        self.command = [self.program, '--with=air', '--with=land']
        self.world = self.root / 'world'
        self.world.write_bytes(bytes(range(256)) * 2048 + b'\r\n')
        self.probe = self.root / 'wind_fetch'
        self.probe.write_bytes(b'probe')
        environment = patch.dict(os.environ, SPLATIVERSE_TERRAIN_PROBE=str(self.probe))
        environment.start()
        self.addCleanup(environment.stop)

    def sample(self):
        return fingerprint(self.command, graph='bodies.sample', world=self.world)

    def test_contents_and_order_survive_relocation(self):
        saved = self.sample()
        self.assertEqual(saved, dict(graph='bodies.sample', argv=['--with=air', '--with=land'],
                                     executableSha256=hashlib.sha256(b'program').hexdigest(),
                                     worldSha256=hashlib.sha256(self.world.read_bytes()).hexdigest(),
                                     terrainProbeSha256=hashlib.sha256(b'probe').hexdigest()))
        self.command[0] = self.program.rename(self.root / 'other')
        self.world = self.world.rename(self.root / 'copy')
        require_pin(saved, self.sample())
        self.command[1:] = reversed(self.command[1:])
        with self.assertRaisesRegex(ValueError, 'argv changed'):
            require_pin(saved, self.sample())

    def test_changed_contents(self):
        for path, key in [(self.program, 'executableSha256'), (self.world, 'worldSha256'),
                          (self.probe, 'terrainProbeSha256')]:
            with self.subTest(key=key):
                saved = self.sample()
                path.write_bytes(path.read_bytes() + b'!')
                with self.assertRaisesRegex(ValueError, key + ' changed'):
                    require_pin(saved, self.sample())

    def test_optional_inputs(self):
        saved = self.sample()
        with self.assertRaisesRegex(ValueError, 'missing pinned worldSha256'):
            require_pin(saved, fingerprint(self.command, graph='bodies.sample'))
        for probe in ('', None):
            with self.subTest(probe=probe):
                if probe is None:
                    del os.environ['SPLATIVERSE_TERRAIN_PROBE']
                else:
                    os.environ['SPLATIVERSE_TERRAIN_PROBE'] = probe
                bare = self.sample()
                self.assertNotIn('terrainProbeSha256', bare)
                with self.assertRaisesRegex(ValueError, 'missing pinned terrainProbeSha256'):
                    require_pin(saved, bare)
                with self.assertRaisesRegex(ValueError, 'pin missing terrainProbeSha256'):
                    require_pin(bare, saved)

    def test_only_sample_uses_probe(self):
        self.probe.unlink()
        for graph in ('latentverse.scene', 'bodies.atlas'):
            pin = fingerprint([self.program], graph=graph)
            self.assertEqual(set(pin), {'graph', 'argv', 'executableSha256'})
        with self.assertRaisesRegex(ValueError, 'terrain probe'):
            self.sample()

    def test_unreadable_inputs(self):
        with self.assertRaisesRegex(ValueError, 'world'):
            fingerprint(self.command, graph='bodies.sample', world=self.root)
        self.program.unlink()
        with self.assertRaisesRegex(ValueError, 'graph executable'):
            self.sample()

    def test_pin_cannot_supply_paths(self):
        saved = self.sample()
        with self.assertRaisesRegex(ValueError, 'missing pinned path'):
            require_pin(dict(saved, path=str(self.root / 'untrusted')), saved)
        with self.assertRaisesRegex(ValueError, 'pin missing executableSha256'):
            require_pin(dict(graph=saved['graph'], argv=saved['argv']), saved)


if __name__ == '__main__':
    unittest.main()

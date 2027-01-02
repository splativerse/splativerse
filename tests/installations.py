"""Check trusted graph installation selection and renamed provider programs."""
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
from runtime.installations import atlas_world, body_tools, executable, height_provider


class Installations(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.manifest = self.root / 'sources.json'
        self.parts = self.root / 'empty'
        env = patch.dict(os.environ, SPLATIVERSE_INSTALLATIONS=str(self.manifest))
        env.start()
        self.addCleanup(env.stop)

    def install(self, graphs, **options):
        self.manifest.write_text(json.dumps(dict(format='splat.installations/1', graphs=graphs, **options)))

    def test_body_tools_independent_directories(self):
        source = self.root / 'provider sources'
        binaries = self.root / 'tools'
        source.mkdir()
        binaries.mkdir()
        self.install({}, bodyTools=dict(source=source.name, bin=str(binaries)))
        self.assertEqual(body_tools(self.parts), (source, binaries))

        # Capture the launcher's arguments without starting Navigator or Ray.
        line = self.parts / 'navigator/build/bin/ray_line'
        line.parent.mkdir(parents=True)
        line.write_text('#!/usr/bin/env python3\nimport json, os, sys\n'
                        'print(json.dumps([sys.argv[1:], os.environ["SPLATIVERSE_REGION_WORKER"]]))\n')
        line.chmod(0o755)
        env = dict(os.environ, SPLATIVERSE_PARTS=str(self.parts))
        args, worker = json.loads(subprocess.check_output(
            [app / 'splat', '190', '--no-session', '--no-prefetch'], env=env, timeout=5))
        self.assertEqual(args[0], str(source / 'system/kept-190.jsonl'))
        self.assertEqual(args[args.index('--generator') + 1], str(binaries / 'system'))
        self.assertEqual(worker, str(binaries.resolve() / 'looks'))

    def test_attached_navigator_and_delayed_start_use_selected_tools(self):
        from runtime.clients import attach
        from runtime.startup import delayed_generator
        binaries = self.root / 'selected tools'
        binaries.mkdir()
        self.install({}, bodyTools=dict(source='.', bin=binaries.name))
        with patch('os.execv') as launch:
            attach(self.parts, ['test-socket'])
        args = launch.call_args.args[1]
        self.assertEqual(args[args.index('--regions') + 1], binaries / 'regions')
        with patch.dict(os.environ, SPLATIVERSE_PARTS=str(self.parts)):
            wrapper = delayed_generator(app / 'splat', self.root, 0)
        self.assertIn(str(binaries / 'system'), wrapper.read_text())

    def test_body_tools_defaults(self):
        expected = self.parts / 'bodies', self.parts / 'bodies/build/bin'
        self.install({'latentverse.scene': dict(executable=sys.executable)})
        self.assertEqual(body_tools(self.parts), expected)
        del os.environ['SPLATIVERSE_INSTALLATIONS']
        self.assertEqual(body_tools(self.parts), expected)

    def test_optional_height_library(self):
        self.install({}, bodyTools=dict(source='.', bin='.'))
        self.assertIsNone(height_provider())
        for bad in ('', [], 'bad\0path', '.', 'missing'):
            self.install({}, bodyTools=dict(source='.', bin='.', heightProvider=bad))
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'bodyTools heightProvider'):
                height_provider()
        library = self.root / 'height provider.so'
        library.touch()
        self.install({}, bodyTools=dict(source='.', bin='.', heightProvider=library.name))
        line = self.parts / 'navigator/build/bin/ray_line'
        line.parent.mkdir(parents=True)
        line.write_text('#!/usr/bin/env python3\nimport os\nprint(os.environ["SPLATIVERSE_HEIGHT_PROVIDER"])\n')
        line.chmod(0o755)
        env = dict(os.environ, SPLATIVERSE_PARTS=str(self.parts))
        env.pop('SPLATIVERSE_HEIGHT_PROVIDER', None)
        for override, expected in [(None, str(library.resolve())), ('', ''), ('/other.so', '/other.so')]:
            if override is not None:
                env['SPLATIVERSE_HEIGHT_PROVIDER'] = override
            result = subprocess.check_output([app / 'splat', '190', '--no-session', '--no-prefetch'],
                                             text=True, env=env, timeout=5)
            self.assertEqual(result.rstrip(), expected)

    def test_body_tools_requires_both_directories(self):
        for invalid in [None, [], {}, dict(source='.'), dict(bin='.'),
                        dict(source='.', bin='.', command='other'), dict(source=' ', bin='.'),
                        dict(source='.', bin=['.']), dict(source='.', bin='bad\0path')]:
            self.install({}, bodyTools=invalid)
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, 'bodyTools'):
                body_tools(self.parts)

    def test_body_tools_never_substitutes_missing_directories(self):
        (self.parts / 'bodies/build/bin').mkdir(parents=True)
        for field in ('source', 'bin'):
            for path in ('missing', self.manifest.name):
                tools = dict(source='.', bin='.')
                tools[field] = path
                self.install({}, bodyTools=tools)
                with self.subTest(tools=tools), self.assertRaisesRegex(ValueError, f'bodyTools {field}'):
                    body_tools(self.parts)

    def test_defaults_require_unset_variable(self):
        os.environ['SPLATIVERSE_INSTALLATIONS'] = ''
        with self.assertRaises(ValueError):
            executable(self.parts, 'bodies.sample')
        del os.environ['SPLATIVERSE_INSTALLATIONS']
        for graph, path in [('latentverse.scene', 'latentverse/build/scene'),
                            ('bodies.atlas', 'bodies/build/bin/atlas'),
                            ('bodies.sample', 'bodies/build/bin/sample')]:
            self.assertEqual(executable(self.parts, graph), self.parts / path)
        self.assertEqual(atlas_world(self.parts), self.parts / 'bodies/atlas/example.jsonl')
        with self.assertRaisesRegex(ValueError, 'unknown graph'):
            executable(self.parts, sys.executable)

    def test_partial_installation_never_falls_back(self):
        self.install({'bodies.atlas': {'executable': sys.executable}})
        self.assertEqual(executable(self.parts, 'bodies.atlas'), Path(sys.executable))
        with self.assertRaisesRegex(ValueError, 'bodies.sample'):
            executable(self.parts, 'bodies.sample')
        with self.assertRaisesRegex(ValueError, '--world'):
            atlas_world(self.parts)
        self.manifest.unlink()
        with self.assertRaises(FileNotFoundError):
            executable(self.parts, 'bodies.atlas')

    def test_reject_invalid_manifest(self):
        graph = {'latentverse.scene': {'executable': sys.executable}}
        for value in [[], {}, dict(format='other', graphs=graph),
                      dict(format='splat.installations/1', graphs=graph, extra=True)]:
            self.manifest.write_text(json.dumps(value))
            with self.subTest(value=value), self.assertRaises(ValueError):
                executable(self.parts, 'latentverse.scene')
        self.manifest.write_text('{"format":"splat.installations/1","graphs":{},"graphs":{}}')
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            executable(self.parts, 'latentverse.scene')
        for entry in [None, {}, {'executable': ['cmd']}, {'executable': ' '},
                      {'executable': sys.executable, 'args': []},
                      {'executable': sys.executable, 'world': 'default.jsonl'}]:
            self.install(dict(graph, **{'bodies.sample': entry}))
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                executable(self.parts, 'latentverse.scene')
        self.install(dict(graph, unknown={'executable': sys.executable}))
        with self.assertRaisesRegex(ValueError, 'unknown graph'):
            executable(self.parts, 'latentverse.scene')

    def test_only_literal_executable_files(self):
        for name in [sys.executable + ' --version', '.', self.manifest.name, 'missing']:
            self.install({'latentverse.scene': {'executable': name}})
            with self.subTest(name=name), self.assertRaises(ValueError):
                executable(self.parts, 'latentverse.scene')

    def test_profile_cannot_supply_a_program(self):
        self.install({'latentverse.scene': dict(executable=sys.executable)})
        profile = self.root / 'profile.json'
        profile.write_text(json.dumps(dict(graph='latentverse.scene', modules=[], executable='other')))
        result = subprocess.run([app / 'splat', 'graph', '--profile', profile, '--schema'],
                                capture_output=True, text=True, timeout=5)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('exactly graph and modules', result.stderr)

    def test_renamed_programs_with_no_sibling_tree(self):
        checkout = Path(os.environ.get('SPLATIVERSE_PARTS', app.parent)).resolve()
        (self.root / 'catalog reader').symlink_to(checkout / 'bodies/build/bin/atlas')
        (self.root / 'survey').symlink_to(checkout / 'bodies/build/bin/sample')
        (self.root / 'catalog.jsonl').symlink_to(checkout / 'bodies/atlas/example.jsonl')
        self.install({'bodies.atlas': dict(executable='catalog reader', world='catalog.jsonl'),
                      'bodies.sample': dict(executable='survey')},
                     bodyTools=dict(source='offline', bin='offline/bin'))
        env = dict(os.environ, SPLATIVERSE_PARTS=str(self.parts))

        def query(*args):
            return json.loads(subprocess.check_output([app / 'splat', *args], env=env, timeout=15))

        atlas = query('graph', '--profile', 'atlas', '--browse', 'spiral')
        self.assertEqual(atlas['focus']['id'], 'spiral')
        sample = query('graph', '--profile', 'region', '--world', app / 'worlds/anchored.jsonl',
                       '--sample', 'gallery', '0', '0', '0', '0', '0', 'satellite')
        self.assertEqual(sample['targets'][0]['id'], 'satellite')
        report = query('module', 'list', '--profile', 'atlas', '--json')
        self.assertEqual(report['graph'], 'bodies.atlas')
        self.assertEqual(report['executable'], str(self.root / 'catalog reader'))
        self.install({'bodies.atlas': dict(executable='catalog reader')})
        explicit = query('graph', '--profile', 'atlas', '--world', self.root / 'catalog.jsonl',
                         '--browse', 'spiral')
        self.assertEqual(atlas, explicit)


if __name__ == '__main__':
    unittest.main()

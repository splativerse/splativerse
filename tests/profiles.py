"""Exercise the application against built graph resolvers. No display required."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

app = Path(__file__).resolve().parents[1]


def graph(*args, reject=False, parts=None):
    env = dict(os.environ, RAY='/missing-ray', DISPLAY='', WAYLAND_DISPLAY='')
    if parts is not None:
        env['SPLATIVERSE_PARTS'] = str(parts)
    p = subprocess.run([app / 'splat', 'graph', *args], text=True, capture_output=True,
                       stdin=subprocess.DEVNULL, timeout=10, env=env)
    if reject:
        if not p.returncode or p.stdout or 'Traceback' in p.stderr:
            raise AssertionError(p)
        return p.stderr
    if p.returncode:
        raise AssertionError(p.stderr)
    return json.loads(p.stdout)


class Profiles(unittest.TestCase):
    def test_scene_without_bodies_navigator_or_ray(self):
        checkout = Path(os.environ.get('SPLATIVERSE_PARTS', app.parent))
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            scene = root / 'latentverse/build/scene'
            scene.parent.mkdir(parents=True)
            scene.symlink_to((checkout / 'latentverse/build/scene').resolve(strict=True))
            cornell = graph('--resolve', 'cornell', parts=root)
            self.assertEqual(cornell['source']['value'], 'showcase/cornell')
            self.assertIn('missing-ray', graph('--with-ray', '--schema', parts=root, reject=True))
            self.assertIn('bodies', graph('--profile', 'planet', '--schema', parts=root, reject=True))

    def test_local(self):
        self.assertEqual(graph('--schema')['kinds'], ['frame', 'scene'])
        self.assertEqual(graph('--resolve', 'cornell')['source']['value'], 'showcase/cornell')

    def test_same_binary(self):
        planet = graph('--profile', 'planet', '--schema')
        atlas = graph('--profile', 'atlas', '--schema')
        self.assertEqual(planet['module'], atlas['module'])
        self.assertEqual([e['name'] for e in planet['extensions']], ['bodies.planets'])
        self.assertNotIn('star', planet['kinds'])
        self.assertIn('star', atlas['kinds'])
        self.assertEqual(len(atlas['extensions']), 7)
        path = graph('--profile', 'atlas', '--path', 'studio')
        self.assertEqual([node['id'] for node in path][-4:], ['home', 'satellite', 'gallery', 'studio'])

    def test_reference(self):
        atlas = ('--profile', 'atlas')
        result = graph(*atlas, '--browse', 'spiral')
        self.assertEqual(result['focus']['morphology'], 'barred spiral')
        self.assertEqual(result['path'], graph(*atlas, '--path', 'spiral'))
        self.assertEqual(graph(*atlas, '--near', 'any', '-1:0', '-1', '0')['focus']['id'], 'arc')
        self.assertIn('atlas provider', graph('--browse', 'world', reject=True))

    def test_custom_selection(self):
        with tempfile.TemporaryDirectory() as d:
            profile = Path(d) / 'stars.json'
            world = Path(d) / 'world.jsonl'
            profile.write_text(json.dumps({'graph': 'bodies.atlas', 'modules': ['bodies.stars']}))
            world.write_text('{"id":"sun","kind":"star"}\n')
            result = graph('--profile', profile, '--world', world, '--path', 'sun')
            self.assertEqual([node['kind'] for node in result], ['frame', 'star'])
            self.assertIn('unregistered kind star', graph('--world', world, '--path', 'sun', reject=True))
        self.assertIn('missing-ray', graph('--with-ray', '--schema', reject=True))

    def test_sample_requires_a_world_and_compatible_resolver(self):
        request = ('--sample', 'spot', '0', '0', '0', '0', '8', 'p3')
        self.assertIn('bodies.sample', graph(*request, reject=True))
        self.assertIn('--world', graph('--profile', 'region', *request, reject=True))
        self.assertIn('require --sample', graph('--resolution', '2', '--schema', reject=True))
        self.assertIn('without --with-ray', graph('--profile', 'region', '--with-ray',
                                                 '--world', 'unused', *request, reject=True))

    def test_invalid_selection(self):
        with tempfile.TemporaryDirectory() as d:
            profile = Path(d) / 'test.json'
            profile.write_text(json.dumps({'graph': '/bin/echo', 'modules': []}))
            self.assertIn('unknown graph provider', graph('--profile', profile, '--schema', reject=True))
            for modules in ([], ['bodies.planets'] * 2, ['bodies.unknown'], ['other.command']):
                profile.write_text(json.dumps({'graph': 'bodies.atlas', 'modules': modules}))
                with self.subTest(modules=modules):
                    self.assertTrue(graph('--profile', profile, '--schema', reject=True).strip())
        self.assertEqual(graph('--schema')['extensions'], [])


if __name__ == '__main__':
    unittest.main()

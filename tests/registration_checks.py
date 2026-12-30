"""Registration checks use only the exported vocabulary, with no sibling builds."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.registration_checks import issues


def registry():
    return dict(
        format='latentverse.schema/1', module='example', version=2,
        root=dict(id='world', kind='frame'), kinds=['frame', 'scene'],
        edges=[dict(parent='frame', children=[dict(child='scene', generated=False,
                                                  prefix=None, count=None)])],
        properties=[dict(name='size', kinds=['scene'], unit='m'),
                    dict(name='size', kinds=['frame'], unit='km')],
        providers=[dict(name='test.height', unit='m', kinds=['scene'], footprints=False,
                        acceptsResolution=False, revision='', method='')],
        capabilities=[dict(provider='demo', forms=[dict(name='shape', fields=['x', 'y']),
                                                  dict(name='line', fields=['width'])])],
        extensions=[dict(name='test.adapter', requires=[
            dict(type='kind', kind='scene', name='', unit=''),
            dict(type='edge', kind='frame', name='scene', unit=''),
            dict(type='property', kind='scene', name='size', unit='m'),
            dict(type='capability', kind='demo', name='shape', unit='', fields=['x']),
        ])])


class Registrations(unittest.TestCase):
    def test_repeated_demands_and_disjoint_property_kinds(self):
        schema = registry()
        needs = schema['extensions'][0]['requires']
        needs.append(needs[2].copy())
        self.assertEqual(issues(schema), [])

    def test_missing_requirements(self):
        schema = registry()
        schema['extensions'][0]['requires'][0]['kind'] = 'absent'
        schema['edges'][0]['children'].clear()
        schema['properties'].pop(0)  # Same name on frame cannot satisfy scene.
        schema['capabilities'].clear()
        failures = issues(schema)
        self.assertEqual(len(failures), 4)
        self.assertTrue(all('test.adapter' in error for error in failures))
        for claim in ('kind absent', 'edge frame -> scene', 'property scene.size', 'capability demo.shape'):
            self.assertTrue(any(claim in error for error in failures), failures)

    def test_unit_exactly_as_registered(self):
        schema = registry()
        schema['properties'][0]['unit'] = 'cm'
        self.assertRegex(issues(schema)[0], r'test.adapter.*scene\.size.*\[m\].*\[cm\]')
        schema['properties'][0]['unit'] = ''
        self.assertIn('scene.size', issues(schema)[0])
        schema['extensions'][0]['requires'][2]['unit'] = ''
        self.assertEqual(issues(schema), [])

    def test_partial_offer(self):
        schema = registry()
        schema['extensions'][0]['requires'][3]['fields'].append('width')
        self.assertIn('demo.shape.width', issues(schema)[0])

    def test_generated_edge_needs_parent_count(self):
        schema = registry()
        schema['edges'][0]['children'][0].update(generated=True, count='places', prefix='s')
        schema['properties'].append(dict(name='places', kinds=['scene'], unit=''))
        self.assertIn('frame.places', issues(schema)[0])
        schema['properties'][-1]['kinds'] = ['frame']
        self.assertEqual(issues(schema), [])

    def test_malformed_requirement(self):
        for change, reason in ((dict(type='unknown'), 'unknown requirement'),
                               (dict(fields=['x']), 'non-capability'),
                               (dict(unit=None), 'unit'), (dict(kind=[]), 'kind')):
            with self.subTest(change=change):
                schema = registry()
                schema['extensions'][0]['requires'][2].update(change)
                self.assertIn(reason, issues(schema)[0])

    def test_duplicate_registrations(self):
        for key in ('extensions', 'providers', 'properties', 'capabilities', 'kinds', 'edges'):
            with self.subTest(key=key):
                schema = registry()
                schema[key].append(schema[key][0])
                self.assertIn('duplicate', issues(schema)[0])

    def test_bad_export(self):
        self.assertTrue(issues(None))
        for key in registry():
            with self.subTest(key=key):
                schema = registry()
                del schema[key]
                self.assertTrue(issues(schema))
        schema = registry()
        schema['providers'][0]['kinds'] = ['absent']
        self.assertIn('test.height refers to unknown kind absent', issues(schema)[0])
        schema = registry()
        schema['extensions'][0]['requires'] = [None]
        self.assertIn('test.adapter.requires', issues(schema)[0])


if __name__ == '__main__':
    unittest.main()

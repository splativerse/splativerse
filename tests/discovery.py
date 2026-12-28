"""Check property-based discovery without launching a renderer."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.discovery import contrast, restore_event


def catalog(name, air, pressure, surface=True):
    body = dict(id=name, ground=dict(value='yes'), air=dict(value=air),
                pressure=dict(value=pressure, unit='bar'))
    if pressure is None:
        body['pressure']['none'] = 'unavailable'
    return [body], {name: {'places': ['surface'] if surface else ['orbit']}}


class Discovery(unittest.TestCase):
    def test_find_capable_pair(self):
        self.assertEqual(contrast({1: catalog('q', 'can stay', 2),
                                   2: catalog('q', 'lost', None, False),
                                   3: catalog('other', 'lost', None),
                                   4: catalog('q', 'frozen', None)}), ('q', 4, 1))

    def test_missing_does_not_imply_airless(self):
        for air, value in (('unknown', None), ('can stay', 0)):
            with self.assertRaisesRegex(ValueError, 'No shared surface'):
                contrast({1: catalog('a', air, value), 2: catalog('a', 'can stay', 2)})

    def test_incompatible_checkpoint_fails_without_timeout(self):
        with self.assertRaisesRegex(ValueError, 'incompatible'):
            restore_event({'from': 'session', 'said': 'Saved observer is incompatible.'})


if __name__ == '__main__':
    unittest.main()

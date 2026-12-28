"""Check property-based discovery without launching a renderer."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.discovery import contrast, restore_event, restored_view
from runtime.expedition import candidates


def catalog(name, air, pressure, surface=True):
    body = dict(id=name, ground=dict(value='yes'), sea=dict(value=0), air=dict(value=air),
                pressure=dict(value=pressure, unit='bar'))
    if pressure is None:
        body['pressure']['none'] = 'unavailable'
    return [body], {name: {'places': ['surface'] if surface else ['orbit']}}


class Discovery(unittest.TestCase):
    def test_only_a_walker_can_settle_radially(self):
        saved = dict(navigation='walk', position=[0, 0, 6371000], heightM=0, frame='world',
                     forward=[0, 1, 0], up=[0, 0, 1], focalLengthMm=30)
        moved = dict(saved, position=[0, 0, 6370999.98], heightM=-.02)
        self.assertTrue(restored_view(saved, moved))
        self.assertFalse(restored_view(saved, dict(moved, navigation='flight')))
        self.assertFalse(restored_view(saved, dict(moved, position=[.02, 0, 6370999.98])))
        self.assertFalse(restored_view(saved, dict(moved, position=[0, 0, 6370999.9], heightM=-.1)))

    def test_join_only_visible_hosts(self):
        posts = {'far': {'screen': [-30, 40]}, 'near': {'screen': [300, 100]},
                 'next': {'screen': [20, 100]}}
        belts = [('far', 'a'), ('near', 'b'), ('next', 'c')]
        moons = [('far', 'one'), ('next', 'two'), ('next', 'three')]
        self.assertEqual(candidates(posts, belts, moons), ('next', 'c', ['two', 'three']))
        with self.assertRaisesRegex(ValueError, 'No visible signpost'):
            candidates(posts, belts[:2], moons)

    def test_find_capable_pair(self):
        self.assertEqual(contrast({1: catalog('q', 'can stay', 2),
                                   2: catalog('q', 'lost', None, False),
                                   3: catalog('other', 'lost', None),
                                   4: catalog('q', 'frozen', None)}), ('q', 4, 1))

    def test_dry_contrast_skips_continuous_and_unknown_seas(self):
        for coverage in (1, None):
            wet = catalog("q", "lost", None)
            wet[0][0]["sea"]["value"] = coverage
            with self.assertRaisesRegex(ValueError, "No shared surface"):
                contrast({1: wet, 2: catalog("q", "can stay", 2)})

    def test_missing_does_not_imply_airless(self):
        for air, value in (('unknown', None), ('can stay', 0)):
            with self.assertRaisesRegex(ValueError, 'No shared surface'):
                contrast({1: catalog('a', air, value), 2: catalog('a', 'can stay', 2)})

    def test_incompatible_checkpoint_fails_without_timeout(self):
        with self.assertRaisesRegex(ValueError, 'incompatible'):
            restore_event({'from': 'session', 'said': 'Saved observer is incompatible.'})


if __name__ == '__main__':
    unittest.main()

"""Check isolated profile publication and concurrent updates."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime.profile_store import write_profile


class ProfileStore(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'profile.json'
        self.first = {'format': 'splat.profile/1', 'modules': ['sample'], 'enabled': True}
        self.second = dict(self.first, enabled=False)

    def assert_profile(self, document):
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])
        self.assertEqual(json.loads(self.path.read_bytes()), document)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)

    def test_create_then_replace(self):
        write_profile(self.path, self.first)
        self.assert_profile(self.first)
        with self.assertRaises(FileExistsError):
            write_profile(self.path, self.second)
        self.assert_profile(self.first)
        with self.path.open() as reader:
            write_profile(self.path, self.second, expected=self.first)
            self.assertEqual(json.load(reader), self.first)
        self.assert_profile(self.second)

    def test_needs_current_snapshot(self):
        with self.assertRaises(FileNotFoundError):
            write_profile(self.path, self.second, expected=self.first)
        original = json.dumps(self.first)
        self.path.write_text(original)
        for expected in [self.second, dict(self.first, enabled=1)]:
            with self.assertRaisesRegex(ValueError, 'changed'):
                write_profile(self.path, self.second, expected=expected)
            self.assertEqual(self.path.read_text(), original)
        write_profile(self.path, self.second, expected=self.first)
        self.assert_profile(self.second)

    def test_unmanaged_files(self):
        user = {'graph': 'latentverse.scene', 'modules': []}
        for content in ['notes', json.dumps(user), '{"format":"splat.profile/2"}']:
            self.path.write_text(content)
            for expected in [None, user, self.first]:
                with self.assertRaises((ValueError, FileExistsError)):
                    write_profile(self.path, self.second, expected=expected)
                self.assertEqual(self.path.read_text(), content)

    def test_live_and_dangling_links(self):
        target = self.path.with_name('target')
        self.path.symlink_to(target)
        for live in (False, True):
            if live:
                write_profile(target, self.first)
            for expected in [None, self.first]:
                with self.assertRaises((ValueError, OSError)):
                    write_profile(self.path, self.second, expected=expected)
                self.assertTrue(self.path.is_symlink())
                self.assertEqual(target.exists(), live)
                if live:
                    self.assertEqual(json.loads(target.read_text()), self.first)

    def test_reject_nonregular_file(self):
        os.mkfifo(self.path)
        with self.assertRaises(ValueError):
            write_profile(self.path, self.second, expected=self.first)
        self.assertTrue(self.path.is_fifo())

    def test_failed_writes(self):
        write_profile(self.path, self.first)
        for invalid in [{}, dict(self.first, data=object()), dict(self.first, n=float('nan'))]:
            with self.assertRaises(ValueError):
                write_profile(self.path, invalid, expected=self.first)
            self.assert_profile(self.first)
        for operation in ['os.fsync', 'os.replace']:
            with patch(operation, side_effect=OSError('failed')), self.assertRaises(OSError):
                write_profile(self.path, self.second, expected=self.first)
            self.assert_profile(self.first)

    def test_only_one_concurrent_update_wins(self):
        write_profile(self.path, self.first)
        start = threading.Barrier(2)

        def update(index):
            document = dict(self.first, writer=index)
            start.wait(timeout=5)
            try:
                write_profile(self.path, document, expected=self.first)
            except ValueError as error:
                self.assertIn('changed', str(error))
                return None
            return document

        with ThreadPoolExecutor(max_workers=2) as workers:
            successful = [doc for doc in workers.map(update, [1, 2]) if doc is not None]
        self.assertEqual(len(successful), 1)
        self.assert_profile(successful[0])


if __name__ == '__main__':
    unittest.main()

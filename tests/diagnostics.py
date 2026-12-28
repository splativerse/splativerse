"""Exercise the installed JSON boundary without a display or sampler."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

app = Path(__file__).resolve().parents[1]


class Registry(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.env = dict(os.environ, SPLATIVERSE_OUTPUT=temp.name,
                        SPLATIVERSE_DIAGNOSTIC_RAY=temp.name + "/build/ray", PYTHONPATH=temp.name)

    def invoke(self, request=None):
        listing = request is None
        task = subprocess.run([sys.executable, "-I", app/"diagnostics/runner.py",
                               "--list" if listing else "--run"], env=self.env, cwd=self.root,
                              input=json.dumps(request), capture_output=True, text=True, timeout=5)
        self.assertEqual(task.returncode, 0 if listing else 1, task.stderr)
        result = json.loads(task.stdout)
        if not listing:
            self.assertTrue(result["error"])
        return result

    def test_fixed_operations(self):
        (self.root/"wind_fetch.py").write_text("raise AssertionError('external import')")
        self.assertIn("wind-fetch", [t["name"] for t in self.invoke()["tools"]])
        for name in ("../wind_fetch.py", "python", "wind-fetch --help", []):
            self.assertIn("Unknown", self.invoke(dict(name=name, args=[], session={}))["error"])
        self.assertFalse((self.root/"reports").exists())

    def test_request_limits(self):
        for args in (["1"]*33, ["x"*4097], ["x"*65536], [1], ["\x00"]):
            self.invoke(dict(name="wind-fetch", args=args, session={}))
        self.invoke(dict(name="wind-fetch", args=[], session={}, output="../file"))
        self.assertFalse((self.root/"reports").exists())

    def test_report_root(self):
        request = dict(name="wind-fetch", args=["5", "45"], session={})
        self.assertIn("live camera", self.invoke(request)["error"])
        reports = self.root/"reports"
        self.assertEqual(list(reports.iterdir()), [])
        reports.rmdir()
        reports.symlink_to(self.root)
        self.assertIn("symbolic link", self.invoke(request)["error"])

    def test_launcher(self):
        task = subprocess.run([app/"splat", "190", "--tools=untrusted.py"],
                              capture_output=True, text=True, timeout=5)
        self.assertEqual(task.returncode, 2)
        self.assertIn("application supplies", task.stderr)


if __name__ == "__main__":
    unittest.main()

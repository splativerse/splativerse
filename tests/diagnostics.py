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

    def test_recorded_site(self):
        del self.env["SPLATIVERSE_DIAGNOSTIC_RAY"]
        request = dict(name="site-report", args=[], session={})
        self.assertIn("Inspect a location", self.invoke(request)["error"])
        site = dict(system="42", body="<script>demo</script>", frame=dict(latitude=0, longitude=0),
                    mapCell=dict(status="available", layer="climate", color="#baddeb", letters="sea",
                                 words="frozen sea", column=360, row=180, width=720, height=360,
                                 provenance="Standpoint", validity="Only the centre"),
                    sources=[dict(id="<source>", flux=dict(status="available", value=0, unit="W/m2",
                                  provider="test-flux", method="test illumination")),
                             dict(id="secondary", flux=dict(status="unknown", value=None, none="unresolved source"))],
                    sample=dict(seconds=-1, radius=0, targets=[dict(id="target",
                        example=dict(status="available", value=[0, False, None]))]))
        request["session"] = {"site": site, "clock": {"seconds": 65000}}
        task = subprocess.run([sys.executable, "-I", app/"diagnostics/runner.py", "--run"],
                              input=json.dumps(request), env=self.env, cwd=self.root,
                              capture_output=True, text=True, timeout=5, check=True)
        details = json.loads(task.stdout)["details"]
        self.assertEqual(json.loads(Path(details["data"]).read_text()), site)
        html = Path(details["reports"][0]).read_text()
        self.assertIn("[0, false, null]", html)
        self.assertIn("&lt;source&gt;", html)
        self.assertIn("<td>0</td><td>W/m2</td>", html)
        self.assertIn("<td>Geographic anchor</td><td>unconfirmed</td>", html)
        self.assertIn("test illumination", html)
        self.assertIn("unresolved source", html)
        self.assertIn("frozen sea", html)
        self.assertIn("background:#baddeb", html)
        self.assertIn("Only the centre", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)
        self.assertNotIn("65000", html)

        site["mapCell"] = dict(status="missing", none="No <region> supplied")
        task = subprocess.run(task.args, input=json.dumps(request), env=self.env, cwd=self.root,
                              capture_output=True, text=True, timeout=5, check=True)
        self.assertIn("No &lt;region&gt; supplied", Path(json.loads(task.stdout)["details"]["reports"][0]).read_text())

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

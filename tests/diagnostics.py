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

    def test_terrain_progress_belongs_to_latest_visit(self):
        request = dict(name="terrain-status", args=[], session={})

        def inspect():
            task = subprocess.run([sys.executable, "-I", app/"diagnostics/runner.py", "--run"],
                                  input=json.dumps(request), env=self.env, cwd=self.root,
                                  capture_output=True, text=True, timeout=5, check=True)
            return json.loads(task.stdout)

        self.env.pop("SPLATIVERSE_TERRAIN_SESSION", None)
        self.assertEqual(inspect()["details"]["state"], "disabled")
        self.env["SPLATIVERSE_TERRAIN_SESSION"] = str(self.root)
        self.assertEqual(inspect()["details"]["state"], "idle")
        visit = dict(requestId="B", selected="procedural", height={"owner": "7"})
        (self.root/"request.json").write_text(json.dumps(visit))
        progress = dict(requestId="A", state="ready", results={"local": {"digest": "a"*64, "origin": "cached"}})
        path = self.root/"status.json"
        path.write_text(json.dumps(progress))
        self.assertEqual(inspect()["details"]["state"], "queued")
        progress["requestId"] = "B"
        path.write_text(json.dumps(progress))
        result = inspect()
        self.assertEqual(result["details"]["selected"], "procedural")
        self.assertIn("Re-enter", result["summary"])
        self.assertIn("local cached", result["summary"])
        path.write_text(json.dumps(dict(progress, bindings={"selected":"local"})))
        self.assertIn("100 km", inspect()["summary"])
        path.write_text(json.dumps(dict(progress, state="preparing")))
        self.assertIn("complete survey group", inspect()["summary"])
        path.write_text(json.dumps(progress))
        visit.update(selected="joined", selectedDigest="a"*64, neighborDigest="b"*64)
        (self.root/"request.json").write_text(json.dumps(visit))
        result = inspect()
        self.assertIn("joined " + "a"*12 + " + " + "b"*12, result["summary"])
        self.assertEqual(result["details"]["neighborDigest"], "b"*64)
        self.assertNotIn("Re-enter", result["summary"])
        visit.update(sideDigest="c"*64, diagonalDigest="d"*64)
        (self.root/"request.json").write_text(json.dumps(visit))
        result = inspect()
        self.assertIn(" + ".join(k*12 for k in "abcd"), result["summary"])
        self.assertEqual(result["details"]["diagonalDigest"], "d"*64)
        path.write_text(json.dumps(dict(progress, state="failed", stage="neighbor", error="interrupted")))
        self.assertIn("interrupted", inspect()["summary"])
        self.assertIn("without arguments", self.invoke(dict(request, args=["/tmp"]))["error"])

    def test_request_limits(self):
        for args in (["1"]*33, ["x"*4097], ["x"*65536], [1], ["\x00"]):
            self.invoke(dict(name="wind-fetch", args=args, session={}))
        self.invoke(dict(name="wind-fetch", args=[], session={}, output="../file"))
        oversized = dict(name="site-report", args=[], session={"payload": "x" * (128 * 1024)})
        self.assertIn("request exceeds 128 KiB", self.invoke(oversized)["error"])
        self.assertFalse((self.root/"reports").exists())

    def test_large_observation(self):
        # A landscape with optional providers can exceed 64 KiB in the
        # session. Its reply still contains only a summary and file paths.
        site = dict(system=1, body="p1", frame=dict(latitude=0, longitude=0),
                    sample=dict(seconds=0, radius=1000, targets=[], evidence="x" * (64 * 1024)))
        request = dict(name="site-report", args=[], session=dict(site=site))
        task = subprocess.run([sys.executable, "-I", app/"diagnostics/runner.py", "--run"],
                              input=json.dumps(request), env=self.env, cwd=self.root,
                              capture_output=True, text=True, timeout=5, check=True)
        self.assertEqual(json.loads(Path(json.loads(task.stdout)["details"]["data"]).read_text()), site)
        site["body"] = site["sample"].pop("evidence")
        self.assertIn("result exceeds 64 KiB", self.invoke(request)["error"])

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
        self.assertNotIn("<svg", html)
        self.assertNotIn("65000", html)

        site["mapCell"] = dict(status="missing", none="No <region> supplied")
        task = subprocess.run(task.args, input=json.dumps(request), env=self.env, cwd=self.root,
                              capture_output=True, text=True, timeout=5, check=True)
        self.assertIn("No &lt;region&gt; supplied", Path(json.loads(task.stdout)["details"]["reports"][0]).read_text())

    def test_fragment_area(self):
        fact = dict(status="available", unit="m2", value=[0, 1.5, 3], validity="Before <cover>")
        target = {"id": "p3", "bodies.shore-fragment-area": fact}
        site = dict(system="5158", body="p3", frame=dict(latitude=0, longitude=0),
                    sample=dict(seconds=0, radius=2, targets=[target]))
        request = dict(name="site-report", args=[], session=dict(site=site))
        task = subprocess.run([sys.executable, "-I", app/"diagnostics/runner.py", "--run"],
                              input=json.dumps(request), env=self.env, cwd=self.root,
                              capture_output=True, text=True, timeout=5, check=True)
        details = json.loads(task.stdout)["details"]
        html = Path(details["reports"][0]).read_text()
        self.assertIn("Potential fragment area on bare ground", html)
        self.assertIn("Before &lt;cover&gt;", html)
        self.assertIn("<td>Chips</td><td>1.5</td><td>11.937%</td>", html)
        self.assertEqual(json.loads(Path(details["data"]).read_text()), site)
        for invalid in ([1, 2], [1, -1, 2], [True, 0, 1], [4, 5, 6]):
            fact["value"] = invalid
            self.assertIn("fragment area", self.invoke(request)["error"].lower())

    def test_landscape(self):
        def fact(value, **data):
            return dict(status="available", value=value, **data)

        # Higher in the north. Each column drains south to the sea.
        grid = dict(side=5, groundM=[i//5 for i in range(25)], seaLevelM=0, referenceRadiusM=6371000)
        route = dict(receivers=[max(-1, i-5) for i in range(25)],
                     areasM2=[min(4, 5-i//5)*4 for i in range(25)])
        target = {"id": "<site>", "bodies.landscape-spacing": fact(2, grid=grid),
                  "bodies.catchment-area": fact(12, route=route), "bodies.catchment-edge": fact(1),
                  "bodies.drain-outlet": fact("sea"), "bodies.spill-depth": fact(0),
                  "bodies.drain-fill": fact(0), "bodies.horizon": fact([0]*72),
                  "bodies.sky-view": fact(1), "bodies.slope-incidence": fact(0)}
        site = dict(system=3, body="p4", frame=dict(latitude=0, longitude=0),
                    sample=dict(seconds=43, radius=4, targets=[target]))
        request = dict(name="site-report", args=[], session=dict(site=site))

        def render():
            task = subprocess.run([sys.executable, "-I", app/"diagnostics/runner.py", "--run"],
                                  input=json.dumps(request), env=self.env, cwd=self.root,
                                  capture_output=True, text=True, timeout=5, check=True)
            details = json.loads(task.stdout)["details"]
            self.assertEqual(json.loads(Path(details["data"]).read_text()), site)
            return Path(details["reports"][0]).read_text()

        html = render()
        self.assertIn("default-src 'none'", html)
        self.assertIn("Local terrain · &lt;site&gt;", html)
        self.assertIn("M50,30L50,50M50,10L50,30", html)
        self.assertIn("M50,50L50,70L50,90", html)
        self.assertIn("2 upstream samples", html)
        self.assertNotIn("Loose layer experiment", html)
        self.assertNotIn("Gravity on the slope", html)
        self.assertNotIn("Declared slope experiment", html)
        change = [None]*25
        change[12:14] = [1, -1]
        exchange = dict(order="east then north from southwest", movedKg=1, stockKg=4, netKg=change)
        target["bodies.loose-exchange"] = fact(1, unit="kg", resolutionM=2, exchange=exchange)
        self.assertIn("Centre +1 kg", render())
        change[13] = 0
        self.assertIn("Unbalanced mass transfer", self.invoke(request)["error"])
        change[12] = None
        self.assertIn("Invalid exchange grid", self.invoke(request)["error"])
        del target["bodies.loose-exchange"]
        target["bodies.slope-downhill"] = fact(0, unit="m/s2", resolutionM=8)
        self.assertNotIn("Gravity on the slope", render())
        target["bodies.slope-normal"] = fact(.7, unit="m/s2", resolutionM=8)
        self.assertIn("0 m/s² downhill · 0.7 m/s² into the slope", render())
        target["bodies.slope-normal"]["resolutionM"] = 4
        self.assertIn("different survey widths", self.invoke(request)["error"])
        target["bodies.slope-normal"]["unit"] = "m/s"
        self.assertIn("Invalid gravity component", self.invoke(request)["error"])
        del target["bodies.slope-normal"], target["bodies.slope-downhill"]
        target["bodies.regolith-depth"] = fact(.46, unit="m", validity="test <limit>")
        target["bodies.regolith-in"] = fact(0, unit="m")
        target["bodies.regolith-out"] = fact(.04, unit="m")
        target["bodies.regolith-rooting"] = fact(.92, unit="1")
        trial = render()
        self.assertIn("460 mm", trial)
        self.assertIn("Absolute uncertainty unknown", trial)
        # Independently declared material support can exceed the terrain
        # footprint. Preserve partial observations and the supplied decision.
        target["bodies.loose-depth"] = fact(.1, unit="m", resolutionM=100)
        target["bodies.loose-active"] = dict(status="unknown", value=None, none="Missing <friction>")
        partial = render()
        self.assertIn("Potential mobility · unknown · Missing &lt;friction&gt;", partial)
        self.assertNotIn("Excess acceleration", partial)
        target["bodies.loose-depth"]["value"] = 0
        target["bodies.loose-active"] = fact(0, unit="1", resolutionM=8)
        self.assertIn("Potential mobility no", render())
        target["bodies.loose-depth"]["value"] = .25
        target["bodies.loose-friction"] = fact(.04, unit="1", resolutionM=100)
        target["bodies.loose-resistance"] = fact(0, unit="m/s2", resolutionM=100)
        target["bodies.slope-excess"] = fact(.35, unit="m/s2", resolutionM=8)
        target["bodies.loose-active"]["value"] = 1
        complete = render()
        self.assertIn("Survey disk · 100 m across<br>Loose depth 0.25 m", complete)
        self.assertIn("Friction coefficient 0.04 · Added resistance 0 m/s²", complete)
        self.assertIn("Terrain footprint · 8 m across<br>Excess acceleration 0.35 m/s² · Potential mobility yes", complete)
        self.assertIn("separate starting layer", complete)
        self.assertIn("460 mm", complete)
        target["bodies.loose-mass-area"] = fact(300, unit="kg/m2", resolutionM=100)
        target["bodies.loose-bulk-density"] = fact(1200, unit="kg/m3", resolutionM=100)
        target["bodies.loose-cohesion"] = fact(0, unit="Pa", resolutionM=100)
        self.assertIn("Mass per slope area 300 kg/m² · Bulk density 1200 kg/m³ · Cohesion 0 Pa", render())
        target["bodies.loose-bulk-density"]["value"] = 0
        self.assertIn("Invalid slope mobility density", self.invoke(request)["error"])
        for name in ("mass-area", "bulk-density", "cohesion"):
            del target["bodies.loose-" + name]
        target["bodies.loose-friction"]["resolutionM"] = 12
        self.assertIn("Survey disk · 12 m across<br>Friction coefficient 0.04", render())
        for field, key, value in [("loose-friction", "resolutionM", 0), ("loose-depth", "unit", "mm"),
                                  ("loose-resistance", "value", -1), ("loose-active", "value", 2),
                                  ("loose-active", "value", True), ("slope-excess", "resolutionM", 100)]:
            observation = target["bodies." + field]
            old, observation[key] = observation[key], value
            self.assertIn("slope mobility", self.invoke(request)["error"])
            observation[key] = old
        for key in ("loose-depth", "loose-friction", "loose-resistance", "loose-active", "slope-excess"):
            del target["bodies." + key]
        depth = target["bodies.regolith-depth"]
        depth.update(uncertainty=0, method="mobility <limit>")
        bounded = render()
        self.assertIn("Absolute uncertainty 0 mm", bounded)
        self.assertIn("mobility &lt;limit&gt;", bounded)
        for bad in (-1, True, "1"):
            depth["uncertainty"] = bad
            self.assertIn("Invalid loose layer uncertainty", self.invoke(request)["error"])
        depth["uncertainty"] = None
        self.assertIn("Potential rootable fraction 92.00%", trial)
        self.assertIn("test &lt;limit&gt;", trial)
        target["bodies.regolith-rooting"]["value"] = True
        self.assertIn("Invalid potential rooting", self.invoke(request)["error"])
        del target["bodies.regolith-rooting"]
        self.assertNotIn("Potential rootable", render())
        target["bodies.regolith-in"]["unit"] = "mm"
        self.assertIn("Invalid loose layer", self.invoke(request)["error"])
        for key in ("depth", "in", "out"):
            del target["bodies.regolith-" + key]
        self.assertIn("E +0 m · N +2 m · Ground 3 m · Contributing area 8 m²", html)
        self.assertIn("catchment touches the edge", html)
        self.assertIn("to sea level", html)
        self.assertIn("Sky view 100.0% · Slope incidence 0.0%", html)
        self.assertNotIn("fills and overflows", html)

        primary = dict(elevationDeg=.5, azimuthDeg=123, horizonDeg=.75, visibility="terrain")
        target["bodies.slope-incidence"]["primary"] = primary
        html = render()
        self.assertIn("Terrain blocks the primary · elevation 0.50° · bearing 123.00°", html)
        self.assertIn('translate(123.000 0)', html)
        self.assertIn('cy="36.00"', html)
        primary["azimuthDeg"] = 360
        self.assertIn("bearing", self.invoke(request)["error"])
        primary["azimuthDeg"] = 0
        primary["visibility"] = "<script>"
        self.assertIn("visibility", self.invoke(request)["error"])
        primary.update(elevationDeg=-3, visibility="below-horizontal")
        self.assertIn("Primary below horizontal", render())

        target["bodies.spill-depth"] = fact(0.75)
        target["bodies.depression-volume"] = fact(3)
        target["bodies.drain-fill"] = fact(1)
        target["bodies.drain-length"] = fact(4)
        grid["groundM"][12] = .25
        html = render()
        self.assertIn("0.75 m below its spill height", html)
        self.assertIn("volume below spill across this depression · 3 m³", html)
        self.assertIn("fills and overflows", html)
        self.assertIn("to sea level · 4 m", html)

        route["receivers"][7] = 12
        self.assertIn("Cycle", self.invoke(request)["error"])
        route["receivers"][7] = 25
        self.assertIn("receiver", self.invoke(request)["error"])
        target["bodies.catchment-area"]["status"] = "unsupported"
        del target["bodies.horizon"]
        grid["seaLevelM"] = None
        grid["groundM"] = [0]*25
        html = render()
        self.assertIn("Uniform height", html)
        self.assertNotIn("Potential drainage", html)
        self.assertNotIn("At or below sea level", html)
        grid["seaLevelM"] = 1
        target["bodies.liquid-depth"] = fact(0, unit="m")
        self.assertIn("Liquid depth · 0 m", render())
        target["bodies.liquid-depth"] = fact(1, unit="m")
        target["bodies.liquid-reach"] = fact([4, 32**.5]*4, unit="m")
        self.assertNotIn("Water from the centre", render())
        target["bodies.liquid-edge"] = fact([1]*8, unit="1")
        self.assertEqual(render().count("Survey edge"), 8)
        for bad in (True, -1, 5, 3):
            target["bodies.liquid-reach"]["value"][0] = bad
            self.assertIn("Invalid distance", self.invoke(request)["error"])
        target["bodies.liquid-reach"]["unit"] = "km"
        self.assertIn("Invalid liquid survey", self.invoke(request)["error"])
        grid["side"] = 33
        self.assertIn("Invalid landscape", self.invoke(request)["error"])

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

"""Run from any directory. Set SPLATIVERSE_TEST_RAY for a separate CPU sampler build."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

app = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(app))
from diagnostics import fetch_contrast, wind_fetch

ray = Path(os.environ.get("SPLATIVERSE_TEST_RAY", app.parents[1] / "ray/build/ray")).resolve()
address = "1-plates-sea0.11@27.6936909,-86.8752053,194.65,58.95,-11.30"


model = dict(gravityMps2=2.0, densityKgM3=600, tensionNPerM=.03)


def session():
    return dict(system="190", host="home", body="p12", clock=dict(seconds=8.25, paused=True),
                pose=dict(sample="live", frame="world", address=address,
                          terrain=dict(model, seaFraction=.11, frozenSea=False)))


def sampled(speed, grid=b"\x00\x00\x01\x02", toward=0, east=0, applied=model, fraction=.11):
    probe = dict(valid=True, eastM=east, northM=0, directFetchM=32, fetchM=32, edge=True, directEdge=True,
                 totalSlopeVariance=0, longWaveSlopeVariance=0, heightRmsM=0)
    data = dict(seaFraction=fraction, model=applied, probe=probe, toward=toward, side=2, step=32, heading=58.95, speed=speed, map=base64.b64encode(grid).decode(),
                waves=[[100, 0, 0, 0], [200, 0, 0, 0]])
    return subprocess.CompletedProcess([], 0, json.dumps(data).encode(), b"")


class WindFetch(unittest.TestCase):
    def test_explicit_epoch(self):
        state = session()
        state["clock"].update(explicit=True, seconds=0)
        state["pose"].update(epochSeconds=0, timeSeconds=36)
        state["pose"]["terrain"]["epochSeconds"] = 0
        self.assertEqual(wind_fetch._inputs(["9", "65"], state)["clock"], state["clock"])
        state["pose"]["terrain"]["epochSeconds"] = 36
        with self.assertRaisesRegex(ValueError, "simulation epoch"):
            wind_fetch._inputs(["9", "65"], state)
        del state["clock"]["explicit"]
        with self.assertRaisesRegex(ValueError, "simulation epoch"):
            wind_fetch._inputs(["9", "65"], state)

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root / "report"
        self.out.mkdir()
        self.ray = self.root / "build/ray"
        self.ray.parent.mkdir()
        self.ray.with_name("wind_fetch").touch()
        template = self.root / "tools/liquid/fetch.html.in"
        template.parent.mkdir(parents=True)
        template.write_text("const data = /*SAMPLE*/;")

    @patch.object(subprocess, "run")
    def test_snapshot(self, run):
        state = session()

        def simulate(command, **kwargs):
            self.assertEqual(command[:2], [self.ray.with_name("wind_fetch"), address])
            self.assertFalse(kwargs.get("shell") or kwargs.get("start_new_session"))
            self.assertTrue(0 < kwargs["timeout"] <= 45)
            state["clock"]["seconds"] = 19
            state["pose"]["address"] = "other"
            state["body"] = "p5"
            self.assertEqual(command[3:], ["2.0", "600", "0.03", "359"])
            return sampled(float(command[2]), toward=359)

        run.side_effect = simulate
        result = wind_fetch.run(["0", "359", "60"], state, self.out, self.ray)
        details = result["details"]
        self.assertEqual(run.call_count, 2)
        self.assertEqual(details["inputs"]["clock"], session()["clock"])
        self.assertEqual(details["inputs"]["body"], "p12")
        self.assertEqual(details["inputs"]["arguments"], ["0", "359", "60"])
        self.assertEqual(details["grid"]["waterCells"], 2)
        self.assertEqual(details["results"][0]["contrast"]["status"], "unavailable")
        self.assertEqual(json.loads(Path(details["data"]).read_text()), result)
        for path in details["reports"]:
            self.assertEqual(Path(path).parent, self.out)
            self.assertIn('"toward": 359', Path(path).read_text())

    def test_transect(self):
        # A one-cell barrier divides the grid. Both probes must be on the
        # same side as the original point, even with open water behind it.
        n = 160
        grid = (bytes(60) + b"\x01" + bytes(n - 61)) * n
        data = dict(side=n, step=32, toward=90, probe=dict(eastM=0, northM=0),
                    waves=[[100, 0, 0, 0], [10000, 1, 1, 1]])
        calm = dict(data, waves=[[100, 0, 0, 0], [10000, 0, 0, 0]])
        windy, flat = fetch_contrast.compare([data, calm], grid)
        self.assertEqual(windy["status"], "available")
        self.assertTrue(-20*32 < windy["sheltered"]["eastM"] < 0 < windy["open"]["eastM"])
        for name in ("sheltered", "open"):
            p = windy[name]
            self.assertAlmostEqual(p["northM"], 0)
            self.assertEqual(p["directFetchM"], p["eastM"] + 20*32)
            for key in ("eastM", "northM", "directFetchM", "fetchM"):
                self.assertEqual(p[key], flat[name][key])
            self.assertEqual(flat[name]["heightRmsM"], 0)
            self.assertAlmostEqual(100 * 100 ** p["heightRmsM"], p["fetchM"])
        # Reversing the wind leaves no measured upwind shore.
        reverse, = fetch_contrast.compare([dict(data, toward=270)], grid)
        self.assertEqual(reverse["status"], "unavailable")
        self.assertIn("edge", reverse["reason"])
        self.assertNotIn("open", reverse)

    @patch.object(subprocess, "run")
    def test_invalid_requests(self, run):
        for args in [[], ["4"], ["61", "0"], ["-1", "90"], ["nan", "2"], ["1", "360"],
                     ["1", "2.5"], ["1", "2", "../file"], ["1", "0", "3", "4"]]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                wind_fetch.run(args, session(), self.out, self.ray)
        for state in [{}, dict(session(), body=""), dict(session(), clock=None),
                      *(dict(session(), pose=dict(session()["pose"], **change)) for change in
                        [dict(sample="rendered"), dict(frame="scene"), dict(address="1@0,0,0,0,0"),
                         dict(address="1-map-dry-v1-test@0,0,0,0,0"), dict(address="1-plates@;ls")])]:
            with self.subTest(state=state), self.assertRaises(ValueError):
                wind_fetch.run(["1", "0"], state, self.out, self.ray)
        run.assert_not_called()

    @patch.object(subprocess, "run")
    def test_unsupported_seas(self, run):
        for change in (dict(frozenSea=True), dict(frozenSea=None), dict(seaFraction=0), dict(seaFraction=True),
                       dict(densityKgM3=None), dict(gravityMps2=0), dict(tensionNPerM=-.03)):
            state = session()
            state["pose"]["terrain"].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                wind_fetch.run(["4", "0"], state, self.out, self.ray)
        run.assert_not_called()

    @patch.object(subprocess, "run")
    def test_unavailable(self, run):
        for responses, message in [
            ([subprocess.TimeoutExpired([], 45)], "timed out"),
            ([subprocess.CompletedProcess([], 1, b"", b"This planet has no sea.")], "has no sea"),
            ([subprocess.CompletedProcess([], 0, b"{}", b"")], "invalid shoreline"),
            ([sampled(4, fraction=1)], "invalid shoreline"),
            ([sampled(4, applied=dict(model, gravityMps2=9.81))], "invalid shoreline"),
            ([sampled(4), sampled(5, east=12)], "point changed"),
            ([sampled(4, b"land")], "No sea"),
            ([sampled(4), sampled(5, b"sea\x00")], "shoreline changed"),
        ]:
            run.side_effect = responses
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                wind_fetch.run(["4", "0", "5"], session(), self.out, self.ray)
            self.assertFalse(list(self.out.iterdir()))

    @patch.object(subprocess, "run", return_value=sampled(4))
    def test_exclusive_output(self, run):
        outside = self.root / "outside"
        (self.out / "wind-fetch-1.html").symlink_to(outside)
        with self.assertRaises(ValueError):
            wind_fetch.run(["4", "0"], session(), self.out, self.ray)
        self.assertFalse(outside.exists())

    @unittest.skipUnless(ray.with_name("wind_fetch").is_file(), "Build Ray's wind_fetch for the CPU check.")
    def test_coast(self):
        result = wind_fetch.run(["9", "65", "4.5"], session(), self.out, ray)
        self.assertLess(len(json.dumps(result)), 64 * 1024)
        details = result["details"]
        self.assertTrue(0 < details["grid"]["waterCells"] < details["grid"]["sideCells"] ** 2)
        self.assertEqual([r["speedMps"] for r in details["results"]], [9, 4.5])
        self.assertGreater(details["results"][0]["waves"][-1][3], details["results"][1]["waves"][-1][3])
        for path, row in zip(details["reports"], details["results"], strict=True):
            page = Path(path).read_text()
            sample, _ = json.JSONDecoder().raw_decode(page.split("const data = ", 1)[1])
            self.assertEqual(sample["toward"], 65)
            self.assertEqual(sample["probe"], row["probe"])
            self.assertEqual(row["model"]["gravityMps2"], 2)
            self.assertTrue(row["probe"]["valid"])
            self.assertEqual(sample["waves"], row["waves"])
            pair = row["contrast"]
            self.assertEqual(pair["status"], "available")
            self.assertIn(address, page)
            for name in ("sheltered", "open"):
                point = pair[name]
                self.assertFalse(point["edge"])
                self.assertIn(f'{point["heightRmsM"]:.4g}', page)
                first = details["results"][0]["contrast"][name]
                for key in ("eastM", "northM", "directFetchM", "fetchM"):
                    self.assertEqual(point[key], first[key])
            self.assertGreaterEqual(pair["open"]["fetchM"], 2 * pair["sheltered"]["fetchM"])


if __name__ == "__main__":
    unittest.main()

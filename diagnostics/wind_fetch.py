"""Bounded adapter for Ray's CPU shoreline sampler and interactive report."""
import base64
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import time


def _number(value):
    return type(value) in (int, float) and -math.inf < value < math.inf


def _inputs(args, session):
    if len(args) not in (2, 3) or any(not isinstance(a, str) or len(a) > 32 for a in args):
        raise ValueError("Use wind-fetch SPEED TOWARD [SECOND_SPEED].")
    speeds = []
    for text in args[::2]:
        if not re.fullmatch(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", text) or not 0 <= float(text) <= 60:
            raise ValueError("Wind speed must be between 0 and 60 m/s.")
        speeds.append(float(text))
    if not re.fullmatch("[0-9]{1,3}", args[1]) or int(args[1]) > 359:
        raise ValueError("TOWARD must be a whole number from 0 to 359 degrees.")

    # SessionPose binds the host to Ray's displayed scene, even while the
    # user browses another host. Snapshot only immutable sampler inputs.
    if not isinstance(session, dict):
        raise ValueError("The live session is unavailable.")
    pose = session.get("pose")
    identity = {key: session.get(key) for key in ("system", "host", "body")}
    if (not all(isinstance(v, str) and 0 < len(v) <= 1024 for v in identity.values()) or
            not isinstance(pose, dict) or pose.get("sample") != "live" or pose.get("frame") != "world"):
        raise ValueError("Open a body with a sea in Ray and wait for its live camera.")
    clock = session.get("clock")
    if not isinstance(clock, dict) or not _number(clock.get("seconds")) or not isinstance(clock.get("paused"), bool):
        raise ValueError("The live session clock is unavailable.")
    address = pose.get("address")
    if not isinstance(address, str) or len(address) > 256:
        raise ValueError("The live camera needs a spherical address.")
    terrain, _, site = address.partition("@")
    if (not re.fullmatch(r"-?[0-9]+[a-z0-9.-]*", terrain) or "-map-" in terrain or
            ("-plates" not in terrain and "-sea" not in terrain)):
        raise ValueError("Wind fetch requires a built-in Ray terrain with a sea.")
    # Ray validates the full planet specification and coordinate ranges.
    parts = site.split(",")
    if len(parts) != 5 or not all(re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", x) for x in parts):
        raise ValueError("The live camera needs a complete spherical address.")
    return {**identity, "address": address, "clock": {"seconds": clock["seconds"], "paused": clock["paused"]},
            "arguments": list(args), "speedsMps": speeds, "towardDeg": int(args[1])}


def _sample(sampler, address, speed, deadline):
    try:
        proc = subprocess.run([sampler, address, str(speed)], stdin=subprocess.DEVNULL, capture_output=True,
                              timeout=max(0., deadline - time.monotonic()))
    except subprocess.TimeoutExpired as error:
        raise ValueError("Ray's shoreline sampler timed out.") from error
    if proc.returncode:
        raise ValueError(proc.stderr.decode(errors="replace").strip() or "Ray could not sample this terrain.")
    try:
        data = json.loads(proc.stdout)
        grid = base64.b64decode(data["map"], validate=True)
        waves = data["waves"]
        if (type(data["side"]) is not int or not 0 < data["side"] <= 1024 or len(grid) != data["side"] ** 2 or
                not _number(data["step"]) or data["step"] <= 0 or not _number(data["heading"]) or
                not _number(data["speed"]) or data["speed"] != speed or
                not isinstance(waves, list) or not 2 <= len(waves) <= 128):
            raise ValueError
        previous = 0
        for row in waves:
            if (not isinstance(row, list) or len(row) != 4 or any(not _number(n) or n < 0 for n in row)
                    or row[0] <= previous):
                raise ValueError
            previous = row[0]
    except (KeyError, TypeError, ValueError, OverflowError) as error:
        raise ValueError("Ray returned an invalid shoreline grid or wave table.") from error
    return data, grid


def run(args: list[str], session: dict, output: Path, ray: Path) -> dict:
    inputs = _inputs(args, session)
    build = ray.resolve().parent
    sampler = build / "wind_fetch"
    template = build.parent / "tools/liquid/fetch.html.in"
    if not sampler.is_file():
        raise ValueError("Build Ray's wind_fetch target beside the selected Ray executable.")
    if output.is_symlink() or not output.is_dir():
        raise ValueError("The private wind-fetch output directory is unavailable.")
    output = output.resolve()
    samples = []
    reports = []
    shared = None
    deadline = time.monotonic() + 45
    try:
        page = template.read_text(encoding="utf-8")
        if page.count("/*SAMPLE*/") != 1:
            raise ValueError("Ray's shoreline report template is incompatible.")
        provider = {"name": "ray.wind_fetch", "samplerSha256": hashlib.sha256(sampler.read_bytes()).hexdigest(),
                    "templateSha256": hashlib.sha256(page.encode()).hexdigest()}
        for number, speed in enumerate(inputs["speedsMps"], 1):
            data, grid = _sample(sampler, inputs["address"], speed, deadline)
            site = {"sideCells": data["side"], "stepM": data["step"], "headingDeg": data["heading"],
                    "waterCells": grid.count(0), "sha256": hashlib.sha256(grid).hexdigest()}
            if not site["waterCells"]:
                raise ValueError("No sea in the sampled area. Move closer to the coast.")
            if shared is not None and site != shared:
                raise ValueError("The shoreline changed between samples. Cannot compare these wind speeds.")
            shared = site
            data["toward"] = inputs["towardDeg"]
            samples.append(data)
            reports.append(str(output / f"wind-fetch-{number}.html"))

        details = {"reports": reports, "data": str(output / "wind-fetch.json"), "provider": provider,
                   "inputs": inputs, "grid": shared,
                   "waveColumns": ["fetchM", "totalSlopeVariance", "longWaveSlopeVariance", "heightRmsM"],
                   "results": [{"speedMps": sample["speed"], "waves": sample["waves"]} for sample in samples],
                   "notes": ["Assumes open liquid water and 9.81 m/s² gravity. The address does not identify sea ice or composition.",
                             "Wind is supplied by the caller. The session clock records the capture epoch. The terrain study is static.",
                             "Slope variance is dimensionless. Long waves have wavelengths above 2 m.",
                             "The interactive reports estimate upwind fetch. Grid edges give lower bounds.",
                             "Excludes individual lakes, remote swell, tides and wave breaking. Zero wind gives a flat model sea."]}
        speeds = " and ".join(f"{value:g}" for value in inputs["speedsMps"])
        summary = f"{shared['waterCells']:,} water cells · {speeds} m/s toward {inputs['towardDeg']}°"
        answer = {"summary": summary, "details": details}
        if len(json.dumps(answer, allow_nan=False)) > 60 * 1024:
            raise ValueError("Wind fetch exceeds the diagnostic response limit.")
        # The host created this private directory. Fixed exclusive names
        # prevent replacements, including writes through existing symlinks.
        for path, sample in zip(reports, samples):
            payload = json.dumps(sample, allow_nan=False).replace("<", r"\u003c")
            with Path(path).open("x", encoding="utf-8") as report:
                report.write(page.replace("/*SAMPLE*/", payload))
        with Path(details["data"]).open("x", encoding="utf-8") as record:
            json.dump(answer, record, ensure_ascii=False, allow_nan=False, indent=2)
            record.write("\n")
        return answer
    except OSError as error:
        raise ValueError(f"Wind fetch could not access a required file. {error}") from error

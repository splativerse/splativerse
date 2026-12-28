"""Bounded adapter for Ray's CPU shoreline sampler and interactive report."""
import base64
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import subprocess
import time

if __package__:
    from . import fetch_contrast
else:
    import fetch_contrast  # The isolated diagnostic runner imports its siblings directly.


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
    applied = pose.get("terrain")
    if not isinstance(applied, dict) or type(applied.get("frozenSea")) is not bool:
        raise ValueError("Sea phase unavailable. Wind fetch needs a live renderer reporting the sea state.")
    snapshot = {"seconds": clock["seconds"], "paused": clock["paused"]}
    if clock.get("explicit") is True:
        snapshot["explicit"] = True
        if any(not _number(item.get("epochSeconds")) or item["epochSeconds"] != clock["seconds"]
               for item in (pose, applied)):
            raise ValueError("The camera and terrain must match the requested simulation epoch.")
    elif "epochSeconds" in pose or "epochSeconds" in applied:
        raise ValueError("An explicit simulation epoch requires a matching session clock.")
    if applied["frozenSea"]:
        raise ValueError("The rendered sea is frozen. Open-water waves do not apply.")
    fraction = applied.get("seaFraction")
    if not _number(fraction) or not 0 < fraction <= 1:
        raise ValueError("Wind fetch needs a rendered sea with known coverage.")
    # Bounds match Ray's loader. Tension is stored as a float in the engine.
    min_tension = struct.unpack("f", struct.pack("f", 1e-4))[0]
    model = {}
    for key, lower, upper in (("gravityMps2", .001, 100), ("densityKgM3", 10, 30000),
                              ("tensionNPerM", min_tension, 1)):
        value = applied.get(key)
        if not _number(value) or not lower <= value <= upper:
            raise ValueError(f"Wind fetch needs a supported {key} from Ray's active sea.")
        model[key] = value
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
    return {**identity, "address": address, "clock": snapshot,
            "model": model, "seaFraction": fraction, "frozenSea": False,
            "arguments": list(args), "speedsMps": speeds, "towardDeg": int(args[1])}


_LOCATION = ("eastM", "northM", "directFetchM", "fetchM", "directEdge", "edge")


def _check_probe(probe, data):
    if type(probe["valid"]) is not bool:
        raise ValueError
    if not probe["valid"]:
        return
    if not all(type(probe[k]) is bool for k in ("edge", "directEdge")):
        raise ValueError
    for k in ("eastM", "northM"):
        if not _number(probe[k]) or abs(probe[k]) > data["step"] * data["side"] / 2:
            raise ValueError
    for k in ("directFetchM", "fetchM", "totalSlopeVariance", "longWaveSlopeVariance", "heightRmsM"):
        if not _number(probe[k]) or probe[k] < 0:
            raise ValueError


def _sample(sampler, inputs, speed, deadline):
    model = inputs["model"]
    parameters = [str(model[key]) for key in ("gravityMps2", "densityKgM3", "tensionNPerM")]
    try:
        proc = subprocess.run([sampler, inputs["address"], str(speed), *parameters, str(inputs["towardDeg"])], stdin=subprocess.DEVNULL, capture_output=True,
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
        if not _number(data["seaFraction"]) or not math.isclose(data["seaFraction"], inputs["seaFraction"], rel_tol=1e-6):
            raise ValueError("Sea coverage differs between the sampled address and the rendered terrain.")
        if data["toward"] != inputs["towardDeg"] or not all(
                _number(data["model"][k]) and math.isclose(data["model"][k], v, rel_tol=1e-6)
                for k, v in model.items()):
            raise ValueError
        _check_probe(data["probe"], data)
        if "contrast" in data:
            pair = data["contrast"]
            if pair["status"] == "available":
                for name in ("sheltered", "open"):
                    point = pair[name]
                    _check_probe(point, data)
                    if not point["valid"] or point["edge"] or point["directEdge"]:
                        raise ValueError
                if any(pair["open"][k] <= pair["sheltered"][k] for k in ("fetchM", "directFetchM")):
                    raise ValueError
            elif (pair["status"] != "unavailable" or not isinstance(pair["reason"], str)
                  or not 0 < len(pair["reason"]) <= 512):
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


def run(args: list[str], session: dict, output: Path, ray: Path | None) -> dict:
    inputs = _inputs(args, session)
    if ray is None:
        raise ValueError("Select a Ray installation with the wind_fetch sampler.")
    build = ray.resolve().parent
    sampler = build / "wind_fetch"
    template = build.parent / "tools/liquid/fetch.html.in"
    if not sampler.is_file():
        raise ValueError("Build Ray's wind_fetch target beside the selected Ray executable.")
    if output.is_symlink() or not output.is_dir():
        raise ValueError("The private wind-fetch output directory is unavailable.")
    output = output.resolve()
    samples = []
    contrasts = []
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
            data, grid = _sample(sampler, inputs, speed, deadline)
            site = {"sideCells": data["side"], "stepM": data["step"], "headingDeg": data["heading"],
                    "waterCells": grid.count(0), "sha256": hashlib.sha256(grid).hexdigest()}
            if not site["waterCells"]:
                raise ValueError("No sea in the sampled area. Move closer to the coast.")
            if shared is not None and site != shared:
                raise ValueError("The shoreline changed between samples. Cannot compare these wind speeds.")
            if not data["probe"]["valid"]:
                raise ValueError("No open sea in the visible report area. Move closer to the coast.")
            if samples and any(data["probe"][key] != samples[0]["probe"][key]
                               for key in _LOCATION):
                raise ValueError("The selected sea point changed between wind speeds.")
            pair = data.get("contrast", {"status": "unavailable",
                                         "reason": "This Ray sampler did not supply an open and sheltered comparison."})
            if contrasts and (pair["status"] != contrasts[0]["status"] or
                              (pair["status"] == "available" and any(
                                  pair[name][k] != contrasts[0][name][k]
                                  for name in ("open", "sheltered") for k in _LOCATION))):
                raise ValueError("The shoreline comparison changed between wind speeds.")
            contrasts.append(pair)
            shared = site
            samples.append(data)
            reports.append(str(output / f"wind-fetch-{number}.html"))

        details = {"reports": reports, "data": str(output / "wind-fetch.json"), "provider": provider,
                   "inputs": inputs, "grid": shared,
                   "waveColumns": ["fetchM", "totalSlopeVariance", "longWaveSlopeVariance", "heightRmsM"],
                   "results": [{"speedMps": sample["speed"], "waves": sample["waves"],
                                "model": sample["model"], "probe": sample["probe"], "contrast": contrast}
                               for sample, contrast in zip(samples, contrasts)],
                   "notes": ["Uses the rendered sea state and gravity. Grid locations and material values may be approximations.",
                             "Wind is supplied by the caller. The session clock records the capture epoch. The terrain study is static.",
                             "Slope variance is dimensionless. Long waves have wavelengths above 2 m.",
                             "The probe records the initial sea point relative to the camera in metres east and north. Grid edges give lower bounds.",
                             "Contrast uses the 10% and 90% points of one wet line through the probe in the central 60% of the grid. Offsets are metres east and north from inputs.address.",
                             "Both points require land on all five rays. Ray evaluates the spectrum at each measured fetch. Shelter means shorter fetch under the same wind.",
                             "Excludes individual lakes, remote swell, tides and wave breaking. Zero wind gives a flat model sea."]}
        speeds = " and ".join(f"{value:g}" for value in inputs["speedsMps"])
        summary = f"{shared['waterCells']:,} water cells · {speeds} m/s toward {inputs['towardDeg']}°"
        answer = {"summary": summary, "details": details}
        if len(json.dumps(answer, allow_nan=False)) > 60 * 1024:
            raise ValueError("Wind fetch exceeds the diagnostic response limit.")
        # The host created this private directory. Fixed exclusive names
        # prevent replacements, including writes through existing symlinks.
        for path, sample, contrast in zip(reports, samples, contrasts):
            payload = json.dumps(sample, allow_nan=False).replace("<", r"\u003c")
            with Path(path).open("x", encoding="utf-8") as report:
                comparison = fetch_contrast.table(sample, contrast, inputs["address"])
                report.write(page.replace("/*SAMPLE*/", payload).replace("</main>", comparison + "</main>", 1))
        with Path(details["data"]).open("x", encoding="utf-8") as record:
            json.dump(answer, record, ensure_ascii=False, allow_nan=False, indent=2)
            record.write("\n")
        return answer
    except OSError as error:
        raise ValueError(f"Wind fetch could not access a required file. {error}") from error

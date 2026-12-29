"""Match frames from a Ray or Navigator recording with camera or session samples."""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import subprocess
import sys


def check_timeline(stream, count, fps):
    """Check constant-rate movie slots independently of render cadence."""
    if count <= 0 or fps <= 0:
        raise ValueError("empty video or invalid frame rate")
    seen = repeats = 0
    previous = None
    for line in stream:
        pose = json.loads(line)
        if pose["frameNumber"] != seen or not math.isclose(
                pose["timeMs"], seen * 1000 / fps, abs_tol=1, rel_tol=0):
            raise ValueError(f"misaligned sample at movie frame {seen}")
        if pose.get("interface") != "Navigator":
            source = (pose.get("sceneSerial"), pose["lastRecordedFrame"])
            repeats += source == previous
            previous = source
        seen += 1
    if seen != count:
        raise ValueError(f"{count} video frames and {seen} samples")
    return repeats


def review(args):
    parser = argparse.ArgumentParser(prog="splat review", description=__doc__)
    parser.add_argument("movie", type=Path, help="MP4 with the matching .jsonl file")
    parser.add_argument("--at", type=float, default=0, help="start in seconds")
    parser.add_argument("--seconds", type=float, default=10, help="length of the section")
    parser.add_argument("--frames", type=int, default=6, choices=range(1, 13), metavar="1..12")
    parser.add_argument("--sheet", type=Path, help="write a new PNG contact sheet")
    parser.add_argument("--json", action="store_true", help="emit the full camera samples")
    parser.add_argument("--verify", action="store_true", help="check the entire recording against its log with ffprobe")
    opt = parser.parse_args(args)
    if not (0 <= opt.at and opt.seconds > 0 and math.isfinite(opt.at + opt.seconds)):
        parser.error("choose a nonnegative start and a positive duration")
    if not opt.movie.is_file() or opt.movie.suffix.lower() != ".mp4":
        parser.error("choose a recorded MP4")
    if opt.sheet and opt.sheet.suffix.lower() != ".png":
        parser.error("choose a .png file for the contact sheet")

    log = opt.movie.with_suffix(".jsonl")
    try:
        if opt.verify:
            video, = json.loads(subprocess.check_output([
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=nb_frames,avg_frame_rate", "-of", "json", opt.movie
            ]))["streams"]
            count = int(video["nb_frames"])
            with log.open() as stream:
                repeats = check_timeline(stream, count, Fraction(video["avg_frame_rate"]))
            print(f"{count} frames matched. {repeats} repeated Ray frame IDs.", file=sys.stderr)
        # Keep the requested chunk independent of the length of the recording.
        rows = []
        with log.open() as stream:
            for line in stream:
                pose = json.loads(line)
                seconds = pose["timeMs"] / 1000
                if seconds >= opt.at + opt.seconds:
                    break
                if seconds >= opt.at:
                    rows.append(pose)
    except (OSError, ValueError, TypeError, KeyError, ZeroDivisionError, subprocess.CalledProcessError) as exc:
        parser.error(f"Cannot read {log} ({exc})")
    if not rows:
        parser.error("no frames in the requested time range")
    count = min(len(rows), opt.frames)
    # Include arrival even when it occupies only the final second.
    samples = [rows[round(i * (len(rows) - 1) / max(1, count - 1))] for i in range(count)]
    for pose in samples:
        if opt.json:
            print(json.dumps(pose, separators=(",", ":")))
        elif pose.get("interface") == "Navigator":
            camera = pose["observer"]
            view = "pending" if pose.get("posePending") or "heightM" not in camera else (
                f'{camera["body"]} {camera["latitudeDeg"]:.5f},{camera["longitudeDeg"]:.5f} '
                f'{camera["heightM"]:.2f} m')
            host = pose.get("host", pose.get("scope")) or "?"
            candidate = pose.get("spot", pose.get("held")) or "none"
            print(f'{pose["timeMs"]/1000:8.3f}s  {pose["step"]}  '
                  f'host={host}  candidate={candidate}  observer={view}')
        else:
            location = pose.get("address") or pose["position"]
            active = pose.get("spectralMapping")
            requested = pose.get("requestedSpectralMapping")
            mapping = f"  spectrum={active}" if active else ""
            if requested and requested != active:
                mapping += f" (requested {requested})"
            print(f'{pose["timeMs"]/1000:8.3f}s  {pose["navigation"]:8}  {location}{mapping}')

    if opt.sheet:
        # Select by frame index so repeated poses still match the exact MP4 frame.
        indices = [int(p["frameNumber"]) for p in samples]
        select = "+".join(f"eq(n,{i})" for i in indices)
        columns = 1 if count == 1 else 2
        filters = (f"select='{select}',scale=640:-1,"
                   f"tile={columns}x{math.ceil(count/columns)}:nb_frames={count}:padding=4")
        try:
            subprocess.run(["ffmpeg", "-nostdin", "-n", "-v", "error", "-i", str(opt.movie.resolve()),
                            "-vf", filters, "-frames:v", "1", "-update", "1", str(opt.sheet.resolve())], check=True)
        except (OSError, subprocess.CalledProcessError) as exc:
            parser.error(f"Cannot write contact sheet ({exc})")

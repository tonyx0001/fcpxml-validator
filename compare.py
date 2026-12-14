"""Compare selected stream metadata from two ffprobe JSON reports."""
import argparse
import json
from fractions import Fraction
from pathlib import Path


def number(value):
    text = str(value)
    if len(text) > 32 or 'e' in text.lower():
        raise ValueError
    return Fraction(text.replace(':', '/'))


def aspect(stream):
    sar = stream.get("sample_aspect_ratio", "1:1")
    if sar in ("N/A", "0:1"):
        raise ValueError
    ratio = number(stream["width"]) * number(sar) / number(stream["height"])
    angle = next((entry["rotation"] for entry in stream.get("side_data_list", [])
                  if "rotation" in entry), stream.get("tags", {}).get("rotate", 0))
    if number(angle) % 90 or ratio <= 0:
        raise ValueError
    return 1 / ratio if number(angle) % 180 else ratio


def tracks(report):
    streams = report["streams"]
    video = next((s for s in streams if s["codec_type"] == "video"
                  and not s.get("disposition", {}).get("attached_pic")), None)
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    if video is None:
        raise ValueError
    return video, audio


def compare(source, output, tolerance_ms=50):
    src, before = tracks(source)
    dst, after = tracks(output)
    notes = []
    for field in ("color_range", "color_space", "color_transfer", "color_primaries"):
        a, b = src.get(field), dst.get(field)
        if any(x in (None, "", "unknown", "unspecified", "N/A") for x in (a, b)):
            notes.append(field + ": missing or unknown")
        elif a != b:
            notes.append(field + ": changed")
    try:
        a, b = aspect(src), aspect(dst)
        if abs(b / a - 1) > Fraction(1, 100):
            notes.append(f"display aspect changed: {a} -> {b}")
    except (KeyError, ValueError, ZeroDivisionError):
        notes.append("display aspect unavailable")
    if bool(before) != bool(after):
        notes.append("audio track added" if after else "audio track missing")

    def duration(stream):
        value = number(stream["duration"])
        if value < 0:
            raise ValueError
        return value

    for label, old, new in (("video", src, dst), ("audio", before, after)):
        if old and new:
            try:
                delta = (duration(new) - duration(old)) * 1000
                if abs(delta) > tolerance_ms:
                    notes.append(f"{label} duration change: {float(delta):+.2f} ms")
            except (KeyError, ValueError, ZeroDivisionError):
                notes.append(label + " duration unavailable")
    if before and after:
        try:
            def skew(video, audio):
                return number(audio["start_time"]) - number(video["start_time"])
            drift = (skew(dst, after) - skew(src, before)) * 1000
            if abs(drift) > tolerance_ms:
                notes.append(f"A/V start offset change: {float(drift):+.2f} ms")
        except (KeyError, ValueError, ZeroDivisionError):
            notes.append("A/V start offset unavailable")
    return notes


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--tolerance-ms", type=int, default=50)
    args = cli.parse_args()
    if args.tolerance_ms < 0:
        cli.error("Tolerance must be nonnegative.")
    try:
        results = compare(json.loads(args.source.read_bytes()),
                          json.loads(args.output.read_bytes()), args.tolerance_ms)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ZeroDivisionError):
        cli.error("Expected two readable ffprobe JSON reports with video streams.")
    for note in results:
        print("REVIEW:", note)
    print(f"{len(results)} item(s) to review")
    return int(bool(results))


if __name__ == "__main__":
    raise SystemExit(main())

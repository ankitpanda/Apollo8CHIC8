"""Find the time of least aggregate lake error from a sampled RMS curve.

This tests the last numerical step only. Use timing.py for the image fit.
Accepts both the fixed-time article series and timing.py's full profile.
No image files or dependencies outside the Python standard library needed.
"""
import argparse
import csv
import math
import statistics
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def minimum(series):
    """Interpolate the minimum of squared RMS from three equally spaced samples."""
    points = sorted(series)
    i = min(range(len(points)), key=lambda k: points[k][1])
    if i == 0 or i == len(points)-1:
        raise ValueError("Minimum at boundary. Extend the grid.")
    t = points[i][0]
    h = points[i+1][0] - t
    if h <= 0 or t-points[i-1][0] != h:
        raise ValueError("Need three evenly spaced times near the minimum")
    a, b, c = (v*v for _, v in points[i-1:i+2])
    if a-2*b+c <= 0:
        raise ValueError("No curvature around the minimum")
    return t + h*(a-c)/(2*(a-2*b+c))


def analyze(path):
    with path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    solutions = {}
    for model in ("flexible", "equal"):
        # Retain only the regular two-second grid. Exclude free-fit rows
        # and the distant comparison point when reading timing.py's file.
        series = [(float(r["seconds_from_0730"]), float(r["lake_rms_px"]))
                  for r in rows if r["model"] == model
                  and float(r["seconds_from_0730"]) % 2 == 0
                  and -60 <= float(r["seconds_from_0730"]) <= 180]
        if [t for t, _ in sorted(series)] != list(range(-60,181,2)):
            raise ValueError("Expected 121 regularly spaced points per model")
        solutions[model] = minimum(series)
    return solutions


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, nargs="?", default=ROOT/"article"/"profile.csv")
    args = parser.parse_args()
    print("Aggregate profile check only:", args.csv.name)
    solutions = analyze(args.csv)
    for model, t in solutions.items():
        time = datetime(1968,12,27,7,30) + timedelta(seconds=round(t))
        print(f"{model:9s} {time:%H:%M:%S} UTC (interpolated offset {t:+.3f} s)")

    if args.csv.resolve() == (ROOT/"article"/"profile.csv").resolve():
        with (ROOT/"article"/"times.csv").open(newline="") as f:
            times = [float(r["seconds_from_0730"]) for r in csv.DictReader(f)]
        if len(times) != 288:
            raise ValueError("Expected 288 settings")
        d = [v-solutions["flexible"] for v in times]
        rms = math.sqrt(statistics.mean(t*t for t in d))
        print(f"RMS offset {rms:.1f} s, {sum(abs(v)<=90 for v in d)} of {len(d)} within 90 s")
        print(f"Median offset from 07:30 UTC {statistics.median(times):.2f} s")

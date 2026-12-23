"""Run offline checks against a fresh analysis. Exit nonzero on any mismatch."""
import argparse
import csv
import math
from collections import Counter
from pathlib import Path

import numpy as np

import fetch_scans
import trajectory as tr

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "reference"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def same(a, b):
    if a == b:
        return True
    try:
        # Allow limited platform-dependent floating-point differences.
        return math.isclose(float(a), float(b), abs_tol=0.002, rel_tol=1e-9)
    except ValueError:
        return False


def verify(out):
    require(out.resolve() != BASE.resolve(), "Run on generated results, not reference/")
    for name, info in fetch_scans.SCANS.items():
        fetch_scans.check((ROOT/"images"/name).read_bytes(), *info)
    print("OK   Four input checksums")
    tables = {}
    files = sorted(BASE.glob("*.csv"))
    require(len(files) == 12, "Missing reference tables")
    for ref in files:
        a, b = read(ref), read(out/ref.name)
        require(len(a) == len(b), ref.name + " row count")
        for i, (expected, actual) in enumerate(zip(a, b), 2):
            require(list(expected) == list(actual), ref.name + " headers")
            for col, value in expected.items():
                require(same(value, actual[col]),
                        f"{ref.name}, line {i}, {col}: expected {value}, got {actual[col]}")
        print(f"OK   {ref.name} ({len(b)} rows)")
        tables[ref.stem] = b

    # Structural checks do not rely on the values in reference/.
    grid = tables["sensitivity"]
    factors = ["copy", "scale", "window_radius_px", "height_km", "channel", "edge_half_width_px"]
    require(len({tuple(row[k] for k in factors) for row in grid}) == len(grid) == 288, "grid")
    require(Counter(row["scale"] for row in grid) == {"flexible":144, "equal":144}, "model split")
    ref_time = float(tables["path"][0]["seconds_from_0730"])
    dif = [float(row["seconds_from_0730"])-ref_time for row in grid]
    require(sum(abs(s) <= 90 for s in dif) == 180, "90-second count")
    require(abs(math.sqrt(sum(s*s for s in dif)/len(dif))-89.48) < .02, "RMS")
    for model in ("equal", "flexible"):
        checks = {r["case"]:float(r["seconds_from_0730"]) for r in tables["checks"]
                  if r["model"] == model}
        for name, value in checks.items():
            if name.startswith("start_"):
                require(abs(value-checks["reference"]) < .02, "starting time dependence")
        errors = [float(r["error_px"]) for r in tables["lakes"] if r["model"] == model]
        rms = math.sqrt(sum(e**2 for e in errors)/5)
        require(len(errors) == 5 and abs(rms-min(float(r["lake_rms_px"])
                for r in tables["profile"] if r["model"] == model)) < .001, "profile RMS")
    for row in tables["frame_comparison"]:
        delta = float(row["aperture_L"])-float(row["annulus_L"])
        require(abs(delta-float(row["contrast_L"])) < .001, "contrast")
    # Confirm the epoch, coordinate map and the local orbit approximation.
    require(abs(tr.ENTRY-29232.8) < 1e-6, "entry epoch")
    np.testing.assert_allclose(tr.earth_point(0, 0), [tr.R, 0., 0.], atol=1e-8)
    entry = tr.position(tr.ENTRY)
    require(abs(math.degrees(math.atan2(entry[1], entry[0]))-176.891) < .002, "longitude")
    f = tr.interpolator()
    for t in (-330, ref_time, 395):
        require(np.linalg.norm(f(t)-tr.position(t)) < .001, "interpolation over 1 m")
    print("OK   Geometry, grid, fit, starting times and contrast")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT/"results")
    verify(parser.parse_args().out)

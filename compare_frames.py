"""Measure a selected Earth-relative location on three Apollo 8 PAA scans.

Run `python compare_frames.py --images images --out results` with NumPy >= 1.20
and Pillow. The input is the unrotated 4400 x 4600 JPEG series AS08-16-2650
through 2652. The search windows and the feature coordinate are scan-specific.

Coordinates index pixel centers, starting at (0, 0) in the upper left. A complex
number x + iy represents an image point. Positive rotation is clockwise as
displayed. The map from the first frame to another is z' = a*z + b.

Pillow L is 8-bit display luma. Film response, exposure, cloud structure and
scan processing affect these values. The feature was selected in frame 2650.
These measurements cannot establish a physical cause, duration or significance.
"""

import argparse
import csv
from pathlib import Path

import numpy as np
from PIL import Image


FEATURE = 2468 + 2599j
FRAMES = (2650, 2651, 2652)


def load_scan(directory, frame):
    path = directory / f"AS08-16-{frame}.jpg"
    with Image.open(path) as image:
        if image.size != (4400, 4600):
            raise ValueError(f"{path} has size {image.size}, expected (4400, 4600)")
        return np.asarray(image.convert("L"))


def limb_center(scan):
    """Initialize translation with a circle fit to the right limb above the spot."""
    y = np.arange(1950, 2411, 2)
    bright = scan[y, 2100:2800][:, ::-1] > 90
    x = 2799 - np.argmax(bright, axis=1)
    keep = bright.any(axis=1) & (x > 2250) & (x < 2799)
    # Solve 2*cx*x + 2*cy*y + k = x^2 + y^2 and trim radial outliers.
    matrix = np.column_stack((2*x, 2*y, np.ones(len(y))))
    for _ in range(3):
        if keep.sum() < 150:
            raise ValueError("Too few limb samples. Check scan size and orientation.")
        cx, cy, k = np.linalg.lstsq(matrix[keep], (x*x + y*y)[keep], rcond=None)[0]
        radius = np.sqrt(k + cx*cx + cy*cy)
        keep &= np.abs(np.hypot(x - cx, y - cy) - radius) < 2.5
    return cx + 1j*cy


def coarse_rotation(reference, target, center, target_center):
    """Search roll using a central portion of Earth well inside the feature radius."""
    y, x = np.mgrid[1940:2650:5, 2310:2660:5]
    z = x + 1j*y
    use = (abs(z - center) < 270) & (abs(z - FEATURE) > 95) & (reference[y, x] > 85)
    values = reference[y[use], x[use]]
    offsets = z[use] - center

    def score(rotation):
        points = target_center + rotation * offsets
        samples = target[np.rint(points.imag).astype(int), np.rint(points.real).astype(int)]
        return np.corrcoef(values, samples)[0, 1]

    rotations = np.exp(1j * np.deg2rad(np.arange(-10, 10.01, 0.25)))
    return max(rotations, key=score)


def bilinear(scan, points):
    """Interpolate only for matching. Aperture measurements use original pixels."""
    x, y = points.real.astype(int), points.imag.astype(int)
    u, v = points.real - x, points.imag - y
    top = (1 - u) * scan[y, x] + u * scan[y, x + 1]
    bottom = (1 - u) * scan[y + 1, x] + u * scan[y + 1, x + 1]
    return (1 - v) * top + v * bottom


def match_offset(template, search_area):
    """Find a normalized correlation peak within +/-6 px of a predicted patch."""
    windows = np.lib.stride_tricks.sliding_window_view(search_area, (41, 41))
    # Compare every second pixel in each 41 x 41 patch, at every trial shift.
    samples = windows[:, :, ::2, ::2]
    samples = samples - samples.mean(axis=(-2, -1), keepdims=True)
    template = template - template.mean()
    numerator = (template * samples).sum(axis=(-2, -1))
    norm = np.sqrt((template**2).sum() * (samples**2).sum(axis=(-2, -1)))
    scores = numerator / np.maximum(norm, 1e-12)
    row, col = np.unravel_index(scores.argmax(), scores.shape)
    peak = scores[row, col]
    if peak < 0.8 or row in (0, 12) or col in (0, 12):
        return None

    # Fit three-point parabolas about the maximum in x and y.
    def refine(left, right):
        curvature = 2*peak - left - right
        return 0.5 * (right - left) / curvature if curvature > 0 else 0.0

    dx = refine(scores[row, col - 1], scores[row, col + 1])
    dy = refine(scores[row - 1, col], scores[row + 1, col])
    return (col - 6 + dx) + 1j * (row - 6 + dy)


def correspondences(reference, target):
    """Match cloud texture on a fixed grid. No search patch contains the spot."""
    center, other = limb_center(reference), limb_center(target)
    rotation = coarse_rotation(reference, target, center, other)
    sy, sx = np.mgrid[-26:27, -26:27]
    offsets = rotation * (sx + 1j*sy)
    pairs = []
    for y in range(1980, 2630, 40):
        for x in range(2330, 2670, 40):
            p = x + 1j*y
            if abs(p - center) > 330 or abs(p - FEATURE) < 60:
                continue
            template = reference[y-20:y+21:2, x-20:x+21:2]
            if template.std() < 5:
                continue
            q = other + rotation * (p - center)
            shift = match_offset(template, bilinear(target, q + offsets))
            if shift is not None:
                pairs.append((p, q + rotation * shift))
    if len(pairs) < 20:
        raise ValueError("Too few matching cloud patches to register the scans.")
    return np.asarray(pairs).T


def register(reference, target):
    """Robust similarity fit with separate local checks near the feature."""
    p, q = correspondences(reference, target)
    checks = abs(p - FEATURE) < 95  # patch centers 60 to <95 px away
    keep = ~checks
    # Complex least squares jointly estimates rotation, scale and translation.
    matrix = np.column_stack((p, np.ones(len(p))))
    for _ in range(6):
        if keep.sum() < 20 or not checks.any():
            raise ValueError("Insufficient fit or check patches.")
        a, b = np.linalg.lstsq(matrix[keep], q[keep], rcond=None)[0]
        residuals = abs(a*p + b - q)
        refined = keep & (residuals <= 1.5)
        if np.array_equal(keep, refined):
            break
        keep = refined
    else:
        raise ValueError("The registration fit did not converge.")
    stats = {
        "fit_patches": int(keep.sum()),
        "fit_median_px": round(float(np.median(residuals[keep])), 4),
        "check_patches": int(checks.sum()),
        "check_median_px": round(float(np.median(residuals[checks])), 4),
        "check_max_px": round(float(np.max(residuals[checks])), 4),
    }
    return a, b, stats


def measure(scan, point):
    """Compare a radius-3 disk to an inclusive radius-7 to radius-12 annulus."""
    x, y = round(point.real), round(point.imag)
    dy, dx = np.mgrid[-12:13, -12:13]
    radius = np.hypot(dx, dy)
    disk = radius <= 3
    ring = (radius >= 7) & (radius <= 12)

    def means(cx, cy):
        values = scan[cy + dy, cx + dx]
        return values[disk].mean(), values[ring].mean()

    aperture, background = means(x, y)
    # Sensitivity to rounding and small alignment errors. This is no error bar.
    contrasts = []
    for cy in range(y - 1, y + 2):
        for cx in range(x - 1, x + 2):
            local, surrounding = means(cx, cy)
            contrasts.append(local - surrounding)
    extra = {}
    for r in (2, 4, 5):
        local = scan[y + dy, x + dx][radius <= r].mean()
        extra[f"contrast_r{r}_L"] = round(float(local - background), 4)
    return {
        **extra,
        "pixel_x": x, "pixel_y": y,
        "aperture_L": round(float(aperture), 4),
        "annulus_L": round(float(background), 4),
        "contrast_L": round(float(aperture - background), 4),
        "min_3x3_L": round(float(min(contrasts)), 4),
        "max_3x3_L": round(float(max(contrasts)), 4),
    }


def compare(directory):
    reference = load_scan(directory, FRAMES[0])
    for frame in FRAMES:
        if frame == FRAMES[0]:
            scan, a, b, stats = reference, 1+0j, 0j, {}
        else:
            scan = load_scan(directory, frame)
            a, b, stats = register(reference, scan)
        point = a * FEATURE + b
        yield {
            "frame": f"AS08-16-{frame}",
            "scale": round(float(abs(a)), 9),
            "clockwise_deg": round(float(np.angle(a, deg=True)), 7),
            "tx_px": round(float(b.real), 5), "ty_px": round(float(b.imag), 5),
            "projected_x": round(float(point.real), 4),
            "projected_y": round(float(point.imag), 4),
            **measure(scan, point), **stats,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--images", type=Path, default=Path("images"))
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args()
    rows = list(compare(args.images))
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / "frame_comparison.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[-1]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(f"{row['frame']}  ({row['pixel_x']}, {row['pixel_y']})  "
              f"aperture minus annulus {row['contrast_L']:+.2f} L  "
              f"3x3 range [{row['min_3x3_L']:+.2f}, {row['max_3x3_L']:+.2f}]")
    print(f"Wrote {path}. Values are uncalibrated 8-bit JPEG luma differences.")


if __name__ == "__main__":
    main()

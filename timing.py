"""Estimate the shutter time of AS08-16-2650 from the limb and five landmarks."""
import argparse
import csv
import hashlib
import itertools
from datetime import timedelta
from pathlib import Path

import numpy as np
from PIL import Image

import trajectory as tr

ROOT = Path(__file__).resolve().parent
FILES = {
    "archive": ("AS08-16-2650.jpg", (4400, 4600), (2086, 2307, 366),
                "1a69d6675098ab44e63aadfc2f6656844faf69b969241303d741247bbe46df75"),
    "journal": ("as08-16-2650hr.jpg", (2992, 2992), (1346, 1536, 263),
                "2bda1c609cfe526049d0fd95efdf5606d20173d29ec48a635ab9ec4a41f00c32"),
}


def inputs(name, folder):
    filename, size, initial, digest = FILES[name]
    path = folder / filename
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected JPEG bytes for {filename}. See SOURCES.md")
    with Image.open(path) as image:
        if image.size != size:
            raise ValueError(f"Wrong dimensions for {filename}")
        rgb = np.asarray(image.convert("RGB"))
    if name == "archive":
        rgb = rgb[::-1, ::-1]
    return rgb, np.array(initial, dtype=float)


def landmarks():
    with (ROOT / "landmarks.csv").open(newline="") as f:
        return list(csv.DictReader(f))


def measure(rgb, rows, name, radius):
    """Rediscover local centers from the JPEG, independent of any trial time."""
    y, x = np.mgrid[-radius:radius+1, -radius:radius+1]
    centers = []
    for row in rows:
        u, v = int(row[name+"_x"]), int(row[name+"_y"])
        light = rgb[v+y, u+x].mean(axis=2)
        base = np.median(light)
        weight = np.maximum(0, light - (base + 0.25*(light.max()-base)))**2
        if weight.sum() == 0:
            raise ValueError("No local contrast at "+row["lake"])
        centers.append([u + np.average(x, weights=weight), v + np.average(y, weights=weight)])
    return np.array(centers).T


def sample(plane, x, y):
    i, j = x.astype(int), y.astype(int)
    u, v = x-i, y-j
    return ((1-v)*((1-u)*plane[j, i] + u*plane[j, i+1])
            + v*((1-u)*plane[j+1, i] + u*plane[j+1, i+1]))


def edge(plane, center, width, coarse=False):
    """Locate the outward drop in brightness on each of many radial cuts."""
    t = np.linspace(-1.405, 1.405, 400 if coarse else 300)
    u, v = -np.cos(t), np.sin(t)
    x, y, r = center
    if coarse:
        # A rough oblate ellipse only for centering subsequent search windows.
        q = 1 - .00335*(u*np.sin(.34) - v*np.cos(.34))**2
        design = np.column_stack((u, v, np.ones_like(u)))
    for span in ([37, 18, 10, 8, 7] if coarse else [10]):
        radial = np.arange(-span, span + (.1 if coarse else 0), .25)[None, :]
        rr = radial + (r*q[:, None] if coarse else r)

        def at(offset):
            return sample(plane, x+u[:, None]*(rr+offset), y+v[:, None]*(rr+offset))

        g = at(-width) - at(width)
        peak = radial[0, g.argmax(axis=1)]
        weights = np.maximum(0, g)**2 * (abs(radial - peak[:, None]) < 2*width)
        offset = (weights @ radial[0]) / (weights.sum(axis=1) + 1e-9)
        if not coarse:
            # Average the absolute radii so the small stabilizer is applied
            # in the same coordinate system for every final edge cut.
            radius = (weights @ (r+radial[0])) / (weights.sum(axis=1) + 1e-9)
            return np.array([x+u*radius, y+v*radius])
        w = np.clip(g.max(axis=1)/65, .1, 1) / (1+(offset/max(2, .2*span))**2)
        dx, dy, dr = np.linalg.lstsq(design*w[:, None], offset*w, rcond=None)[0]
        x, y, r = x+dx, y+dy, r+dr
    return np.array([x, y, r])


def basis(position, t):
    p = position(t)
    z = tr.unit(p)
    y = tr.unit(np.cross(z, tr.sun(t)))
    x = np.cross(y, z)
    k = np.sqrt(p @ p - tr.R**2) / tr.R
    return p, x, y, z, k


def matrix(m, radius):
    angle = m[3] / radius
    c, s = np.cos(angle), np.sin(angle)
    r, u, v = radius + m[2], m[4], m[5]
    return np.array([[r+u, v], [v, r-u]]) @ np.array([[c, s], [-s, c]])


def project(b, points):
    p, x, y, z, k = b
    return np.array([-x @ points, y @ points])*k / (np.linalg.norm(p) - z @ points)


def solve(position, seed, limb, height, xyz, observed, flexible=True,
          omit=None, start=0., fixed=False):
    """Fit center/radius/shape from the limb. Fit roll/time from the lakes."""
    radius = seed[2]
    m = np.array([0., 0., -radius*height/tr.R, .066*radius, 0., 0.])
    indices = [0, 1, 2, 4, 5] if flexible else [0, 1, 2]
    steps = .001*np.eye(6)
    t = float(start)
    polar = tr.R * np.sqrt(1-tr.E2)
    stretch = np.array([1, 1, (tr.R+height)/(polar+height)])
    use = np.ones(observed.shape[1], dtype=bool)
    if omit is not None:
        use[omit] = False

    def rim(params):
        p, x, y, z, k = b
        offset = limb - (seed[:2]+params[:2])[:, None]
        plane = np.linalg.inv(matrix(params, radius)) @ offset
        rays = -z[:, None] + (-x[:, None]*plane[0] + y[:, None]*plane[1])/k
        # Rescale the polar axis to convert tangent-to-ellipsoid into tangent-to-sphere.
        q, rays = p*stretch, rays*stretch[:, None]
        closest = q[:, None] - rays*((q @ rays) / (rays*rays).sum(axis=0))
        return (np.linalg.norm(closest, axis=0) - (tr.R+height))*radius/tr.R

    def predict(time, params):
        normalized = project(basis(position, time), xyz)
        return (seed[:2]+params[:2])[:, None] + matrix(params, radius) @ normalized

    def errors(time, params):
        return (predict(time, params) - observed)[:, use].T.ravel()

    for _ in range(10):
        b = basis(position, t)
        e = rim(m)
        jac = np.column_stack([(rim(m+steps[i])-rim(m-steps[i]))/.002 for i in indices])
        w = 1/np.sqrt(1 + (e/.65)**2)
        dm = np.linalg.lstsq(jac*w[:, None], -e*w, rcond=None)[0]
        m[indices] += dm
        cols = [(errors(t, m+steps[3]) - errors(t, m-steps[3]))/.002]
        if not fixed:
            cols.append((errors(t+3, m) - errors(t-3, m))/6.)
        ds = np.linalg.lstsq(np.column_stack(cols), -errors(t, m), rcond=None)[0]
        m[3] += ds[0]
        if not fixed:
            t += ds[1]
        if max(abs(dm).max(), abs(ds).max()) < 1e-6:
            break
    b = basis(position, t)
    coords = predict(t, m)
    distances = np.linalg.norm(coords-observed, axis=0)
    return dict(seconds=t, rms=np.sqrt(np.mean(distances[use]**2)),
                scatter=np.std(rim(m)), stretch=200*m[4]/radius,
                xy=coords, residuals=distances, params=m)


def utc(seconds):
    return (tr.T0 + timedelta(seconds=float(seconds))).strftime("%H:%M:%S.%f")[:-3]


def write_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(float(v), 6) if isinstance(v, (float, np.floating)) else v
                             for k,v in row.items()})


def pick_table(path):
    """Read user-picked landmarks in the archive scan's native orientation."""
    with path.open(encoding="utf-8-sig", newline="") as f:
        data = list(csv.DictReader(f))
    rows = landmarks()
    by_name = {r["lake"]: r for r in data}
    if len(data) != 5 or set(by_name) != {r["lake"] for r in rows}:
        raise ValueError("Provide one row per lake named in landmarks.csv")
    xy = []
    for row in rows:
        entry = by_name[row["lake"]]
        for field in ("lat_deg", "lon_deg"):
            row[field] = float(entry[field])
        xy.append([4399 - float(entry["native_x"]), 4599 - float(entry["native_y"])])
    obs = np.array(xy).T
    seeds = np.array([[float(r["archive_x"]), float(r["archive_y"])] for r in rows]).T
    if not np.isfinite(obs).all() or np.max(np.abs(obs-seeds)) > 30:
        raise ValueError("Check pixel orientation and units against the archive scan")
    return rows, obs


def transfer(points, source, target):
    """Map oriented archive picks to the journal copy using a texture registration."""
    theta, k, dx, dy = -1.082613731e-5, 0.99894368646, 0.0314548267, -0.0749376053
    c, s = np.cos(theta), np.sin(theta)
    transformed = np.array([[c, s], [-s, c]]) @ (points-source[:2, None])
    return (target[:2]+[dx, dy])[:, None]+transformed*(k*target[2]/source[2])


def analyze(images, out, picks=None, original_tides=False):
    out.mkdir(exist_ok=True, parents=True)
    rows, manual = pick_table(picks) if picks is not None else (landmarks(), None)
    places = [tr.earth_point(*np.array([[float(r[prefix+"lat_deg"]),
                                         float(r[prefix+"lon_deg"])] for r in rows]).T)
              for prefix in ("", "alt_")]
    pos = tr.interpolator(original_tides=original_tides)
    variants, points, profiles, omitted, checks = [], [], [], [], []
    solutions = {}
    for name in FILES:
        rgb, initial = inputs(name, images)
        seed = edge(rgb[:, :, 1], initial, 2, coarse=True)
        if name == "archive":
            reference_radius = seed[2]
            archive_seed = seed
        scale = seed[2]/reference_radius
        if manual is None:
            targets = {s:measure(rgb, rows, name, round(s*scale)) for s in [4, 6]}
        else:
            chosen = manual if name == "archive" else transfer(manual, archive_seed, seed)
            seeds = [dict(row, **{name+"_x":round(x), name+"_y":round(y)})
                     for row, (x, y) in zip(rows, chosen.T)]
            targets = {0:chosen, 6:measure(rgb, seeds, name, round(6*scale))}
        limbs = {(ch, w):edge(rgb[:, :, ch], seed, w*scale)
                 for ch, w in itertools.product(range(3), range(1, 5))}
        for s, free, h, (ch, w) in itertools.product(targets, [True, False], [15,30,45], limbs):
            result = solve(pos, seed, limbs[ch, w], h, places[0], targets[s], free)
            variants.append(dict(copy=name, scale="flexible" if free else "equal",
                                 window_radius_px=round(s*scale), height_km=h, channel="RGB"[ch],
                                 edge_half_width_px=w*scale, seconds_from_0730=result["seconds"],
                                 lake_rms_px=result["rms"], edge_sd_px=result["scatter"],
                                 differential_pct=result["stretch"]))
        if name != "archive":
            continue
        limb, obs = limbs[1, 2], targets[4 if manual is None else 0]
        write_rows(out/"edge.csv", [dict(index=i, x_px=x, y_px=y) for i,(x,y) in enumerate(limb.T)])
        for free in (True, False):
            label = "flexible" if free else "equal"
            args = (seed, limb, 30, places[0], obs, free)
            ref = solve(pos, *args)
            solutions[label] = ref
            for i, row in enumerate(rows):
                points.append(dict(model=label, lake=row["lake"], measured_x=obs[0,i],
                                    measured_y=obs[1,i], fit_x=ref["xy"][0,i], fit_y=ref["xy"][1,i],
                                    error_px=ref["residuals"][i]))
                dropped = solve(pos, *args, omit=i)
                omitted.append(dict(model=label, omitted=row["lake"], seconds_from_0730=dropped["seconds"],
                                   prediction_error_px=dropped["residuals"][i]))
            for sec in [*range(-60,181,2), ref["seconds"], 1020]:
                trial = solve(pos, *args, start=sec, fixed=True)
                profiles.append(dict(model=label, seconds_from_0730=sec, lake_rms_px=trial["rms"]))
            for case, model, xyz, start in [
                ("reference", pos, places[0], 0.), ("alternate_geography", pos, places[1], 0.),
                ("previous_day_start", pos, places[0], -86400.),
                ("start_minus_30min", pos, places[0], -1800.), ("start_plus_30min", pos, places[0], 1800.),
                ("start_minus_5min", pos, places[0], -300.), ("start_plus_5min", pos, places[0], 300.),
                ("15s_step", tr.interpolator(step=15, original_tides=original_tides), places[0], 0.),
                ("no_tides", tr.interpolator(tides=False), places[0], 0.),
                ("other_tide_frame", tr.interpolator(original_tides=not original_tides), places[0], 0.),
                ("no_J2", tr.interpolator(j2=False, original_tides=original_tides), places[0], 0.)]:
                fit = solve(model, seed, limb, 30, xyz, obs, free, start=start)
                checks.append(dict(model=label, case=case, seconds_from_0730=fit["seconds"],
                                   lake_rms_px=fit["rms"]))
        t = solutions["flexible"]["seconds"]
        fly = tr.position(t, original_tides=original_tides)
    for file, data in [("sensitivity", variants), ("lakes", points), ("profile", profiles),
                       ("holdout", omitted), ("checks", checks)]:
        write_rows(out/(file+".csv"), data)
    ts = np.array([v["seconds_from_0730"] for v in variants])
    lines = ["AS08-16-2650 | 27 December 1968 | UTC"]
    for label, fit in solutions.items():
        errors = [x["prediction_error_px"] for x in omitted if x["model"] == label]
        lines.append(f"{label}: {utc(fit['seconds'])}, lake RMS {fit['rms']:.4f} px, "
                     f"edge SD {fit['scatter']:.4f} px, scale difference {fit['stretch']:.4f}%, "
                     f"holdout RMS {np.sqrt(np.mean(np.square(errors))):.4f} px")
    lines.extend([f"{len(ts)} settings, RMS offset from flexible reference {np.sqrt(np.mean((ts-t)**2)):.2f} s",
                  f"min / median / max: {utc(ts.min())} / {utc(np.median(ts))} / {utc(ts.max())}",
                  f"Within 90 s: {sum(abs(ts-t)<=90)} of {len(ts)}",
                  f"Distance to Earth center {np.linalg.norm(fly):.1f} km"])
    summary = "\n".join(lines)+"\n"
    (out/"summary.txt").write_text(summary, encoding="utf-8", newline="\n")
    print(summary, end="")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--images", type=Path, default=ROOT/"images")
    ap.add_argument("--out", type=Path, default=ROOT/"results")
    ap.add_argument("--picks", type=Path, help="CSV of manual geographic and native image coordinates")
    ap.add_argument("--original-tides", action="store_true", help="Reproduce the article's approximate tide convention")
    cfg = ap.parse_args()
    analyze(cfg.images, cfg.out, cfg.picks, cfg.original_tides)

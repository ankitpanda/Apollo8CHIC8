"""Post-fit checks. No external event time enters the photographic estimate."""
import argparse
from pathlib import Path

import numpy as np

import timing
import trajectory as tr

# JMA Table 11. Nonblank rows only. East positive. UTC minutes after midnight.
BAROGRAPHS = [
    ("Kushiro", 42+59/60, 144+24/60, 11*60+16),
    ("Akita", 39+43/60, 140+6/60, 10*60+59),
    ("Wajima", 37+23/60, 136+54/60, 10*60+49),
    ("Tokyo", 35+41/60, 139+46/60, 11*60+5),
    ("Yonago", 35+26/60, 133+21/60, 10*60+42),
    ("Murotomisaki", 33+15/60, 134+11/60, 10*60+49),
    ("Kagoshima", 31+34/60, 130+33/60, 10*60+39),
]


def distances(lat, lon):
    a, b = np.deg2rad([lat, lon])
    la, lo = np.deg2rad(np.array([row[1:3] for row in BAROGRAPHS]).T)
    return 6371*np.arccos(np.sin(a)*np.sin(la)+np.cos(a)*np.cos(la)*np.cos(b-lo))


def pressure_check(lat, lon):
    d = distances(lat, lon)
    times = np.array([row[3] for row in BAROGRAPHS], dtype=float)
    slope, intercept = np.polyfit(d, times, 1)
    residuals = times - (intercept + slope*d)
    sigma = np.sqrt(residuals @ residuals / (len(d)-2))
    se = sigma*np.sqrt(1/len(d) + d.mean()**2 / np.sum((d-d.mean())**2))
    return dict(lat=lat, lon=lon, utc_minutes=intercept, speed_m_s=1000/(60*slope),
                formal_se_minutes=se)


def run(images, out, picks=None, original_tides=False):
    out.mkdir(exist_ok=True, parents=True)
    # Recompute the default independently of any files under results/.
    pos = tr.interpolator(original_tides=original_tides)
    rgb, rough = timing.inputs("archive", images)
    center = timing.edge(rgb[:, :, 1], rough, 2, coarse=True)
    limb = timing.edge(rgb[:, :, 1], center, 2)
    if picks is None:
        rows = timing.landmarks()
        obs = timing.measure(rgb, rows, "archive", 4)
    else:
        rows, obs = timing.pick_table(picks)
    xyz = tr.earth_point(*np.array([[float(r["lat_deg"]), float(r["lon_deg"])] for r in rows]).T)
    fit = timing.solve(pos, center, limb, 30, xyz, obs)
    t, params = fit["seconds"], fit["params"]
    print("Photo fit (UTC):", timing.utc(t))
    projection = timing.matrix(params, center[2])
    b = timing.basis(pos, t)
    x, y = np.array([4399, 4599]) - [2468, 2599]
    print("Selected pixel in rotated copy:", x, y)
    sites = []
    # Broad test-area proxy only. A height is measured above the reference ellipsoid.
    for h in (0, 4, 8):
        p = tr.earth_point(40.8, 89.8, h)
        point = center[:2]+params[:2]+projection @ timing.project(b, p)
        km = np.linalg.norm(pos(t) - p)
        sites.append(dict(lat=40.8, lon=89.8, height_km=h, x=point[0], y=point[1],
                          offset_px=np.linalg.norm(point-[x,y]), distance_km=km, delay_s=km/299792.458))
    timing.write_rows(out/"site.csv", sites)
    print("Test-area offset at 4 km (pixels):", round(sites[1]["offset_px"], 3))
    offsets = []
    for flexible in (True, False):
        for h in (15, 30, 45):
            candidate = timing.solve(pos, center, limb, h, xyz, obs, flexible)
            u, m = candidate["seconds"], candidate["params"]
            model = timing.matrix(m, center[2])
            site = timing.project(timing.basis(pos, u), tr.earth_point(40.8, 89.8, 4))
            px = center[:2] + m[:2] + model @ site
            offsets.append(dict(model="flexible" if flexible else "equal", limb_km=h,
                                seconds_from_0730=u, x=px[0], y=px[1],
                                offset_px=np.linalg.norm(px-[x, y])))
    timing.write_rows(out/"site_sensitivity.csv", offsets)
    # Ascertain how far the five predicted points move for a 60 s change after refitting.
    later = timing.solve(pos, center, limb, 30, xyz, obs, start=t+60, fixed=True)
    delta = np.linalg.norm(later["xy"]-fit["xy"], axis=0)
    timing.write_rows(out/"movement.csv",
                      [dict(lake=row["lake"], x0=fit["xy"][0,i], y0=fit["xy"][1,i],
                            x60=later["xy"][0,i], y60=later["xy"][1,i], shift_px=delta[i])
                       for i, row in enumerate(rows)])
    print("60 s movement after refitting, RMS pixels:", round(np.sqrt(np.mean(delta**2)), 3))
    t_max = .0417 * 3000**.44
    print(f"Low-altitude model, 3000 kt: second peak {t_max:.2f} s, "
          f"effective thermal duration {10*t_max:.2f} s")
    # Distinct atmospheric timing check. Sensitivity to location matters.
    checks = [pressure_check(lat, lon) for lat,lon in [(40.,90.), (40.8,89.8)]]
    timing.write_rows(out/"pressure.csv", checks)
    for row in checks:
        print(f"Air waves ({row['lat']}, {row['lon']}): "
              f"{timing.utc((row['utc_minutes']-450)*60)} UTC, "
              f"formal SE {row['formal_se_minutes']:.1f} min")
    # Downsample the path in its approximate orbital plane. Axis 1 points from Earth
    # to Apollo at the fit. Positive axis 2 points toward the entry side of the path.
    def inertial(sec):
        return tr.rz(tr.OMEGA*sec) @ tr.position(sec, original_tides=original_tides)
    first, last = inertial(t), inertial(tr.ENTRY)
    i = tr.unit(first)
    j = tr.unit(last-(last @ i)*i)
    path = []
    for sec in [t, *range(600, 29232, 600), tr.ENTRY]:
        p = inertial(sec)
        path.append(dict(seconds_from_0730=sec, x_km=p@i, y_km=p@j,
                         radius_km=np.linalg.norm(p), off_plane_km=p@np.cross(i, j)))
    timing.write_rows(out/"path.csv", path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--images", type=Path, default=timing.ROOT/"images")
    parser.add_argument("--out", type=Path, default=timing.ROOT/"results")
    parser.add_argument("--picks", type=Path, help="The same manual input used with timing.py")
    parser.add_argument("--original-tides", action="store_true", help="Reproduce the article's approximate tide convention")
    args = parser.parse_args()
    run(args.images, args.out, args.picks, args.original_tides)

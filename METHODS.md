# How to check the Apollo 8 exposure time

## Start with the article's curve

Run `python profile_check.py` from the repository root. No third-party packages are needed. The first result is **07:30:17 UTC on December 27, 1968**.

[The article data](article/profile.csv) give the aggregate error of the five lakes for 121 trial times per model, from 07:29 to 07:33 at two-second intervals. Each trial fixes the time, then refits camera roll and the outline. There is no 17-second row. Find the smallest error. Square that error and the errors on either side to obtain three mean square errors a, b and c in time order. For spacing h and central time t, the vertex of the local parabola is

```text
t + h (a − c) / [2 (a − 2b + c)]
```

This gives 17.408 seconds after 07:30. The direct alternating fit gave 17.411 seconds. The equal-scale curve gives 94.229 seconds, compared with 94.333 from the alternating fit. Subsecond differences between estimators are negligible for these images. [The article timing series](article/times.csv) gives the 288 fitted times grouped by model and rounded to hundredths. The check recomputes the RMS offset and counts the settings within 90 seconds of the interpolated result.

This step checks the numerical inference from the curve. It cannot validate how the original five hand-picked coordinates were chosen. The following experiment goes back to the photographs with a separate, fully specified set of measurements. It gives 23.774 seconds after 07:30. Holding those measurements fixed and using the article’s approximate tide convention gives 23.418 seconds. Thus about six seconds of the difference comes from landmark choices and 0.36 seconds from the trajectory convention.

## Images and ground positions

The [scan manifest](SOURCES.md) gives file identities, orientation and provenance. NASA catalogs [2650](https://eol.jsc.nasa.gov/SearchPhotos/photo.pl?mission=AS08&roll=16&frame=2650), [2651](https://eol.jsc.nasa.gov/SearchPhotos/photo.pl?mission=AS08&roll=16&frame=2651) and [2652](https://eol.jsc.nasa.gov/SearchPhotos/photo.pl?mission=AS08&roll=16&frame=2652). These records supply no shutter time used here. For the sequence and date see [Clouds Across the Moon, §4.1.7](https://onebigmonkey.com/apollo/CATM2/A08/07/a08_day07.html). The hypothesis was known before the analysis. The exposure fit does not constrain the time to the event or include the spot as a landmark.

Pixel centers start at zero, with x right and y down. Rotate the 4400 × 4600 archive scan through 180° using (4399 − x, 4599 − y). Keep the 2992 × 2992 journal copy as supplied. The latter is a second rendering of the same exposure. Treat both copies as correlated.

[landmarks.csv](landmarks.csv) supplies integer search seeds in these working orientations. Inspect [the lake detail](figures/04-Five-lakes.png). Geographic reference positions come from [Han et al., Table 1, printed page 107](https://www.sciengine.com/doi/pdf/4F81E0A0C2D443CABCF25713E24B58ED#page=3). Convert degrees, minutes and seconds to decimal degrees with negative southern latitudes. The alternate coordinates are [GeoNames](https://www.geonames.org/) place points, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), identified by geonames_id. These proxies can differ from the brightest part of a lake.

For the archive reference fit, take a 9 × 9 pixel square centered on each seed. Average the RGB channels at each pixel. Define the cutoff as the median plus one quarter of the difference between the maximum and median. Weight each pixel by the square of its positive excess over this cutoff. The weighted average of x and y is the measured point. The other window has radius six. The smaller image uses radii scaled by the apparent disk radius and rounded to whole pixels.

## Spacecraft geometry

Use NASA’s [Apollo 8 Mission Report](https://ntrs.nasa.gov/api/citations/19700033031/downloads/19700033031.pdf#page=106), Table 6.9-IV, printed page 6-52. Range zero was December 21 at 12:51:00 GMT. Adding 146:46:12.8 gives December 27 at 15:37:12.8, or 29,232.8 seconds after 07:30. Use the entry interface best-estimate trajectory (BET) column.

| Quantity | X | Y | Z |
| --- | ---: | ---: | ---: |
| Position, feet | −16,793,369 | 10,749,608 | 7,539,719 |
| Velocity, feet per second | −18,912.9 | −24,299.8 | −19,072.9 |

[trajectory.py](trajectory.py) multiplies by 0.0003048 to obtain kilometers and kilometers per second. It treats the vector as equatorial inertial, rotates about the pole using Greenwich sidereal angle, integrates backward with fourth-order Runge–Kutta at 60-second steps and rotates to Earth-fixed coordinates at each trial time. It includes central gravity, the J2 flattening term and approximate lunar and solar differential accelerations. A fifth-degree polynomial through nine samples spaced 120 seconds apart speeds repeated evaluations within eight minutes of 07:30. Outside that interval it integrates directly.

The default aligns the integration axes with Earth at 07:30, the reference for the approximate third-body directions. The article calculation aligned them at entry while retaining the same numerical directions. `--original-tides` preserves that approximation. The solver also tests omitting tides, omitting J2 and reducing the step to 15 seconds. The trajectory approximates UT1 by UTC, uses approximate celestial positions and ignores the separation impulse, detailed optical light-time corrections and atmospheric refraction. The last digits are useful for debugging.

**An unresolved NASA discrepancy.** Table 5-V prints 179.89° W at entry. Rotating the entry vector gives 176.891° E. The same rotation at the last BET column, 463.6 seconds later, gives 165.014° W close to the drogue location in Table 5-V. The code uses the vector consistently and applies no longitude adjustment. A separately reconstructed return trajectory would be a valuable check.

## Measuring the limb and fitting the camera

1. Start the archive disk at (2086, 2307) with radius 366 pixels and the journal disk at (1346, 1536) with radius 263. Refine each with 400 green-channel radial searches, using a rough oblate outline to center the search windows.
2. On 300 directions from −1.405 to +1.405 radians about the sunlit left limb, sample at quarter-pixel intervals by bilinear interpolation. Subtract the brightness two pixels outside each candidate radius from the brightness two pixels inside. Near the strongest drop, take a weighted radius using squared positive differences within twice the half-width. The day–night boundary is excluded. See [edge.csv](reference/edge.csv).
3. Model the ground as an ellipsoid of equatorial radius 6378.137 km and squared eccentricity 0.00669437999. Add an effective height of 30 km to each semiaxis for the apparent optical edge. This is a modeling choice. Use a perspective camera centered on Earth, orient the horizontal axis from the projected Sun and allow camera roll. The functions `basis`, `project` and `matrix` in [timing.py](timing.py) specify the signs and normalization.
4. At fixed time and roll, vary the center and radius to make the measured rays tangent to the enlarged ellipsoid. The flexible model also fits two terms in a symmetric matrix with rows (r + u, v) and (v, r − u). The equal-scale model sets u and v to zero. The reported axis difference is 200u divided by the initial fitted radius, in percent. This freedom can absorb several effects, including optical and atmospheric ones.
5. Transform the ellipsoid into a sphere by stretching its polar coordinate. Compute the closest distance of each transformed ray to the center and subtract the radius. Downweight large residuals with a 0.65-pixel scale. Use numerical derivatives and weighted least squares. Next update time and roll from the ten lake-coordinate residuals. Iterate at most ten times, stopping when both parameter updates fall below 0.000001 in native solver units.
6. Report the square root of the mean of five squared two-dimensional distances. Start the time at 07:30 and check starts 5 and 30 minutes on either side. The separate prior-day trial is a local stress test. It misses the lakes by about 16 pixels RMS. A forced 07:47 trial misses by over 10 pixels. Neither trial proves global uniqueness.

## Use your own landmarks

Make a CSV with header `lake,lat_deg,lon_deg,native_x,native_y`. Use the five names exactly as in [landmarks.csv](landmarks.csv), one row per lake. Enter the geographic coordinates of the features you identify and the corresponding **unrotated** archive scan pixels, including fractional pixels if available. Record them before looking at the resulting time. Then run

```sh
python timing.py --picks my-lakes.csv --original-tides --out trial
python context.py --picks my-lakes.csv --original-tides --out trial
python profile_check.py trial/profile.csv
```

The hand-picked mode replaces the first brightness window with the supplied picks. A zero window radius in its CSV denotes a direct pick. For the second image, `transfer` uses a similarity transformation measured from matching high-pass image texture inside the illuminated disk. Subtract the archive disk center, rotate by the angle and matrix convention in `transfer`, scale by the ratio of fitted radii times 0.99894368646, then add the journal center and an offset of (+0.03145, −0.07494) pixels. The second set of centers is remeasured locally with a six-pixel radius scaled to each copy. Omit `--original-tides` to use the revised trajectory convention. With new picks expect the result to change.

## Sensitivity and independent checks

The grid is 2 copies × 2 scale models × 2 center choices × 3 apparent heights (15, 30, 45 km) × 3 color channels × 4 edge half-widths (1 to 4 archive pixels). Scale the widths proportionally for the smaller disk. Every setting gets equal weight. For each fit subtract the chosen reference time, square, average over 288 and take the square root. The RMS includes systematic differences. It depends on the grid and is unsuitable as a formal confidence interval.

[holdout.csv](reference/holdout.csv) omits one lake at a time from fitting and scores its predicted position. In the independent run, flexible scale improves three of five distances and reduces their RMS from 0.588 to 0.526 pixel. [movement.csv](reference/movement.csv) shifts the reference time by one minute and refits the outline and roll. The RMS displacement of the predicted positions is 0.695 pixel. These checks measure internal consistency. There is no independently logged shutter time here.

## Following the spot

[compare_frames.py](compare_frames.py) works on the native 4400 × 4600 images. Mark (2468, 2599) in frame 2650 by inspection. Estimate translation from the limb and coarse roll by correlation. Match 41 × 41 texture patches on a 40-pixel grid, excluding centers within 60 pixels of the feature. Use normalized correlation over ±6 pixels and a parabolic peak refinement. Reserve centers 60 to 95 pixels away for validation. Fit rotation, uniform scale and translation on more distant patches, dropping residuals above 1.5 pixels.

Both fits retain 99 patches and reserve five nearby checks. Median check residuals are 0.25 and 0.36 pixel. Round the predicted positions to the nearest original pixel. Subtract the mean Pillow L brightness at radii 7–12 pixels from the mean inside radius 3. [The table](reference/frame_comparison.csv) also tests radii 2, 4 and 5 and a 3 × 3 neighborhood of center choices. The original frames differ in exposure. These are uncalibrated contrasts, with no estimate of the rate of similar features elsewhere. Film effects, reflections, cloud structure and other alternatives remain possible.

## Comparing the result with the historical event

Only [context.py](context.py) introduces the test area. Project 40.8° N, 89.8° E as a representative location. This rounds the **1964** Site D example in [Sokolova et al., slides 6–8](https://conferences.ctbto.org/event/7/contributions/1006/attachments/445/1126/O2.5-298_Sokolova.pdf#page=6). It does not establish 1968 ground zero. Try 0, 4 and 8 km above the ellipsoid. The 4 km illustration gives about 104,380 km to the camera, or 0.348 seconds at 299,792.458 km/s. [Six projections](reference/site_sensitivity.csv) show sensitivity to scale and limb height. The geographic check occurs after the exposure fit.

The [DIA historical table](https://irp.fas.org/dia/product/prc_72/app_d.htm) lists CHIC-8 on December 27 at 3,000 kt. [Radioactivity Survey Data in Japan, no. 22, Table 11 and Figure 10](https://www.envraddb.go.jp/wp-content/uploads/2020/12/1969_no_22.pdf#page=18) gives approximately 07:30 GMT. To test how much seven minute-resolution pressure arrivals constrain this, regress arrival minutes after midnight on great-circle distance in km, with a free intercept and a spherical radius of 6371 km. Use the table for Akita, 10:59. The two assumed origins give intercepts near 07:36 and 07:28 with formal standard errors about 15–16 minutes. Wind and ray paths add uncertainty. This is a coarse air-wave check. Sokolova et al. explain why seismic timing for atmospheric shots can refer to ground impact. Neither supplies a second-accurate optical start time here.

For physical context, [Glasstone and Dolan, §§7.85–7.86](https://atomicarchive.com/resources/documents/effects/glasstone-dolan/chapter7.html) give a low-altitude approximation. For 3,000 kt the second thermal peak occurs at about 1.41 seconds and roughly 80% of the thermal energy has been emitted by about 14 seconds. The latter is an energy benchmark. Film detectability depends on spectrum, atmosphere, cloud, shutter settings and contrast against daylight. The measurements do not recover a nuclear double pulse.

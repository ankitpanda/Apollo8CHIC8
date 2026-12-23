# Did Apollo 8 photograph CHIC-8?

On December 27, 1968, China conducted an atmospheric nuclear test at Lop Nur. That day, the Apollo 8 crew photographed Earth on the way home from the Moon. A small bright patch appears near the sunlit edge of Earth in frame **AS08-16-2650**. What can we learn about its time and location from the film itself?

![The same patch of Earth in Apollo 8 frames 2650 through 2652. The contrast drops between exposures.](figures/02-Three-exposures.png)

*NASA Johnson Space Center, via Project Apollo Archive. The circles follow a location selected in the first frame. The elapsed time between frames is unknown.*

## Check the article result first

**The article reports 07:30:17 UTC.** A second measurement of the same photograph gives **07:30:24 UTC**. Both results are sensitive to the choice of lake centers. To check the article figure with Python alone, download the [repository ZIP](https://github.com/ankitpanda/Apollo8CHIC8/archive/refs/heads/main.zip), extract it, open the folder and run

```sh
python profile_check.py
```

This finds the minimum of the [article’s aggregate error curve](article/profile.csv) and checks the spread of its [288 estimates](article/times.csv). The curve contains only evenly spaced trials. It omits the fitted answer. The five original hand-picked image and map coordinate pairs are absent, so this checks the final calculation only. To test the result from the scans, follow the instructions below. The solver also accepts [your own hand-picked coordinates](METHODS.md#use-your-own-landmarks).

| Run | Flexible scale | Equal scales | RMS offset across settings | Within 90 s |
| --- | --- | --- | ---: | ---: |
| Article, hand-picked centers | 07:30:17 | 07:31:34 | 90.59 s | 176/288 |
| Independent measurement, included scans | 07:30:24 | 07:31:41 | 89.48 s | 180/288 |

## What the independent measurement finds

**The photographs are compatible with the test. The identification remains open.** The independent reference fit puts the first exposure at **07:30:24 UTC**. Measuring Earth’s outline a different way can move that estimate by more than a minute. The fit uses five Australian lakes and Earth’s illuminated edge. It never uses the spot’s coordinates or a detonation time as a constraint.

| Question | Result of this reconstruction |
| --- | --- |
| How well do the predicted lakes line up? | 0.417 pixel root mean square error with a flexible image scale. An equal-scale fit gives 0.483 pixel at 07:31:41 UTC. |
| How stable is the time? | 288 settings span 07:29:29 to 07:33:36 UTC. The median is 07:31:35. The RMS difference from the reference fit is 89.48 seconds. Only 180 settings fall within 90 seconds. |
| Could 07:47 UTC fit this frame? | Forcing that time leaves more than 10 pixels RMS error under either scale model. Both fit much better near 07:30–07:32. |
| Does the spot line up with Lop Nur? | A representative point in the test area falls 1.16 pixels from the selected point in the reference fit. Six choices of scale and apparent edge height give 0.74–2.46 pixels. The exact burst location is unknown here. |
| Does the spot fade? | The local contrast in three registered scans falls from +57.88 to +14.16 to +5.07 on an 8-bit display scale. Different exposures, surroundings and scan processing affect this measure. |

The spread describes sensitivity to modeling choices. It has no calibrated confidence level. The photographs supply neither a measured flash duration nor a probability that the test caused the spot.

## Reproduce it

The repository includes four JPEGs, seven Python files, the landmark coordinates, all numerical reference outputs and nine figures. The calculations run offline once NumPy and Pillow are installed. Use Python 3.12 for the recorded environment.

```sh
git clone https://github.com/ankitpanda/Apollo8CHIC8.git
cd Apollo8CHIC8
python -m venv .venv
```

Activate the environment with `source .venv/bin/activate` on Linux or macOS, or `.\.venv\Scripts\Activate.ps1` in Windows PowerShell. Run the following from the repository root.

```sh
python -m pip install -r requirements.txt
python fetch_scans.py --check
python timing.py
python compare_frames.py
python context.py
python verify.py
python profile_check.py results/profile.csv
```

Read `results/summary.txt` first. The scripts write to `results/` and leave [reference/](reference/) untouched. The verifier compares all 12 generated CSVs with the recorded run and checks the geometry, grid, starting times and contrasts. If a JPEG is missing, `python fetch_scans.py` can recover it. See [the scan manifest](SOURCES.md) for independent archive links and file hashes.

## Inspect the evidence

| What to examine | Where to start |
| --- | --- |
| Assumptions, equations, data sources and limits | [Methods and replication notes](METHODS.md) |
| Original exposures and second copy of frame 2650 | [Images](images/) · [Provenance](SOURCES.md) |
| Spacecraft position and time fit | [Trajectory](trajectory.py) · [Image solver](timing.py) · [Landmarks](landmarks.csv) |
| Time estimates and tests | [Summary](reference/summary.txt) · [288 fits](reference/sensitivity.csv) · [Fixed times](reference/profile.csv) · [Holdouts](reference/holdout.csv) · [Other checks](reference/checks.csv) |
| Three-frame registration and brightness | [Code](compare_frames.py) · [Measurements](reference/frame_comparison.csv) |
| Site, light travel time and air waves | [Code](context.py) · [Location check](reference/site_sensitivity.csv) · [Air waves](reference/pressure.csv) |
| Visual explanation | [Figures](figures/) · [Captions, alt text and credits](CAPTIONS.md) |

![Changing the scale model moves the fitted exposure time by 77 seconds.](figures/06-Scale-and-time.png)

### Optional figure build

The PNGs in this repository show the independent measurement. To redraw them after the Python run, install Node.js with npm. The recorded build used Node 24, @napi-rs/canvas 0.1.100, Georgia, Arial and Consolas. Font substitutions can change text layout. Check labels visually on other systems.

```sh
npm install --no-save --no-package-lock @napi-rs/canvas@0.1.100
node figures.cjs results rebuilt-figures
```

The plotting script uses the photograph viewports and CSVs. Editorial labels include rounded reference results. Revise them if you change the experiment. For clean replication, leave the tracked figures and input files intact.

## Prior work and credit

The candidate feature was discussed publicly by [Nitarshan Rajkumar](https://x.com/nitarshan/status/2135440252584055211). [Rupert H. Deese’s public analysis](https://rh.deese.org/posts/apollo-8-flash/) describes fitting the Australian coast, five salt lakes and Earth’s edge. See also [Paul White’s satellite-weather comparisons](https://onebigmonkey.com/apollo/CATM2/A08/07/a08_day07.html). This repository tests the proposed identification and makes the measurements inspectable.

Image courtesy of the Earth Science and Remote Sensing Unit, NASA Johnson Space Center. The [Apollo Flight Journal](https://apollojournals.org/afj/ap08fj/photos/16-a.html) and [Project Apollo Archive](https://www.flickr.com/photos/projectapolloarchive/albums/72157659068651638/) provide the image context. When reporting a replication, cite the commit SHA, scan hashes, scale model and apparent edge height. State which results changed.

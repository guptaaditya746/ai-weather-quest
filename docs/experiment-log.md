# Experiment Log

## Central Park historical replay

At one NOAA station, blending the nearest 24 years with climatology failed to beat uniform quintile probabilities. At 22 days, raw, blended and climatology RPS were 0.80448, 0.79804 and 0.79765. The paired annual 95% interval for blended minus climatology was [-0.00120, 0.00179]. At 29 days, raw, blended and climatology RPS were 0.80434, 0.79800 and 0.79765. The paired annual 95% interval for blended minus climatology was [-0.00077, 0.00153].

Fetch [NOAA GHCN-D](https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/USW00094728.dly) outside the checkout. Run `python scripts/weekly.py /path/to/USW00094728.dly` with NumPy 1.26.4. Compare the file hash against the result as NOAA revises observations. Take 51 non-overlapping weeks per year, excluding incomplete windows. For each target, rank the same calendar offset from the prior 30 years by distance in the last available weekly mean high. Development spans 1991–2005 and evaluation spans 2006–2025. Select k and shrinkage separately per lead. Year-block intervals use 5,000 draws and seed 42. Daily maxima and a station-level ranked probability score are proxies for the [ECMWF gridded task](https://aiweatherquest.ecmwf.int/).

## Matching the gridded forecast windows

A preselected 25% analogue blend with 24 neighbors showed little skill in a six-station weekly-high replay. At 19 days the change in ranked probability score versus climatology was -0.00076 [-0.00150, -0.00006] across 5 improving sites out of six. At 26 days the change in ranked probability score versus climatology was -0.00039 [-0.00115, +0.00035] across 4 improving sites out of six.

The single-station study used days 22 and 29. [ECMWF specifies](https://aiweatherquest.ecmwf.int/submitting-forecasts/) those leads for the MJO. The gridded windows span days 19–25 and 26–32. Use the site IDs in results/panel.json and stage each ID.dly from [NOAA](https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/) in DIR. Run `python scripts/test_weekly.py` and `python scripts/panel.py DIR`. Average years within station and give each site equal weight. The 95% intervals resample all stations jointly in annual blocks. Three data tests check quality flags, incomplete weeks and feature availability. The first toy target was already in the highest quintile and the perturbation left its class unchanged. Reversing the perturbation made leakage detectable. This station proxy reuses the already inspected Central Park period.

## Allocation closeout

The research step closed when the five-hour Codex allowance reached the reserved 5%. Slurm still had time available. One existing allocation served all eight studies. The work stopped before additional training.

## The real task on the ERA5 grid (To-try idea 1, December 2026)

ERA5 reanalysis replay (hindcast), not a live forecast. CPU only, 1-2 threads.

**Data.** Public WeatherBench 2 store, anonymous HTTPS:
`https://storage.googleapis.com/weatherbench2/datasets/era5/1959-2023_01_10-6h-240x121_equiangular_with_poles_conservative.zarr`
Variables `2m_temperature`, `mean_sea_level_pressure` (daily mean of 00/06/12/18 UTC) and `total_precipitation_24hr` (the 24 h sum valid at 00 UTC next day = that day's total; checked equal to four 6 h sums within 1.5e-5 mm), plus `land_sea_mask`. Days 1986-11-01 to 2022-02-20. 12.8 GB downloaded in 994 s, stored as 4.2 GB of float32 arrays outside the repo. SHA-256 of every array is in `results/grid_task.json`.

**Rules used** (checked against the AI-WQ package 3.37 source and the ECMWF rules and evaluation pages): Thursday issue; windows = issue + 18 ... + 24 days and + 25 ... + 31 days (Monday to Sunday); thresholds from the 20 years before the target week, offsets -4, -2, 0, +2, +4 days (100 weekly samples, linear quantiles); observed bin as in `conditional_obs_probs`; land fraction >= 0.5 for temperature and rain; cos(latitude) weights; period RPSS = 1 - pooled weighted RPS of the forecast / pooled weighted RPS of uniform 20%.

**Split.** Issue years 2007-2011 for the one choice (trend weight 25%, 50% or 75%; 25% won with mean dev RPSS +0.0032). Issue years 2012-2021 (522 Thursdays) untouched until the final run. 95% intervals: 10,000 resamples of whole issue years, seed 42.

**Commands** (own venv with `AI-WQ-package==3.37`, `zarr<3`, numcodecs, xarray):
```bash
python scripts/grid_fetch.py --out DATA --start 1986-11-01 --end 2022-02-20 --workers 16   # 994 s
python scripts/grid_check.py DATA      # package cross-check -> results/grid_check.json
python scripts/grid_task.py DATA       # 2487 s, 1 thread -> results/grid_task.json, grid_task_maps.json
python scripts/grid_pairs.py           # analogue mix vs trend mix -> results/grid_pairs.json
python scripts/plot_grid_task.py       # docs/figures/grid_task*.png
python scripts/grid_submission.py DATA example.nc   # format check only, nothing is sent
```

**Results.** See [findings](findings.md). Temperature: trend mix +0.0178 [0.0140, 0.0218] in both windows, analogue mix +0.0063 / +0.0057; both beat climatology. Pressure and rain: no reference beat climatology.

**Failures and fixes on the way.** The first dev check (2007, temperature, days 19-25) showed the raw trend forecast at -0.037, i.e. overconfident. Before any eval year was scored, three fixed mixes with 20% (25/50/75% trend) were added, and the weight was picked on 2007-2011 only. The official `AI_WQ_create_empty_dataarray` contacts the ECMWF server for team IDs, so the submission writer rebuilds the same layout offline with placeholder IDs.

## Official data rescore (30 December 2026)

After registration. CPU only, no GPU, 3 processes with 1 thread each. Nothing was submitted.

**Data** (outside the repo; downloaded with the official `AI-WQ-package` 3.37 and `sites-toolkit` 20261210.1, the password read inside the process only):
- land-sea mask, competition dates file
- training files 1986-2026 for tas, mslp, pr: 123 files, 4.9 GB (seven-day rolling means / sums labelled by their first day; the 2026 files end on 31 August 2026)
- weekly observations for 68 Mondays, 2025-09-01 to 2026-12-14: 204 files
- official 20-year quintile files for the same Mondays: 207 files

**Commands**
```bash
python scripts/official_fetch.py OFFICIAL mask        # also: dates, training --years 1986-2026, obs, clim
python scripts/official_obs.py OFFICIAL WB2_DIR --workers 3   # 4308 s -> results/official_obs.json
python scripts/plot_official_obs.py                   # docs/figures/official_obs.png
```

**What ran.** (1) WeatherBench 2 vs official weekly fields on the 1044 eval target weeks. (2) The grid_task.py replay again, same code, years, references and year-block bootstrap, with official fields and mask; the trend mix stays at 25% (the dev years pick 25% again). 82 weeks per variable were also scored with the package's `work_out_RPSS` (largest difference 5.6e-16). (3) The real competition weeks, issues 2025-08-14 to 2026-11-26, scored with the official observations, quintile files and package scoring. Forecasts pass `check_cutoff` (13,500 input weeks checked per variable and window). Persistence and analogues need last week's field, which the training files hold only to 31 August 2026, so they cover 56 issues (to 2026-09-03). Intervals for this part resample blocks of 4 consecutive issue dates.

**Checks.** Our thresholds equal the official quintile files (relative difference 2.2e-16). Official observations equal the training files for the same week (largest difference 0.00055 K for temperature). A one-day shift between the two rain sources was tested and ruled out.

**Failures on the way.** The first full run was stopped (paused to save usage) and rerun unchanged. The official observation files name the fields t2m / msl / pr, not tas / mslp; fixed before scoring.

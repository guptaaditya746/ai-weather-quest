# Experiment Log

## Central Park historical replay

At one NOAA station, blending the nearest 24 years with climatology failed to beat uniform quintile probabilities. At 22 days, raw, blended and climatology RPS were 0.80448, 0.79804 and 0.79765. The paired annual 95% interval for blended minus climatology was [-0.00120, 0.00179]. At 29 days, raw, blended and climatology RPS were 0.80434, 0.79800 and 0.79765. The paired annual 95% interval for blended minus climatology was [-0.00077, 0.00153].

Fetch [NOAA GHCN-D](https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/USW00094728.dly) outside the checkout. Run `python scripts/weekly.py /path/to/USW00094728.dly` with NumPy 1.26.4. Compare the file hash against the result as NOAA revises observations. Take 51 non-overlapping weeks per year, excluding incomplete windows. For each target, rank the same calendar offset from the prior 30 years by distance in the last available weekly mean high. Development spans 1991–2005 and evaluation spans 2006–2025. Select k and shrinkage separately per lead. Year-block intervals use 5,000 draws and seed 42. Daily maxima and a station-level ranked probability score are proxies for the [ECMWF gridded task](https://aiweatherquest.ecmwf.int/).

## Matching the gridded forecast windows

A preselected 25% analogue blend with 24 neighbors showed little skill in a six-station weekly-high replay. At 19 days the change in ranked probability score versus climatology was -0.00076 [-0.00150, -0.00006] across 5 improving sites out of six. At 26 days the change in ranked probability score versus climatology was -0.00039 [-0.00115, +0.00035] across 4 improving sites out of six.

The single-station study used days 22 and 29. [ECMWF specifies](https://aiweatherquest.ecmwf.int/submitting-forecasts/) those leads for the MJO. The gridded windows span days 19–25 and 26–32. Use the site IDs in results/panel.json and stage each ID.dly from [NOAA](https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/) in DIR. Run `python scripts/test_weekly.py` and `python scripts/panel.py DIR`. Average years within station and give each site equal weight. The 95% intervals resample all stations jointly in annual blocks. Three data tests check quality flags, incomplete weeks and feature availability. The first toy target was already in the highest quintile and the perturbation left its class unchanged. Reversing the perturbation made leakage detectable. This station proxy reuses the already inspected Central Park period.

## Allocation closeout

The research step closed when the five-hour Codex allowance reached the reserved 5%. Slurm still had time available. One existing allocation served all eight studies. The work stopped before additional training.

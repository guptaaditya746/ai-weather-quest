# Experiment Log

## Central Park historical replay

At one NOAA station, blending the nearest 24 years with climatology failed to beat uniform quintile probabilities. At 22 days, raw, blended and climatology RPS were 0.80448, 0.79804 and 0.79765. The paired annual 95% interval for blended minus climatology was [-0.00120, 0.00179]. At 29 days, raw, blended and climatology RPS were 0.80434, 0.79800 and 0.79765. The paired annual 95% interval for blended minus climatology was [-0.00077, 0.00153].

Fetch [NOAA GHCN-D](https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/USW00094728.dly) outside the checkout. Run `python scripts/weekly.py /path/to/USW00094728.dly` with NumPy 1.26.4. Compare the file hash against the result as NOAA revises observations. Take 51 non-overlapping weeks per year, excluding incomplete windows. For each target, rank the same calendar offset from the prior 30 years by distance in the last available weekly mean high. Development spans 1991–2005 and evaluation spans 2006–2025. Select k and shrinkage separately per lead. Year-block intervals use 5,000 draws and seed 42. Daily maxima and a station-level ranked probability score are proxies for the [ECMWF gridded task](https://aiweatherquest.ecmwf.int/).

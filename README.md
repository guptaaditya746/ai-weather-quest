# AI Weather Quest

[Research guide](research/README.md) · [Paper draft](research/manuscript.md) · [Remote runs](research/REMOTE.md)

**Can a calibrated forecast beat seasonal frequencies several weeks ahead?**

ECMWF uses five ordered categories for temperature, precipitation and sea-level pressure, and three for basin storm activity. The demo sums squared cumulative probability errors across category boundaries for a single location. Lower is better.

**Status** · CPU demonstration with synthetic inputs. Official evaluation pending.

## Quick start

Use Python 3.11 or newer from the repository root. The demo and tests use the standard library.

```bash
python scripts/demo.py
python -m unittest discover -s tests -v
```

The demo prints JSON. The [saved example](results/demo.json) is reproducible without a GPU or a dataset download.

## First experiment

Archive weekly inputs with issue timestamps and verify units, missing cells and grid alignment. Rebuild historical thresholds using only the permitted reference period.

[Run plan](docs/PLAN.md) · [Ideas log](docs/ideas-log.md) · [Learning notes](NOTES.md) · [Results](results/README.md)

[Project page](https://aiweatherquest.ecmwf.int/) · [Technical reference](https://aiweatherquest.ecmwf.int/submitting-forecasts/)

## Central Park historical replay

At one NOAA station, blending the nearest 24 years with climatology failed to beat uniform quintile probabilities. At 22 days, raw, blended and climatology RPS were 0.80448, 0.79804 and 0.79765. The paired annual 95% interval for blended minus climatology was [-0.00120, 0.00179]. At 29 days, raw, blended and climatology RPS were 0.80434, 0.79800 and 0.79765. The paired annual 95% interval for blended minus climatology was [-0.00077, 0.00153]. [Measurements](results/weekly.json) · [Run instructions](docs/experiment-log.md) · [Cluster guide](docs/slurm-guide.md)

## Matching the gridded forecast windows

A preselected 25% analogue blend with 24 neighbors showed little skill in a six-station weekly-high replay. At 19 days the change in ranked probability score versus climatology was -0.00076 [-0.00150, -0.00006] across 5 improving sites out of six. At 26 days the change in ranked probability score versus climatology was -0.00039 [-0.00115, +0.00035] across 4 improving sites out of six. [Measurements](results/panel.json) · [Run instructions](docs/experiment-log.md) · [Cluster guide](docs/slurm-guide.md)

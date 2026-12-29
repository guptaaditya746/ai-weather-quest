# Findings

## Central Park historical replay

At one NOAA station, blending the nearest 24 years with climatology failed to beat uniform quintile probabilities. At 22 days, raw, blended and climatology RPS were 0.80448, 0.79804 and 0.79765. The paired annual 95% interval for blended minus climatology was [-0.00120, 0.00179]. At 29 days, raw, blended and climatology RPS were 0.80434, 0.79800 and 0.79765. The paired annual 95% interval for blended minus climatology was [-0.00077, 0.00153].

## Matching the gridded forecast windows

A preselected 25% analogue blend with 24 neighbors showed little skill in a six-station weekly-high replay. At 19 days the change in ranked probability score versus climatology was -0.00076 [-0.00150, -0.00006] across 5 improving sites out of six. At 26 days the change in ranked probability score versus climatology was -0.00039 [-0.00115, +0.00035] across 4 improving sites out of six.

## The real task on the ERA5 grid (hindcast replay, December 2026)

**What this is.** A replay of the AI Weather Quest task on past data: ERA5 reanalysis on the official 1.5° grid (121 x 240), from the public WeatherBench 2 store. It is **not a live forecast** and **not a leaderboard rank**. Every Thursday from 2007 to 2021, each reference gives quintile probabilities for weekly 2 m temperature, sea-level pressure and rainfall at days 19-25 and 26-32. Scores follow the official rules and the official AI-WQ package 3.37. Years 2007-2011 were used for one choice (the trend weight). Years **2012-2021 (522 Thursdays)** were not looked at before the final run.

```mermaid
flowchart LR
    A["ERA5 6-hourly, 1.5° grid<br/>(WeatherBench 2, 1986-2022)"] --> B["Daily mean / daily sum"]
    B --> C["Weekly fields<br/>days 19-25 and 26-32"]
    C --> D["Quintile thresholds<br/>20 past years x 5 days = 100"]
    D --> E["References:<br/>uniform, persistence,<br/>trend, analogue"]
    E --> F["RPS with official masks<br/>and cos(latitude) weights"]
    F --> G["Period RPSS 2012-2021<br/>95% interval over whole years"]
```

**Checks passed** ([grid_check.json](../results/grid_check.json)): thresholds, observed bins and weekly RPSS match the package's own functions on 4 real weeks (largest RPSS difference 8.9e-16). Uniform 20% gives RPSS exactly 0. Inside their own 20 reference years the thresholds put 20% in each bin. A unit test changes every day from the issue date on and checks that no forecast changes.

**Results on 2012-2021** (period RPSS, 0 = uniform 20%, higher is better; [grid_task.json](../results/grid_task.json)):

| Variable | Window | Trend mix (25%) | 25% analogue mix | Raw trend | Anomaly persistence |
|---|---|--:|--:|--:|--:|
| Temperature | days 19-25 | **+0.0178** [0.0140, 0.0218] | **+0.0063** [0.0041, 0.0087] | -0.0170 | -0.2307 |
| Temperature | days 26-32 | **+0.0178** [0.0140, 0.0218] | **+0.0057** [0.0037, 0.0078] | -0.0171 | -0.2471 |
| Pressure | days 19-25 | -0.0018 [-0.0056, 0.0019] | -0.0003 [-0.0019, 0.0014] | -0.0675 | -0.3176 |
| Pressure | days 26-32 | -0.0019 [-0.0056, 0.0018] | -0.0003 [-0.0018, 0.0016] | -0.0677 | -0.3123 |
| Rain | days 19-25 | -0.0092 [-0.0112, -0.0072] | -0.0024 [-0.0027, -0.0021] | -0.2151 | -0.4919 |
| Rain | days 26-32 | -0.0092 [-0.0111, -0.0072] | -0.0026 [-0.0028, -0.0024] | -0.2149 | -0.4953 |

Bold = beats climatology by the decision rule (RPSS above 0 and the 95% interval above 0). Hard persistence (100% on last week's bin) scored between -0.7875 and -0.9600 everywhere.

![Period RPSS per reference](figures/grid_task.png)

**What it means, in plain words**
- **Only temperature beats climatology, and only through the warming trend.** In 2012-2021 the real week landed in the top temperature quintile 27.7% of the time and in the bottom one 15.1%, not 20% each. Shifting the odds a little towards "warm" pays. Days 19-25 and 26-32 score the same, so last week's weather adds nothing.
- **Use a trend, but gently.** The full trend forecast (100%) is too sure of itself and loses everywhere. A 25% share of it (the weight picked on 2007-2011 from 25/50/75%) wins for temperature. On 2012-2021 a 50% share would have scored a bit higher for temperature (+0.0209), but worse for pressure and rain, so the honest pick stays 25%.
- **The station analogue recipe carries over only for temperature**, and the trend mix beats it there by 0.0115 [0.0091, 0.0143] at days 19-25 ([grid_pairs.json](../results/grid_pairs.json)). For rain the analogue mix is less bad than the trend mix (+0.0068 [0.0049, 0.0088]), but both are below 0.
- **Rain is hardest.** Over dry land the trend mix does clearly worse (Sahara, Arabia, Australia in the map below).

![Where the trend mix helps](figures/grid_task_map.png)

![Which quintile the real week fell in](figures/grid_task_bins.png)

**Honest limits**
- ERA5 here is WeatherBench 2's conservative regridding to 1.5°, and the land mask is ERA5's land fraction from the same store. The official observation and mask files need a registration password, so small differences from the official scores are possible.
- The official dry-desert rule (remove cells where all thresholds are equal) removed 0 cells here: weekly ERA5 sums are almost never exactly 0 at every threshold.
- Persistence uses the 7 days just before the issue date. In real time ERA5 arrives a few days late, so this is slightly kind to persistence (which lost anyway).
- 10 resampling blocks (years) is a small number; the intervals are rough.
- Submission: `scripts/grid_submission.py` writes the official array layout and passes the package's offline checks, but nothing was submitted (that needs the owner's registration and consent).

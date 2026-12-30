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

## The same task with the official data (30 December 2026)

**What this is.** After registration, the official package downloaded the competition's own data: ERA5 training files, the land-sea mask, weekly observations and the official quintile thresholds. Two tests: (1) the 2012-2021 replay again, same code and settings, only the data and mask swapped; (2) the real competition weeks, issues 14 August 2025 to 26 November 2026, scored with the official observations and the package's own scoring. Part 2 is still not a submission and not a leaderboard rank: the forecasts were made now, for past weeks, with only data up to each Day 1. Nothing was submitted.

```mermaid
flowchart LR
    A["Official package<br/>(registration password)"] --> B["Training files 1986-2026,<br/>mask, observations,<br/>quintile files"]
    B --> C["Day 1 cut-off check<br/>(inputs end by Thursday 00 UTC)"]
    C --> D["Same references<br/>(trend mix, analogue mix, ...)"]
    D --> E["Official scoring<br/>work_out_RPSS"]
    E --> F["2012-2021 replay<br/>vs WeatherBench 2"]
    E --> G["Competition weeks<br/>2025-2026"]
```

**Checks.** Our thresholds equal the official quintile files (relative difference 2.2e-16). Our scores equal `work_out_RPSS` on 82 weeks per variable (largest difference 5.6e-16). The two land masks differ in 269 of about 9,840 land cells. Temperature fields differ by 0.96 K RMS, pressure by 22 Pa, rain by 9.0 mm per week (anomaly correlation 0.945). A one-day shift between the sources was tested and ruled out, so the rain difference is most likely different processing (my guess: regridding), not a date error.

**Results** (period RPSS, above 0 beats climatology, [95% interval]; [official_obs.json](../results/official_obs.json)):

| Variable, window | Trend mix: WeatherBench 2, 2012-2021 | Trend mix: official, 2012-2021 | Trend mix: competition weeks | Analogue mix: official, 2012-2021 | Analogue mix: competition weeks |
|---|--:|--:|--:|--:|--:|
| Temperature, days 19-25 | +0.0178 | **+0.0170** [0.0134, 0.0209] | **+0.0236** [0.0134, 0.0337] | **+0.0060** [0.0039, 0.0082] | **+0.0074** [0.0038, 0.0122] |
| Temperature, days 26-32 | +0.0178 | **+0.0170** [0.0134, 0.0208] | **+0.0236** [0.0132, 0.0337] | **+0.0054** [0.0036, 0.0073] | **+0.0059** [0.0023, 0.0105] |
| Pressure, days 19-25 | -0.0018 | -0.0018 [-0.0056, 0.0019] | +0.0025 [-0.0082, 0.0124] | -0.0003 [-0.0019, 0.0014] | +0.0026 [-0.0026, 0.0080] |
| Pressure, days 26-32 | -0.0019 | -0.0019 [-0.0056, 0.0017] | +0.0023 [-0.0084, 0.0123] | -0.0003 [-0.0018, 0.0016] | +0.0038 [-0.0018, 0.0097] |
| Rain, days 19-25 | -0.0092 | -0.0112 [-0.0127, -0.0095] | -0.0105 [-0.0140, -0.0073] | +0.0140 [0.0138, 0.0143] * | +0.0147 [0.0126, 0.0167] * |
| Rain, days 26-32 | -0.0092 | -0.0112 [-0.0126, -0.0095] | -0.0106 [-0.0139, -0.0073] | +0.0139 [0.0137, 0.0141] * | +0.0149 [0.0131, 0.0167] * |

Bold = beats climatology by the decision rule. Competition weeks: 68 issues (67 for days 26-32) for the trend mix, 56 issues (to 3 September 2026) for the analogue mix, because the training files end on 31 August 2026. * = not weather skill, see below.

![Three data sources, same references](figures/official_obs.png)

**What it means, in plain words**
- **The temperature result survives the official data.** On 2012-2021 the trend mix drops by only 0.0008 [-0.0010, -0.0006], and it also beats climatology on the newer competition weeks (+0.0236), which no choice ever saw.
- **Pressure: still no skill.** The numbers barely move (difference under 0.0001), and on the competition weeks the intervals cross 0.
- **Rain: a scoring trap.** With the official data the analogue mix jumps from -0.0024 to +0.0140 and beats climatology in 56 of 56 competition weeks. That is too good to be skill. The official weekly rain has exact zeros. In dry cells several thresholds are then 0 (on one date: 1269 cells with the lowest threshold 0, 349 cells with all four equal, which the official rule removes). A zero week then always falls into the same bin, so the 100 reference weeks land 17.3% / 19.6% / 20.8% / 22.2% / 20.1% in the bins, not 20% each. Any forecast built from those weeks copies this and beats a flat 20% for free. The trend mix moves the weeks off zero, so it loses this gain (-0.0112).
- **Persistence still loses badly** on the competition weeks: -0.7720 to -0.9211 (hard) and -0.2235 to -0.5603 (anomaly).

**Honest limits**
- The competition weeks are 15 months only. Weeks are related, so the intervals resample blocks of 4 weeks; they are still rough.
- The training files end on 31 August 2026, so analogues and persistence miss the last 12 issues.
- The tie explanation for rain is supported by the bin shares, but a "tie-aware climatology" was not scored on its own yet.

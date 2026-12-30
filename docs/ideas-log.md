# Ideas log (AI Weather Quest)

## To try

So far the repo only scores weekly station temperatures. The real task is different: every Thursday, give quintile probabilities for weekly temperature, pressure and rainfall on a global 1.5° grid, for days 19–25 and 26–32 ([submission rules](https://aiweatherquest.ecmwf.int/submitting-forecasts/)). The score is RPSS against climatology, area weighted; 0 means "no better than 20% everywhere" ([evaluation system](https://aiweatherquest.ecmwf.int/evaluation-system/)). Ideas 1 and 2 build that task first. A rule for all ideas: split by time, never by grid cell, and resample whole initialisation dates (in blocks) for intervals. A score on past dates is a hindcast, not a leaderboard rank. **Competition rule (terms):** a live forecast may use only data available up to Day 1, its official initialisation date. Enforce this in code with a cut-off date check, not by convention. **Owner step:** the package's training data and observations need a password that comes with registration ([training data docs](https://ecmwf-ai-weather-quest.readthedocs.io/en/latest/training_data.html), [evaluation docs](https://ecmwf-ai-weather-quest.readthedocs.io/en/latest/forecast_evaluation.html), [terms](https://aiweatherquest.ecmwf.int/terms-of-ai-weather-quest/)). The agent can start without it.

### 1. Build the official task end to end (size: large, CPU, 8–10 hours)
**Why:** The repo's numbers are station proxies with 30-year thresholds. The competition uses gridded weekly fields, 20-year thresholds with ±4 days (100 samples), and masks. Without this, no other result can be compared with anyone.
**Plan:**
1. Get ERA5 weekly fields on 1.5°. Without a password, use the WeatherBench 2 store (240×121, ends January 2023). Read only the three surface variables. Note that rainfall needs weekly sums.
2. Build the quintile thresholds as the rules say. Test them for future leakage.
3. Score with the official package functions (`work_out_RPSS`). Check that 20% everywhere gives exactly 0.
   1. Apply the land mask for temperature and rainfall, and remove very dry points for rainfall.
4. Run three references for both windows: uniform, persistence of the last week, and trend-aware climatology.
   1. Trend-aware climatology also tests the repo's station result. A warming trend makes the top quintile more likely than 20%, so it may explain part of the −0.0008 gain (this is my guess, not tested).
   2. Port the 25% analogue mix to the grid as one more reference.
5. Write a script that turns probabilities into the official submission array. Submit only after the owner registers and agrees.
**Decision:** The pipeline passes if uniform scores 0.000 and thresholds give about 20% per bin inside their own reference years. A reference "beats climatology" if period RPSS is above 0 with a 95% block-bootstrap interval above 0, for each variable and window, on years not used for tuning. No seeds needed (no random training).
**Chart:** World map of RPSS for trend-aware climatology, week 3 and week 4 side by side.
**Interview angle:** Proper scoring rules, skill scores and leakage in time series.
**Sources:** [rules](https://aiweatherquest.ecmwf.int/submitting-forecasts/), [evaluation](https://aiweatherquest.ecmwf.int/evaluation-system/), [package](https://pypi.org/project/AI-WQ-package/), [evaluation functions](https://ecmwf-ai-weather-quest.readthedocs.io/en/latest/forecast_evaluation.html), [WeatherBench 2 data](https://weatherbench2.readthedocs.io/en/latest/data-guide.html)

### 2. Correct the bias of a real dynamical forecast (size: large, CPU, 10 hours plus download)
**Why:** Looking only at the past gave almost no skill. The strongest published results correct a physics ensemble instead. The MicroDuet entry (post-processing of ECMWF forecasts) ranked first in the first two periods.
**Plan:**
1. Pick an open forecast. First choice to check: Planette's IFS reforecasts (1.5°, 2006–2025, 10 members, 46 days). Second: NOAA GEFSv12 reforecasts (2000–2019, weekly 11-member runs to 35 days). Confirm the variables and start dates first. They may not be Thursdays.
2. Measure the size of one start date before downloading more. Set a cap (for example 50 GB).
3. Turn members into quintile probabilities. Use model thresholds from the model's own past years.
4. Add two corrections from the PBC paper, then average them:
   1. Mean probability bias by season window.
   2. Regression on the forecast, recent observations and climatology.
   3. Make the cumulative probabilities valid (isotonic projection).
   4. This includes the old "calibrate ensemble probabilities" idea (reliability curves in both tails).
5. For live use, check the dynamical.org GEFS 35-day archive (from October 2020, 31 members). Its model data differ in resolution from the reforecasts, so test that mismatch.
**Decision:** Corrected minus raw RPSS, and corrected minus climatology, on held-out later years, paired by start date, 95% block bootstrap. Success needs both above 0 for at least temperature at days 19–25. Report every variable and window, also the failures.
**Chart:** Bars of RPSS per variable and window: raw, correction 1, correction 2, average.
**Interview angle:** Bias correction and probability calibration (stacking a simple model on a strong one).
**Sources:** [PBC paper](https://arxiv.org/html/2604.16238), [ECMWF blog on winners](https://www.ecmwf.int/en/about/media-centre/science-blog/2026/ai-weather-quest-2026), [Planette reforecasts](https://registry.opendata.aws/ifs-s2s-forecast-data/), [GEFS reforecasts](https://registry.opendata.aws/noaa-gefs-reforecast/), [GEFS description](https://noaa-gefs-retrospective.s3.amazonaws.com/Description_of_reforecast_data.pdf), [dynamical GEFS](https://dynamical-org.pages.dev/catalog/noaa-gefs-forecast-35-day)

### 3. Neural post-processing on the A100 (size: large, GPU, 10 hours)
**Why:** Idea 2 corrects each grid point almost alone. A U-Net can also use spatial patterns. In the 2020 S2S challenge data, U-Nets beat calibrated ECMWF at weeks 3–4 (global temperature RPSS 0.069 against 0.045; this is a different, tercile task).
**Plan:**
1. Inputs: ensemble mean and spread, threshold distances, month, latitude, land mask. Outputs: five probabilities per cell.
2. Train with the RPS loss, weighted by latitude and mask. Split by year: train, validation, test.
3. Start from the idea 2 output and learn only the residual.
   1. Ablations: no spread; no spatial context (1×1 convolutions); separate or shared model for the two windows.
   2. Stop early on validation years. Few samples mean overfitting is the main danger.
**Decision:** U-Net minus idea 2 RPSS on test years, paired by start date, 3 seeds. The mean gain must be above 0, the block-bootstrap interval above 0, and larger than the seed spread.
**Chart:** Reliability diagram for the top and bottom quintile: idea 2 against U-Net.
**Interview angle:** Custom losses, small-data overfitting, why a residual design helps.
**Sources:** [post-processing CNN study](https://arxiv.org/html/2306.15956), [PBC paper](https://arxiv.org/html/2604.16238)

### 4. Weekly live forecast and comparison with real entries (size: medium, CPU, 6 hours)
**Why:** A hindcast is easy to over-tune. A forecast made before the answer exists is the honest test. Submitted forecasts become public after the window closes, so the repo can score itself next to real teams on the same dates.
**Plan:**
1. Make one command per Thursday: fetch inputs, forecast, check, save with a timestamp and hash. Submissions close on day 4.
2. Fetch public entries from the ECMWF data portal (it lists a shared public account; read its README and licence first).
3. Score own and public forecasts with the same code on the same dates.
   1. Recent observations need the password. Without it, choose another ERA5 source and check how late it arrives (unsure).
4. With registration, submit for real. Freeze the model during a 13-week period. Ranking over a period needs every week.
**Decision:** At least 4 live weeks with all files saved before the valid week. Report RPSS against climatology and rank among public entries. Four weeks is too few for a claim, so say that.
**Chart:** Weekly RPSS over time: own model, climatology (0), and the spread of public teams.
**Interview angle:** Offline against online evaluation, and model monitoring.
**Sources:** [data portal](https://data.ecmwf.int/ai-weatherquest/), [leaderboards](https://aiweatherquest.ecmwf.int/leaderboards/), [terms](https://aiweatherquest.ecmwf.int/terms-of-ai-weather-quest/)

### 5. Where and when is week 3–4 skill possible? (size: medium, CPU, 6 hours)
**Why:** A global average hides places with real signal. The repo saw different station results. This also reuses the old weather-regime analogue idea on gridded data.
**Plan:**
1. Split RPSS by region, season, and start state (ENSO and MJO phase).
2. Retrieve analogues from large pressure patterns (principal components first, a small encoder only if that works).
3. Test "forecast only when confident": mix towards 20% where past skill was low. Learn the mix weights on training years only.
**Decision:** The confidence mix must beat the unmixed forecast from idea 2 on test years (paired by date, block bootstrap). Correct for the many regions: only trust patterns that appear in two separate test periods.
**Chart:** Heatmap of skill by region and MJO phase.
**Interview angle:** Slicing metrics, multiple comparisons, knowing when a model should abstain.
**Sources:** [evaluation](https://aiweatherquest.ecmwf.int/evaluation-system/), [MJO data docs](https://ecmwf-ai-weather-quest.readthedocs.io/en/latest/training_data.html)

### 6. Small data-driven model from ERA5 only (size: large, GPU, 10 hours)
**Why:** It tests how far pure learning from the past can go, after the analogue failure. Big models need much more compute: AIFS-SUBS pre-training used 16 A100s for about 4 days.
**Plan:**
1. Inputs: recent weekly anomaly fields. Output: quintile probabilities for days 19–25 and 26–32 directly, no step-by-step rollout.
2. Train on early years with the RPS loss, with a compact U-Net or vision transformer.
   1. Compare with linear regression on principal components.
   2. Blend with idea 2 and check if the blend adds anything.
**Decision:** RPSS against trend-aware climatology on test years, 3 seeds, block bootstrap. "Worked" only if the interval is above 0. A clear negative result is also a result.
**Chart:** RPSS against number of training years.
**Interview angle:** Data limits, baselines, direct against autoregressive forecasting.
**Sources:** [AIFS-SUBS](https://arxiv.org/html/2607.05100v1), [S2S-JEPA](https://arxiv.org/abs/2610.03106), [WeatherBench 2 data](https://weatherbench2.readthedocs.io/en/latest/data-guide.html)

### 7. Tropical storm days with pooled basins (size: medium, CPU, 5 hours)
**Why:** This is the old idea 3 and it is not tried yet. It is a separate target with few samples. In December–February the scored basins are the South-West and South-East Indian Ocean.
**Plan:**
1. Get weekly storm days per basin (package data from 1979, needs the password; IBTrACS is the source).
2. Fit a count model with shared season effects and basin effects, then make tercile probabilities.
   1. Add MJO phase as a predictor, and remove it in an ablation.
**Decision:** Pooled minus basin-only skill on complete unseen seasons, resampling seasons. Keep pooling only if skill and high-activity reliability both improve.
**Chart:** Predicted against observed frequency of the "upper tercile" per basin.
**Interview angle:** Partial pooling and count models.
**Sources:** [rules](https://aiweatherquest.ecmwf.int/submitting-forecasts/), [training data docs](https://ecmwf-ai-weather-quest.readthedocs.io/en/latest/training_data.html)

## Tried: worked

### To-try idea 1 "Build the official task end to end": the pipeline works (December 2026)
- ERA5 hindcast replay on the official 1.5° grid (121 x 240), WeatherBench 2 store, Thursday issues, both windows, all three variables. Not a live forecast, not a leaderboard rank.
- Pipeline checks passed ([grid_check.json](../results/grid_check.json)): our thresholds, observed bins and weekly RPSS match the official AI-WQ package 3.37 (largest RPSS difference 8.9e-16); uniform 20% scores RPSS exactly 0; reference samples fall 20% per bin; a test shows that changing data after the issue date changes no forecast.
- **Temperature beats climatology** on untouched years 2012-2021 ([grid_task.json](../results/grid_task.json)): the trend mix (25% trend-aware climatology + 75% uniform, weight picked on 2007-2011) scores RPSS +0.0178 [0.0140, 0.0218] at days 19-25 and +0.0178 [0.0140, 0.0218] at days 26-32. The 25% analogue mix also beats it: +0.0063 [0.0041, 0.0087] and +0.0057 [0.0037, 0.0078], but it is worse than the trend mix by -0.0115 [-0.0143, -0.0091] and -0.0121 [-0.0152, -0.0094] ([grid_pairs.json](../results/grid_pairs.json)).
- Why: in 2012-2021 the real week fell in the top temperature quintile 27.7% of the time, not 20%. Both windows score the same, so the skill is the slow warming trend, not last week's weather. Next: idea 2 (correct a real dynamical forecast) must beat +0.0178 for temperature, not 0.

### To-try idea 1 owner step (official data) and the Day 1 rule: done (30 December 2026)
- Official training data, mask, weekly observations and quintile files downloaded with the package ([official_obs.json](../results/official_obs.json)). Our thresholds equal the official ones (2.2e-16); our scores equal `work_out_RPSS` (5.6e-16).
- **Temperature result holds** on official data, 2012-2021: trend mix +0.0170 [0.0134, 0.0209] (days 19-25) and +0.0170 [0.0134, 0.0208] (days 26-32), 0.0008 below the WeatherBench 2 numbers. On the real competition weeks (issues 2025-08-14 to 2026-11-26, official observations): +0.0236 [0.0134, 0.0337] and +0.0236 [0.0132, 0.0337].
- The Day 1 cut-off rule is now code: `scripts/cutoff.py` `check_cutoff`, called in `grid_task.forecast_one`, with tests.

## Tried: did not work (and why)

### To-try idea 1: references that did not beat climatology (eval years 2012-2021, period RPSS [95% year-block interval])
- **Persistence, 100% on last week's quintile:** -0.7875 to -0.9600 in every variable and window. A one-hot forecast is punished hard when it is wrong.
- **Persistence of last week's anomaly** (shift the 100 reference samples): -0.2307 to -0.4953. Week-old weather says almost nothing about weeks 3-4, and 100 shifted samples are far too sharp.
- **Raw trend-aware climatology** (100% weight): tas -0.0170 [-0.0319, -0.0013], mslp -0.0675 [-0.0829, -0.0526], pr -0.2151 [-0.2228, -0.2074] at days 19-25 (days 26-32 almost the same). A per-cell trend from 20 years is noisy and overconfident. Mixing 25% of it with 20% fixed this for temperature only.
- **Sea-level pressure:** nothing beat climatology. Trend mix -0.0018 [-0.0056, 0.0019] (days 19-25), -0.0019 [-0.0056, 0.0018] (days 26-32); analogue mix -0.0003 [-0.0019, 0.0014] and -0.0003 [-0.0018, 0.0016].
- **Precipitation:** every reference was worse than climatology with the interval below 0. Trend mix -0.0092 [-0.0112, -0.0072] in both windows; analogue mix -0.0024 [-0.0027, -0.0021] and -0.0026 [-0.0028, -0.0024]. The trend mix is worst over dry land (Sahara, Arabia, Australia), see `docs/figures/grid_task_map.png`.
- Caveat for the station study: on the grid, the 25% analogue mix only helps temperature, and the simpler trend mix beats it there. This supports (does not prove) the guess that a warming trend explains part of the old station gain.
- Next decision: no more tuning of climatology variants on these years. Move to idea 2 with the trend mix as the bar to beat.

### To-try idea 1 with official data: what still fails, and a scoring trap in rain (30 December 2026)
- **Pressure:** still nothing beats climatology. 2012-2021 trend mix -0.0018 [-0.0056, 0.0019]; competition weeks +0.0025 [-0.0082, 0.0124] (interval crosses 0).
- **Rain, trend mix:** worse than climatology, -0.0112 [-0.0127, -0.0095] (2012-2021) and -0.0105 [-0.0140, -0.0073] (competition weeks).
- **Rain, analogue mix "wins" for the wrong reason:** +0.0140 [0.0138, 0.0143] on official data versus -0.0024 on WeatherBench 2, and better than climatology in 56 of 56 competition weeks. The official weekly rain has exact zeros, so in dry cells several thresholds are 0, and ties fall into one bin (the 100 reference samples land 17.3% / 19.6% / 20.8% / 22.2% / 20.1% in the five bins, not 20% each). Any forecast built from those samples learns this and beats a flat 20%. That is a property of the scoring, not weather skill. Next: score a "tie-aware climatology" (bin shares of the 100 reference samples) on its own; it is probably the true bar for rain.

## Central Park historical replay

At one NOAA station, blending the nearest 24 years with climatology failed to beat uniform quintile probabilities. At 22 days, raw, blended and climatology RPS were 0.80448, 0.79804 and 0.79765. The paired annual 95% interval for blended minus climatology was [-0.00120, 0.00179]. At 29 days, raw, blended and climatology RPS were 0.80434, 0.79800 and 0.79765. The paired annual 95% interval for blended minus climatology was [-0.00077, 0.00153].

Reject this analogue feature for now. Check both tails on other stations with a newly reserved evaluation period before using it again.

## Matching the gridded forecast windows

A preselected 25% analogue blend with 24 neighbors showed little skill in a six-station weekly-high replay. At 19 days the change in ranked probability score versus climatology was -0.00076 [-0.00150, -0.00006] across 5 improving sites out of six. At 26 days the change in ranked probability score versus climatology was -0.00039 [-0.00115, +0.00035] across 4 improving sites out of six.

Evaluate grid-cell means against a frozen initialization-time archive. Check whether the shorter-lead signal persists outside this station panel.

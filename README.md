# AI Weather Quest

**Interview prep:** [60-second pitch, questions, bugs to find and CV bullets](docs/interview.md)

[Research guide](research/README.md) · [Paper draft](research/manuscript.md) · [Remote runs](research/REMOTE.md)

**Question.** Three to four weeks ahead, can a forecast beat plain climatology (the long-run odds for that time of year)?

**Answer so far.** Not by much. I tested an **analogue** forecast: from the previous 30 years, take the 24 whose recent weather looked most like now, see what happened next, and mix that with climatology. Alone it was worse than climatology. A 25% mix was **a hair better at days 19-25** on six US stations (-0.0008 in RPS, 5 of 6 stations better), with an interval just below zero. At days 26-32 the gain was not clear.

![Change in score versus climatology per station](docs/figures/panel.png)

> **Read this first.** These are station proxies, not the ECMWF task. I used NOAA daily highs at single weather stations, not the gridded fields the competition scores. The New York years had already been studied before the six-station check, so that check is not fully fresh. The score is the ranked probability score (RPS) summed over the four category boundaries, so an even 20% guess scores about 0.8, and changes of 0.001 are small.

## How it works

```mermaid
flowchart LR
    A["NOAA daily highs"] --> B["Weekly mean high"]
    B --> C["Five categories<br/>from the prior 30 years"]
    C --> D["24 most similar<br/>past years (analogues)"]
    D --> E["Mix: 25% analogues<br/>+ 75% climatology"]
    E --> F["RPS vs climatology"]
    F --> G["95% interval from<br/>resampling whole years"]
```

Settings (24 analogues, 25% mix) were chosen on 1991-2005 and tested on 2006-2025.

## Results

Lower RPS is better. The last column is mix minus climatology, so negative means the mix is better. Bold: the only interval that stays below zero.

| Data | Lead | Climatology | Analogues alone | 25% mix | Mix minus climatology [95%] |
|---|---|--:|--:|--:|--:|
| New York (Central Park) | day 22 | 0.7976 | 0.8045 | 0.7980 | +0.0004 [-0.0012, +0.0018] |
| New York (Central Park) | day 29 | 0.7976 | 0.8043 | 0.7980 | +0.0004 [-0.0008, +0.0015] |
| Six US stations | days 19-25 | 0.8271 | 0.8298 | 0.8263 | **-0.0008** [-0.0015, -0.0001] |
| Six US stations | days 26-32 | 0.8270 | 0.8309 | 0.8266 | -0.0004 [-0.0012, +0.0004] |

The New York check used days 22 and 29. The six-station check used the start of the two ECMWF windows (days 19 and 26). Stations: New York Central Park, Los Angeles, Seattle-Tacoma, Chicago O'Hare, Houston and Miami airports.

![New York result](docs/figures/weekly.png)

[New York numbers](results/weekly.json) · [Six-station numbers](results/panel.json) · [Scripts](scripts/) · [How to rerun](docs/experiment-log.md)

## The real task: global 1.5° grid (new)

The competition scores weekly-mean quintile probabilities on a global 1.5° grid (121 x 240 cells) for 2 m temperature, sea-level pressure and precipitation, with the official RPSS rules. This replay uses ERA5 from the public WeatherBench 2 store, every Thursday 2007-2021, both windows (days 19-25 and 26-32). Our thresholds and scores match the official AI-WQ package functions on 4 real weeks (largest RPSS difference 8.9e-16).

One choice (the trend weight: 25%, 50% or 75%) was made on 2007-2011. 2012-2021 (522 Thursdays) was scored once. Period RPSS on 2012-2021, above 0 beats climatology, [95% interval over whole years]:

| Variable | Trend mix (25% trend) | 25% analogue mix |
|---|--:|--:|
| 2 m temperature, days 19-25 | **+0.0178** [+0.0140, +0.0218] | +0.0063 [+0.0041, +0.0087] |
| 2 m temperature, days 26-32 | **+0.0178** | +0.0057 [+0.0037, +0.0078] |
| Sea-level pressure, days 19-25 | -0.0018 [-0.0056, +0.0019] | -0.0003 |
| Precipitation, days 19-25 | -0.0092 | -0.0024 |

- **Temperature skill comes from warming.** Both windows score the same, and the warmest fifth happened 27.7% of the time instead of 20%.
- **Pressure and rain: nothing beats climatology.** Persistence forecasts lose badly everywhere (-0.23 to -0.96).
- **Limits:** a hindcast, not a live forecast. ERA5 regridded by WeatherBench 2, not the official observation files and land mask. Only 10 year-blocks, so intervals are rough. A 50% trend would have scored higher for temperature on 2012-2021 (+0.0209), but it was not the pre-chosen weight and it was worse for pressure and rain.

![Grid task result](docs/figures/grid_task.png)

[Numbers](results/grid_task.json) · [Paired differences](results/grid_pairs.json) · [Check against the official package](results/grid_check.json) · [Details](docs/findings.md)

## Rescored with the official data (new)

After registration, the official package gave the competition's own data: training files, land mask, weekly observations and quintile thresholds. Our thresholds and scores match the official ones (differences below 1e-15). Every forecast input is checked against the **Day 1 rule** (data up to Thursday 00 UTC only) in code: `scripts/cutoff.py`.

| Trend mix (25% trend) | WeatherBench 2, 2012-2021 | Official, 2012-2021 | Competition weeks, Aug 2025 - Nov 2026 |
|---|--:|--:|--:|
| Temperature, days 19-25 | +0.0178 | **+0.0170** [+0.0134, +0.0209] | **+0.0236** [+0.0134, +0.0337] |
| Pressure, days 19-25 | -0.0018 | -0.0018 | +0.0025 [-0.0082, +0.0124] |
| Rain, days 19-25 | -0.0092 | -0.0112 | -0.0105 |

- **Temperature still beats climatology**, also on 68 newer competition weeks that no choice ever saw. Pressure and rain still do not.
- **Rain trap:** official weekly rain has exact zeros, so dry cells get tied thresholds and the bins are not 20% each. The analogue mix then "wins" (+0.0140) only because it copies those bin shares, not because it knows the weather.
- **Limits:** the competition weeks were scored now, after the fact, not submitted. 15 months is short. Training files end 31 August 2026.

![Official data rescore](docs/figures/official_obs.png)

[Numbers](results/official_obs.json) · [Details](docs/findings.md#the-same-task-with-the-official-data-30-december-2026)

## What this teaches

- **Climatology is a strong baseline** this far ahead, and skill there is tiny.
- **Mixing down helps, but only a little.** The analogue forecast alone was worse than climatology. A 25% mix was less bad, with a small gain only at days 19-25 on six stations. In New York the mix was still slightly worse.
- **Resample whole years.** Weeks within a year are related, so block resampling gives honest intervals.

## Open work

- Registration is done and the official data are used (see above).
- **Question for the owner:** submit forecasts? `scripts/grid_submission.py` writes the official file layout (placeholder team IDs) and passes the package's offline checks. Nothing has been submitted; submission is the owner's decision.
- Score a "tie-aware climatology" for rain (bin shares of the 100 reference weeks); it is probably the real bar for rain.
- Check whether the days 19-25 gain holds outside these six stations, on a newly reserved period.

## Try it

```bash
python -m unittest discover -s tests -v   # standard library only
python scripts/demo.py                    # tiny made-up example, prints JSON
```

Redraw the new chart from the saved results (needs matplotlib): `python scripts/plot_panel.py`

[Run plan](docs/PLAN.md) · [Ideas log](docs/ideas-log.md) · [Experiment log](docs/experiment-log.md) · [Findings](docs/findings.md) · [Next steps](docs/next-steps.md) · [Learning notes](NOTES.md) · [Cluster guide](docs/slurm-guide.md)

[Project page](https://aiweatherquest.ecmwf.int/) · [Submission rules](https://aiweatherquest.ecmwf.int/submitting-forecasts/) · [Sources](NOTICE.md)

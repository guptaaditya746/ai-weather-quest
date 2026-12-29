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

## What this teaches

- **Climatology is a strong baseline** this far ahead, and skill there is tiny.
- **Mixing down helps, but only a little.** The analogue forecast alone was worse than climatology. A 25% mix was less bad, with a small gain only at days 19-25 on six stations. In New York the mix was still slightly worse.
- **Resample whole years.** Weeks within a year are related, so block resampling gives honest intervals.

## Open work

- Score gridded cell means against a frozen archive with the ECMWF evaluator.
- Check whether the days 19-25 gain holds outside these six stations, on a newly reserved period.

## Try it

```bash
python -m unittest discover -s tests -v   # standard library only
python scripts/demo.py                    # tiny made-up example, prints JSON
```

Redraw the new chart from the saved results (needs matplotlib): `python scripts/plot_panel.py`

[Run plan](docs/PLAN.md) · [Ideas log](docs/ideas-log.md) · [Experiment log](docs/experiment-log.md) · [Findings](docs/findings.md) · [Next steps](docs/next-steps.md) · [Learning notes](NOTES.md) · [Cluster guide](docs/slurm-guide.md)

[Project page](https://aiweatherquest.ecmwf.int/) · [Submission rules](https://aiweatherquest.ecmwf.int/submitting-forecasts/) · [Sources](NOTICE.md)

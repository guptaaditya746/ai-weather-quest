# Results

| File | What it holds |
|---|---|
| [weekly.json](weekly.json) | New York Central Park replay: climatology, analogues and the 25% mix at days 22 and 29, with year-block intervals. |
| [panel.json](panel.json) | Six-station check at days 19 and 26: per-station change and the joint interval. |
| [grid_task.json](grid_task.json) | ERA5 grid hindcast of the real task: period RPSS of every reference, both windows, three variables, dev 2007-2011 and eval 2012-2021, with year-block intervals and per-week sums. |
| [grid_task_maps.json](grid_task_maps.json) | Eval-year RPSS per 3° box for the trend mix and the analogue mix (for the world map). |
| [grid_pairs.json](grid_pairs.json) | Analogue mix minus trend mix, paired by week, and trend-mix RPSS per eval year. |
| [grid_check.json](grid_check.json) | Our scoring against the official AI-WQ package 3.37 on 4 real weeks; uniform = exactly 0. |
| [official_obs.json](official_obs.json) | The same references with the official AI Weather Quest data (after registration): data comparison with WeatherBench 2, the 2012-2021 replay on official data with paired differences, and the competition weeks 2025-2026 scored with the official observations and package. |
| [demo.json](demo.json) | Output of the tiny made-up CPU demo. CI checks it still matches. |

None of these is an official competition score or a submission. The grid files are an ERA5 hindcast replay, not live forecasts. The main [README](../README.md) explains each result and its limits.

## Run record

Save one Markdown report per run with its date, commit, configuration, seed, data revision, split, evaluator, hardware, elapsed time, reference score, candidate score, uncertainty and conclusion. Keep raw outputs in `runs/`.

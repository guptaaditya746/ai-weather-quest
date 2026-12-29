# AI Weather Quest · learning notes

## Research question

Can a calibrated forecast beat seasonal frequencies several weeks ahead?

ECMWF uses five ordered categories for temperature, precipitation and sea-level pressure, and three for basin storm activity. The demo sums squared cumulative probability errors across category boundaries for a single location. Lower is better.

## Follow one example

Read [the implementation](src/ai_weather_quest/baseline.py) alongside the [demo output](results/demo.json). The [tests](tests/test_baseline.py) exercise a known result and an invalid input.

```mermaid
flowchart LR
    A["Category probabilities"] --> B["Cumulative errors"] --> C["Ranked score"]
```

## What could make the result misleading?

Thresholds computed with future years can leak the outcome. Recompute them for each issue date.

## Reproduction

Replay the same dates with climatology and persistence. Use the ECMWF package for the official aggregation. Compare lead times separately and resample complete start dates.

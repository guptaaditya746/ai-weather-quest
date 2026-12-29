# First reproducible run

[Project page](https://aiweatherquest.ecmwf.int/) · [Technical reference](https://aiweatherquest.ecmwf.int/submitting-forecasts/)

## 1. Prepare inputs

Archive weekly inputs with issue timestamps and verify units, missing cells and grid alignment. Rebuild historical thresholds using only the permitted reference period.

## 2. Establish the reference

Replay the same dates with climatology and persistence. Use the ECMWF package for the official aggregation. Compare lead times separately and resample complete start dates.

## 3. Test one change

Fit an ordinal calibration model on rolling hindcasts per lead and variable. Compare raw frequencies and seasonal climatology on later years. Keep it if paired weekly skill improves and reliability curves improve in both tails. Freeze the split and decision rule before inspecting final scores.

## 4. Report

Record the commit, upstream versions, seeds, hardware, runtime, paired measurements and failure cases in [results](../results/README.md). Link each completed experiment from the [ideas log](ideas-log.md).

# Weekly calibration

**Does ordinal recalibration improve weekly temperature forecasts?**

Proposed follow-up. Execution is pending. [Existing project](../README.md) · [Ideas and prior decisions](../docs/ideas-log.md) · [Learning notes](../NOTES.md)

## Reading and reproduction

Learned post-processing can exploit regional structure. A calibration comparison needs an out-of-time reference because weeks share weather patterns. [Read the reference](https://arxiv.org/abs/2306.15956)

Start with [the existing project entry point](../scripts/demo.py). Match its split, preprocessing, scorer and compute budget before changing one factor. Record the upstream revision, dataset version, reported value, reproduced value and difference. If the population or metric differs, report the two estimates separately.

## Comparison

| Choice | Proposed design |
| --- | --- |
| Reference | seasonal climatology |
| Candidate | calibrated ensemble |
| Outcome | ranked probability score (lower is better) |
| Independent unit | non-overlapping seasonal block |
| Development grid | calibration window in years · 3, 5, 10 |

Fit each window on earlier years only. Compare one variable and lead at a time. Test reliability in the two tails.

**Source fields.** issue time, valid week, lead, grid cell, quintile probabilities and observation. Keep raw data in its authorised environment. Export only paired aggregate scores. Check missingness, duplicate IDs, group sizes, outliers, failed runs and split overlap before fitting. Keep the same cases across settings.

## Interview questions

**How is the endpoint calculated?** Sum squared differences of forecast and observed cumulative probabilities over the four quintile boundaries. Average grid cells using area weights.

**What could produce a misleading win?** Overlapping valid weeks inflate the apparent sample size. Use disjoint blocks and inspect the residual autocorrelation.

**Why compare in pairs?** For matched scores A and B, Var(B − A) = Var(A) + Var(B) − 2 Cov(A,B). Shared difficulty can reduce the variance of the difference. Equal group weights answer a different question from pooling all cases.

## Next decision

Check the original study criteria first. Freeze the setting on development scores. Inspect the held-out effect, its interval and the failure cases before accepting a change. Treat this replay as exploratory wherever the project specifies a different scorer, weighting or multiple-testing rule.

[Remote workflow](REMOTE.md) · [Machine-readable grid](study.json) · [Paper draft](manuscript.md)

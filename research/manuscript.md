# Weekly calibration — working manuscript

## Abstract

Learned post-processing can exploit regional structure. A calibration comparison needs an out-of-time reference because weeks share weather patterns. We propose a paired study of calibrated ensemble against seasonal climatology. The primary question is whether the change improves ranked probability score on unseen groups.

## Methods

Fit each window on earlier years only. Compare one variable and lead at a time. Test reliability in the two tails. The proposed search varies calibration window in years over 3, 5, 10. We select the best mean development gain, resolving ties by the listed order. Each non-overlapping seasonal block contributes equally to the exploratory estimate.

Sum squared differences of forecast and observed cumulative probabilities over the four quintile boundaries. Average grid cells using area weights.

## Planned results

| Comparison | Independent groups | Reference | Candidate | Signed gain | Interval |
| --- | --- | --- | --- | --- | --- |
| ranked probability score | pending | pending | pending | pending | pending |

Figure 1 will show the held-out paired gain with a zero reference line. Report the study-specific checks alongside the [replay report](REMOTE.md). Keep synthetic controls separate from measured evidence.

## Limitations

Overlapping valid weeks inflate the apparent sample size. Use disjoint blocks and inspect the residual autocorrelation. The development search adds selection uncertainty. The group bootstrap conditions on the already selected setting. Report how many groups were available and whether confirmation used genuinely fresh data.

## Reference

[Global subseasonal post-processing](https://arxiv.org/abs/2306.15956)

## Central Park historical replay

At one NOAA station, blending the nearest 24 years with climatology failed to beat uniform quintile probabilities. At 22 days, raw, blended and climatology RPS were 0.80448, 0.79804 and 0.79765. The paired annual 95% interval for blended minus climatology was [-0.00120, 0.00179]. At 29 days, raw, blended and climatology RPS were 0.80434, 0.79800 and 0.79765. The paired annual 95% interval for blended minus climatology was [-0.00077, 0.00153].

Reject this analogue feature for now. Check both tails on other stations with a newly reserved evaluation period before using it again.

![Paired study](../docs/figures/weekly.png)

## Matching the gridded forecast windows

A preselected 25% analogue blend with 24 neighbors showed little skill in a six-station weekly-high replay. At 19 days the change in ranked probability score versus climatology was -0.00076 [-0.00150, -0.00006] across 5 improving sites out of six. At 26 days the change in ranked probability score versus climatology was -0.00039 [-0.00115, +0.00035] across 4 improving sites out of six.

Evaluate grid-cell means against a frozen initialization-time archive. Check whether the shorter-lead signal persists outside this station panel.

# Ideas log (AI Weather Quest)

## To try

Start with the [reference run](PLAN.md). Freeze the comparison before tuning and use paired measurements on held-out examples.

### 1. Calibrate ensemble probabilities

Fit an ordinal calibration model on rolling hindcasts per lead and variable. Compare raw frequencies and seasonal climatology on later years.

**Decision.** Keep it if paired weekly skill improves and reliability curves improve in both tails.

### 2. Learn weather-regime neighbours

Retrieve analogues from past circulation maps using a compact encoder. Compare with calendar neighbours and remove the encoder in an ablation.

**Decision.** Require lower ranked probability score on held-out years and regions, including rare regimes.

### 3. Pool tropical storm evidence

Fit a basin-aware count model with shared seasonal effects and convert its forecasts to tercile probabilities. Compare with basin-only models.

**Decision.** Measure skill and high-activity reliability on complete unseen storm seasons. Retain pooling only if both improve.

## Tried: worked

No benchmark runs yet. Record the idea, score change, uncertainty and run link here.

## Tried: did not work (and why)

No failed experiments recorded. Include failures and inconclusive comparisons with the evidence and next decision.

## Central Park historical replay

At one NOAA station, blending the nearest 24 years with climatology failed to beat uniform quintile probabilities. At 22 days, raw, blended and climatology RPS were 0.80448, 0.79804 and 0.79765. The paired annual 95% interval for blended minus climatology was [-0.00120, 0.00179]. At 29 days, raw, blended and climatology RPS were 0.80434, 0.79800 and 0.79765. The paired annual 95% interval for blended minus climatology was [-0.00077, 0.00153].

Reject this analogue feature for now. Check both tails on other stations with a newly reserved evaluation period before using it again.

## Matching the gridded forecast windows

A preselected 25% analogue blend with 24 neighbors showed little skill in a six-station weekly-high replay. At 19 days the change in ranked probability score versus climatology was -0.00076 [-0.00150, -0.00006] across 5 improving sites out of six. At 26 days the change in ranked probability score versus climatology was -0.00039 [-0.00115, +0.00035] across 4 improving sites out of six.

Evaluate grid-cell means against a frozen initialization-time archive. Check whether the shorter-lead signal persists outside this station panel.

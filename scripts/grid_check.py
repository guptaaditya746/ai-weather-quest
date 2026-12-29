"""Check scripts/grid_task.py against the official AI-WQ package on real hindcast weeks.

For a few (variable, window, issue date) cases this compares, with the package's own functions:
  1. thresholds: compute_20yr_quintile_climatology.compute_20yr_avg vs our np.quantile
  2. observed bins: forecast_evaluation.conditional_obs_probs vs our categories()
  3. weekly RPSS: forecast_evaluation.work_out_RPSS vs our weighted sums, for every reference
  4. uniform 20% everywhere gives RPSS exactly 0 in work_out_RPSS
  5. one hindcast date written as a submission array passes the package's offline checks

Usage: python scripts/grid_check.py DATA_DIR    -> results/grid_check.json
"""
import contextlib
import io
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from AI_WQ_package import compute_20yr_quintile_climatology as clim
from AI_WQ_package import forecast_evaluation as fe

sys.path.insert(0, str(Path(__file__).parent))
from grid_submission import submission_array  # noqa: E402
from grid_task import LAT, WINDOWS, Grid, categories, forecast_one, reference_dates, rps  # noqa: E402

LON = np.arange(0.0, 360.0, 1.5)
CASES = [("tas", "days19-25", date(2012, 1, 5)), ("pr", "days26-32", date(2016, 7, 14)),
         ("mslp", "days19-25", date(2020, 2, 27)), ("pr", "days19-25", date(2021, 12, 30))]


def field(a, **dims):
    return xr.DataArray(a, dims=list(dims), coords={k: v for k, v in dims.items()})


def quiet(f, *args, **kw):
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*args, **kw)


def main(data):
    lsm_np = np.load(data / "land_sea_mask.npy")
    lsm = field(lsm_np, latitude=LAT, longitude=LON)
    out, grids = [], {}
    for var, win, issue in CASES:
        g = grids.setdefault(var, Grid(data, var))
        lead = WINDOWS[win]
        target = issue + timedelta(lead)
        # 1. thresholds through the package (weekly series as an xarray time axis)
        ref = reference_dates(target)
        lo = g.idx(min(ref)) - 1
        hi = g.idx(target) + 1
        weekly = field(g.week[lo:hi], time=pd.date_range(g.days[lo], periods=hi - lo, freq="D"),
                       latitude=LAT, longitude=LON)
        q_pkg = quiet(clim.compute_20yr_avg, weekly, target.year, pd.Timestamp(target), pd.Timestamp(target))
        q_pkg = q_pkg.isel(time=0).transpose("quantile", "latitude", "longitude").values
        S = g.at(ref)
        q_ours = np.quantile(S, [0.2, 0.4, 0.6, 0.8], axis=0)
        # 2. observed bins
        obs = g.at([target])[0]
        qb = field(q_ours, quintile=[0.2, 0.4, 0.6, 0.8], latitude=LAT, longitude=LON)
        obs_pkg = fe.conditional_obs_probs(field(obs, latitude=LAT, longitude=LON), qb)
        oc = categories(obs, q_ours)
        ours = np.stack([(oc == k) for k in range(5)]).astype(float)
        dry = q_ours.min(0) == q_ours.max(0)
        ours[:, dry] = np.nan
        same_bins = bool(np.array_equal(np.nan_to_num(obs_pkg.values.astype(float), nan=-1), np.nan_to_num(ours, nan=-1)))
        # 3./4. weekly RPSS per reference
        mask = lsm_np >= 0.5 if var in ("tas", "pr") else np.ones(lsm_np.shape, bool)
        probs, onehot, valid, _ = forecast_one(g, issue, lead, mask)
        w = np.cos(np.deg2rad(LAT))[:, None] * np.ones((1, 240))
        diffs = {}
        for m, p in probs.items():
            fc = field(p, quintile=[0.2, 0.4, 0.6, 0.8, 1.0], latitude=LAT, longitude=LON)
            pkg = float(quiet(fe.work_out_RPSS, fc, obs_pkg, var, lsm).compute())
            ww = np.where(valid, w, 0.0)
            mine = 1 - (ww * rps(p, onehot)).sum() / (ww * rps(probs["uniform"], onehot)).sum()
            diffs[m] = dict(package=pkg, ours=float(mine), abs_diff=abs(pkg - float(mine)))
        out.append(dict(var=var, window=win, issue=issue.isoformat(),
                        threshold_max_abs_diff=float(np.abs(q_pkg - q_ours).max()),
                        threshold_max_rel_diff=float((np.abs(q_pkg - q_ours) / (np.abs(q_pkg) + 1e-3)).max()),
                        same_observed_bins=same_bins, rpss=diffs,
                        uniform_rpss_package=diffs["uniform"]["package"]))
        print(out[-1], flush=True)
    # 5. submission array (format only, nothing is sent)
    probs, *_ = forecast_one(grids["tas"], date(2021, 12, 30), 18, np.ones((121, 240), bool))
    da = quiet(submission_array, probs["trend"], "tas", date(2021, 12, 30), 1)
    ok = dict(shape=list(da.shape), quintile=da.quintile.values.tolist(),
              sums_to_one_max_dev=float(np.abs(da.sum("quintile").values - 1).max()))
    worst = max(c["rpss"][m]["abs_diff"] for c in out for m in c["rpss"])
    from importlib.metadata import version
    res = dict(ai_wq_package=version("AI-WQ-package"), cases=out, submission_array_check=ok,
               worst_rpss_abs_diff=worst,
               all_thresholds_match=all(c["threshold_max_rel_diff"] < 1e-6 for c in out),
               all_bins_match=all(c["same_observed_bins"] for c in out),
               uniform_exactly_zero=all(c["uniform_rpss_package"] == 0.0 for c in out))
    Path(__file__).resolve().parents[1].joinpath("results", "grid_check.json").write_text(
        json.dumps(res, indent=1, allow_nan=False) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k != "cases"}, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))

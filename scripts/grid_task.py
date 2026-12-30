"""The AI Weather Quest task on the real ERA5 grid (hindcast replay, not a live forecast).

For every Thursday issue date, every variable (tas, mslp, pr) and both windows
(days 19-25 and 26-32), build quintile probabilities with simple references and score
them with the official RPSS rules:

  * thresholds: 20 previous years x (-4,-2,0,+2,+4) days = 100 weekly samples, as in
    AI_WQ_package.compute_20yr_quintile_climatology (years counted back from the target week)
  * observed category, dry-desert mask and RPS exactly as AI_WQ_package.forecast_evaluation
  * land mask (land fraction >= 0.5) for tas and pr, cos(latitude) weights
  * period RPSS = 1 - sum(weighted RPS forecast) / sum(weighted RPS climatology), pooled
    over all issue dates and grid points (ECMWF evaluation page)

References (all fixed before any evaluation year was scored; nothing is tuned):
  uniform        20% in every bin (RPSS = 0 by definition, a pipeline check)
  persist_hard   100% on the bin of the last observed week (issue-7 .. issue-1)
  persist_anom   the 100 reference samples shifted by last week's anomaly
  trend          the 100 reference samples moved along a per-cell linear trend to the target year
  trend_aXX      XX% x trend + (1-XX%) x 20%; ONE weight (25, 50 or 75) is picked on the dev
                 years (best mean dev RPSS over all 6 variable/window pairs) and called trend_mix
  analogue25     25% x (bins of the 24 of 100 samples whose "last week before issue" was
                 closest to this year's last week) + 75% x 20%, ported from the station study

Usage: python scripts/grid_task.py DATA_DIR [--vars tas,mslp,pr] [--years 2007-2021]
Writes results/grid_task.json and results/grid_task_maps.json.
"""
import argparse
import json
import os
import platform
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np
from dateutil.relativedelta import relativedelta

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cutoff import check_cutoff, week_end  # noqa: E402  (Day 1 data cut-off rule of the competition)

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = {"days19-25": 18, "days26-32": 25}       # target week starts issue + 18 / + 25 days
METHODS = ["uniform", "persist_hard", "persist_anom", "trend", "analogue25", "trend_a25", "trend_a50", "trend_a75"]
TREND_MIXES = ["trend_a25", "trend_a50", "trend_a75"]    # one of these is picked on dev years only
DEV_YEARS = range(2007, 2012)                      # debugging only, never used for a choice
EVAL_YEARS = range(2012, 2022)                     # untouched evaluation years (issue year)
OFFSETS = (-4, -2, 0, 2, 4)
LAT = np.arange(90.0, -91.0, -1.5)


def reference_dates(target):
    """The 100 week-start dates behind the thresholds for a week starting on `target`.

    Same arithmetic as AI_WQ_package.compute_20yr_quintile_climatology.compute_20yr_avg."""
    return [target + relativedelta(years=int(y)) + timedelta(days=d)
            for y in range(-20, 0) for d in OFFSETS]


def thursdays(years):
    d = date(years[0], 1, 1)
    d += timedelta((3 - d.weekday()) % 7)
    while d.year <= years[-1]:
        yield d
        d += timedelta(7)


def weekly_from_daily(daily, how):
    """weekly[i] = mean (or sum) of daily[i .. i+6]; the last 6 entries are NaN."""
    n = daily.shape[0]
    out = np.full(daily.shape, np.nan, np.float32)
    for r in range(0, daily.shape[1], 11):          # a few latitude rows at a time
        c = np.cumsum(np.asarray(daily[:, r:r + 11], np.float64), axis=0)
        c = np.concatenate([np.zeros((1,) + c.shape[1:]), c])
        s = c[7:] - c[:-7]
        out[: n - 6, r:r + 11] = s / 7 if how == "mean" else s
    return out


def categories(x, q):
    """Bin index 0..4 per sample, identical to conditional_obs_probs (ties go up)."""
    return (x[..., None, :, :] >= q).sum(-3) if x.ndim == 3 else (x >= q).sum(0)


def fractions(samples, q):
    cat = categories(samples, q)                    # (n, lat, lon)
    return np.stack([(cat == k).mean(0) for k in range(5)])


def rps(prob, obs_onehot):
    """Sum over the 5 cumulative bins of squared differences (the package's calculate_RPS)."""
    return ((np.cumsum(prob, 0) - np.cumsum(obs_onehot, 0)) ** 2).sum(0)


def trend_shift(samples, years, target_year):
    """Per-cell OLS slope of the samples on their year; move every sample to the target year."""
    t = years - years.mean()
    slope = np.tensordot(t, samples - samples.mean(0), axes=(0, 0)) / (t ** 2).sum()
    return samples + slope * (target_year - years)[:, None, None]


class Grid:
    def __init__(self, data, var):
        self.days = [date.fromisoformat(s) for s in (data / "days.txt").read_text().split()]
        self.first = self.days[0]
        daily = np.load(data / f"{var}.npy", mmap_mode="r")
        self.week = weekly_from_daily(daily, "sum" if var == "pr" else "mean")
        self.last_complete = self.days[-7]             # last week start with 7 days of data

    def idx(self, d):
        i = (d - self.first).days
        if i < 0 or d > self.last_complete:
            raise IndexError(f"week starting {d} is outside the downloaded data")
        return i

    def at(self, dates):
        return self.week[[self.idx(d) for d in dates]]


def forecast_one(g, issue, lead, mask):
    """All reference forecasts + the observed bins for one issue date and window."""
    target = issue + timedelta(lead)
    ref = reference_dates(target)
    # no future data (competition rule): every sample week ends by Day 1 = issue date 00 UTC
    check_cutoff([week_end(d) for d in ref], issue)
    S = g.at(ref)                                               # (100, lat, lon)
    q = np.quantile(S, [0.2, 0.4, 0.6, 0.8], axis=0)
    obs = g.at([target])[0]
    oc = categories(obs, q)
    onehot = np.stack([(oc == k) for k in range(5)]).astype(np.float64)
    valid = mask & (q.min(0) != q.max(0)) & np.isfinite(obs)    # dry-desert rule of the package

    last = issue - timedelta(7)                                 # last fully observed week: issue-7 .. issue-1
    now = g.at([last])[0]
    S_last = g.at(reference_dates(last))
    q_last = np.quantile(S_last, [0.2, 0.4, 0.6, 0.8], axis=0)
    hard_cat = categories(now, q_last)
    probs = {"uniform": np.full((5,) + obs.shape, 0.2)}
    probs["persist_hard"] = np.stack([(hard_cat == k) for k in range(5)]).astype(np.float64)
    probs["persist_anom"] = fractions(S + (now - S_last.mean(0)), q)
    years = np.array([d.year + (d.timetuple().tm_yday - 1) / 365.25 for d in ref])
    tyear = target.year + (target.timetuple().tm_yday - 1) / 365.25
    probs["trend"] = fractions(trend_shift(S, years, tyear), q)
    for name in TREND_MIXES:                                    # alpha * trend + (1 - alpha) * 20%
        alpha = int(name[-2:]) / 100
        probs[name] = alpha * probs["trend"] + (1 - alpha) * 0.2
    pred_dates = [d - timedelta(lead) - timedelta(7) for d in ref]  # each sample's own "last week"
    # competition rule: every other input week must also end at or before Day 1 00 UTC
    check_cutoff([week_end(d) for d in [last] + reference_dates(last) + pred_dates], issue)
    pred = g.at(pred_dates)
    near = np.argsort(np.abs(pred - now), axis=0, kind="stable")[:24]
    cat_s = categories(S, q)
    near_cat = np.take_along_axis(cat_s, near, 0)
    ana = np.stack([(near_cat == k).mean(0) for k in range(5)])
    probs["analogue25"] = 0.75 * 0.2 + 0.25 * ana
    # in-sample check: share of the 100 reference samples per bin (should be ~20% each)
    in_ref = np.stack([(cat_s == k).mean(0) for k in range(5)])
    return probs, onehot, valid, in_ref


def run(data, var, years, maps, grid=None, lsm=None):
    """grid / lsm: optional replacements (used by official_obs.py for the official data and mask)."""
    g = Grid(data, var) if grid is None else grid
    lsm = np.load(data / "land_sea_mask.npy") if lsm is None else lsm
    mask = lsm >= 0.5 if var in ("tas", "pr") else np.ones(lsm.shape, bool)
    w = np.cos(np.deg2rad(LAT))[:, None] * np.ones((1, 240))
    out = {}
    for win, lead in WINDOWS.items():
        rows = []
        cell = {m: np.zeros(w.shape) for m in ["uniform", "trend", "analogue25"] + TREND_MIXES}
        for issue in thursdays(years):
            probs, onehot, valid, in_ref = forecast_one(g, issue, lead, mask)
            ww = np.where(valid, w, 0.0)
            row = dict(issue=issue.isoformat(), cells=int(valid.sum()))
            for m, p in probs.items():
                r = np.where(valid, rps(p, onehot), 0.0)
                row[m] = float((ww * r).sum())
                if issue.year in EVAL_YEARS and m in cell:
                    cell[m] += r
            row["obs_share"] = [float((ww * onehot[k]).sum() / ww.sum()) for k in range(5)]
            row["ref_share"] = [float((ww * in_ref[k]).sum() / ww.sum()) for k in range(5)]
            rows.append(row)
        out[win] = rows
        if maps is not None:
            maps[f"{var}/{win}"] = {m: cell[m] for m in cell}
        print(var, win, len(rows), "issues", flush=True)
    return out


def period(rows, m):
    return 1 - sum(r[m] for r in rows) / sum(r["uniform"] for r in rows)


def block_bootstrap(rows, m, draws=10000, seed=42, other="uniform"):
    """95% interval of period RPSS (or of RPSS_m - RPSS_other) resampling whole issue years."""
    yrs = sorted({r["issue"][:4] for r in rows})
    f = np.array([sum(r[m] for r in rows if r["issue"][:4] == y) for y in yrs])
    c = np.array([sum(r["uniform"] for r in rows if r["issue"][:4] == y) for y in yrs])
    o = np.array([sum(r[other] for r in rows if r["issue"][:4] == y) for y in yrs])
    pick = np.random.default_rng(seed).integers(0, len(yrs), (draws, len(yrs)))
    stat = (o[pick].sum(1) - f[pick].sum(1)) / c[pick].sum(1)   # = RPSS_m - RPSS_other
    return np.quantile(stat, [0.025, 0.975]).tolist()


def pick_mix(raw):
    """The trend weight with the best mean dev-year RPSS over all variables and windows."""
    score = {m: np.mean([period([r for r in rows if int(r["issue"][:4]) in DEV_YEARS], m)
                         for wins in raw.values() for rows in wins.values()]) for m in TREND_MIXES}
    return max(score, key=score.get), score


def summarise(raw):
    summary = {}
    for var, wins in raw.items():
        for win, rows in wins.items():
            for split, yrs in (("dev", DEV_YEARS), ("eval", EVAL_YEARS)):
                sub = [r for r in rows if int(r["issue"][:4]) in yrs]
                s = {"n_issues": len(sub), "years": f"{yrs[0]}-{yrs[-1]}"}
                for m in METHODS:
                    s[m] = {"rpss": period(sub, m)}
                    if split == "eval" and m != "uniform":
                        lo, hi = block_bootstrap(sub, m)
                        s[m].update(ci95=[lo, hi], beats_climatology=bool(lo > 0),
                                    weeks_better=int(sum(r[m] < r["uniform"] for r in sub)))
                if split == "eval":
                    s["analogue25_minus_trend_ci95"] = block_bootstrap(sub, "analogue25", other="trend")
                s["obs_share"] = np.mean([r["obs_share"] for r in sub], 0).tolist()
                s["ref_share"] = np.mean([r["ref_share"] for r in sub], 0).tolist()
                summary[f"{var}/{win}/{split}"] = s
    return summary


def coarse_map(cell_fc, cell_clim):
    """RPSS per 3-degree box (2x2 cells; the last latitude row dropped), 3 decimals."""
    f = cell_fc[:120].reshape(60, 2, 120, 2).sum((1, 3))
    c = cell_clim[:120].reshape(60, 2, 120, 2).sum((1, 3))
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.where(c > 0, 1 - f / c, np.nan)
    return [[None if not np.isfinite(v) else round(float(v), 3) for v in row] for row in r]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("data", type=Path)
    p.add_argument("--vars", default="tas,mslp,pr")
    p.add_argument("--years", default="2007-2021")
    p.add_argument("--out", default="grid_task")
    a = p.parse_args()
    y0, y1 = map(int, a.years.split("-"))
    t0 = time.time()
    raw, maps = {}, {}
    for var in a.vars.split(","):
        raw[var] = run(a.data, var, range(y0, y1 + 1), maps)
    manifest = json.loads((a.data / "manifest.json").read_text())
    import AI_WQ_package
    from importlib.metadata import version
    result = dict(
        what="ERA5 reanalysis replay (hindcast) of the AI Weather Quest task; not a live forecast and not a leaderboard rank",
        grid="1.5 degree, 121 x 240 (90 to -90, 0 to 358.5), WeatherBench 2 conservative regridding of ERA5",
        store=manifest["store"], data_days=[manifest["start"], manifest["end"]], data_sha256=manifest["sha256"],
        windows=WINDOWS, methods=METHODS, dev_years=f"{DEV_YEARS[0]}-{DEV_YEARS[-1]}",
        eval_years=f"{EVAL_YEARS[0]}-{EVAL_YEARS[-1]}",
        rules=dict(thresholds="20 previous years x offsets (-4,-2,0,2,4) days = 100 weekly samples, np.quantile linear",
                   masks="land fraction >= 0.5 for tas and pr; pr cells with all four thresholds equal removed",
                   weights="cos(latitude)", period_rpss="1 - sum(w*RPS_fc) / sum(w*RPS_uniform) over issue dates and cells",
                   bootstrap="10000 draws of whole issue years, seed 42, percentile 95% interval",
                   decision="beats climatology if eval-period RPSS > 0 and the 95% interval is above 0"),
        versions=dict(python=platform.python_version(), numpy=np.__version__, ai_wq_package=version("AI-WQ-package")),
        trend_mix_choice=dict(zip(("chosen", "dev_mean_rpss"), pick_mix(raw))),
        summary=summarise(raw), weekly=raw, seconds=round(time.time() - t0, 1),
        threads=os.environ.get("OMP_NUM_THREADS"))
    (ROOT / "results" / f"{a.out}.json").write_text(json.dumps(result, separators=(",", ":"), allow_nan=False) + "\n")
    chosen = result["trend_mix_choice"]["chosen"]
    mp = {k: {m: coarse_map(v[m], v["uniform"]) for m in ("trend", chosen, "analogue25")} for k, v in maps.items()}
    (ROOT / "results" / f"{a.out}_maps.json").write_text(
        json.dumps(dict(note="period RPSS on eval years per 3-degree box (2x2 grid cells), rows 90N..-88.5, cols 0..358.5E",
                        eval_years=result["eval_years"], maps=mp), separators=(",", ":")) + "\n")
    print(json.dumps(result["summary"], indent=1))

"""Rescore the references with the OFFICIAL AI Weather Quest data (needs the files from official_fetch.py).

Three parts, all CPU, nothing is submitted:

  data     How close is the WeatherBench 2 ERA5 (used so far) to the official training data and
           land-sea mask? Weekly bias and RMS difference on the eval target weeks; land cells.
  hindcast The same replay as grid_task.py (issue years 2007-2021, dev 2007-2011, eval 2012-2021,
           same references, same rules, same year-block bootstrap), but every weekly field comes from
           the official training files and the mask is the official land-sea mask. Nothing is retuned:
           the trend mix stays at the 25% chosen before. Then official minus WeatherBench 2 RPSS,
           paired by issue year. A sample of weeks is also scored with the package's work_out_RPSS.
  live     The real competition weeks (Thursday issues from 14 August 2025) with the official weekly
           observations, the official 20-year quintile files and the package's own scoring
           (conditional_obs_probs, calculate_RPS, work_out_RPSS). Forecasts use only data up to
           Day 1 00 UTC (check_cutoff). Persistence and analogues need last week's field, which the
           training files only hold up to their latency, so they are scored on fewer weeks.

Usage: python scripts/official_obs.py OFFICIAL_DIR WB2_DIR [--workers 3]
  OFFICIAL_DIR: training/, obs/, clim/, land_sea_mask_1pt5DEG.nc, competition dates file
  WB2_DIR:      the grid_fetch.py output (for the data comparison only)
Writes results/official_obs.json.
"""
import argparse
import contextlib
import csv
import hashlib
import io
import json
import os
import platform
import sys
import time
from datetime import date, datetime, timedelta
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grid_task as gt  # noqa: E402
from cutoff import check_cutoff, week_end  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
STAT = {"tas": "WEEKLYMEAN", "mslp": "WEEKLYMEAN", "pr": "WEEKLYSUM"}
LIVE_METHODS = ["uniform", "trend_a25", "analogue25", "trend", "persist_hard", "persist_anom"]
NEEDS_LAST_WEEK = {"analogue25", "persist_hard", "persist_anom"}
BLOCK = 4          # live period: resample blocks of 4 consecutive issue dates
W = np.cos(np.deg2rad(gt.LAT))[:, None] * np.ones((1, 240))


def quiet(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*a, **k)


class OfficialGrid(gt.Grid):
    """grid_task.Grid built from the official seven-day rolling files (label = first day of the week)."""

    def __init__(self, official, var):
        import xarray as xr
        files = sorted((official / "training").glob(f"{var}_sevenday_{STAT[var]}_*.nc"))
        arrs, days = [], []
        for f in files:
            with xr.open_dataset(f) as ds:
                da = ds[var].transpose("time", "latitude", "longitude")
                assert float(da.latitude[0]) == 90.0 and float(da.longitude[1]) == 1.5
                arrs.append(da.values.astype(np.float32))
                days += [date.fromisoformat(str(t)[:10]) for t in da.time.values]
        assert all((b - a).days == 1 for a, b in zip(days, days[1:])), "gap in training days"
        self.days, self.first = days, days[0]
        self.week = np.concatenate(arrs)
        ok = np.isfinite(self.week).all((1, 2))
        self.last_complete = days[int(np.flatnonzero(ok)[-1])]
        self.files = [f.name for f in files]


class LiveGrid(OfficialGrid):
    """Same, but weeks that are not in the files come back as NaN (marks a forecast as not possible)."""

    def at(self, dates):
        out = np.full((len(dates), 121, 240), np.nan, np.float32)
        for k, d in enumerate(dates):
            i = (d - self.first).days
            if 0 <= i and d <= self.last_complete:
                out[k] = self.week[i]
        return out


def official_mask(official):
    import xarray as xr
    with xr.open_dataset(official / "land_sea_mask_1pt5DEG.nc") as ds:
        m = ds["lsm"].squeeze().values.astype(np.float64)
    assert m.shape == (121, 240)
    return m


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 24), b""):
            h.update(block)
    return h.hexdigest()


# ---------------------------------------------------------------- part 1: data comparison
def compare_data(official, wb2, var):
    g_off = OfficialGrid(official, var)
    g_wb = gt.Grid(wb2, var)
    lsm_off = official_mask(official)
    lsm_wb = np.load(wb2 / "land_sea_mask.npy")
    targets = [i + timedelta(lead) for i in gt.thursdays(gt.EVAL_YEARS) for lead in gt.WINDOWS.values()]
    a, b = g_off.at(targets).astype(np.float64), g_wb.at(targets).astype(np.float64)
    mask = lsm_off >= 0.5 if var in ("tas", "pr") else np.ones((121, 240), bool)
    ww = np.where(mask, W, 0)[None] * np.ones((len(targets), 1, 1))
    d = a - b
    corr = np.corrcoef((a - a.mean(0)).ravel()[ww.ravel() > 0], (b - b.mean(0)).ravel()[ww.ravel() > 0])[0, 1]
    return dict(weeks=len(targets), unit={"tas": "K", "mslp": "Pa", "pr": "mm per week"}[var],
                weighted_mean_official_minus_wb2=float((ww * d).sum() / ww.sum()),
                weighted_rms_difference=float(np.sqrt((ww * d ** 2).sum() / ww.sum())),
                max_abs_difference=float(np.abs(d[ww > 0]).max()),
                anomaly_correlation=float(corr),
                weighted_spread_of_official=float(np.sqrt((ww * (a - a.mean(0)) ** 2).sum() / ww.sum())),
                land_cells_official=int((lsm_off >= 0.5).sum()), land_cells_wb2=int((lsm_wb >= 0.5).sum()),
                land_cells_differ=int(((lsm_off >= 0.5) != (lsm_wb >= 0.5)).sum()))


# ---------------------------------------------------------------- part 2: hindcast
def hindcast(official, var):
    g = OfficialGrid(official, var)
    maps = {}
    t0 = time.time()
    rows = gt.run(None, var, range(2007, 2022), maps, grid=g, lsm=official_mask(official))
    return var, rows, round(time.time() - t0, 1), g.files


def package_check(official, var, n_every=13):
    """Score every n-th eval issue with the package's conditional_obs_probs + work_out_RPSS."""
    import xarray as xr
    from AI_WQ_package import forecast_evaluation as fe
    g = OfficialGrid(official, var)
    lsm_np = official_mask(official)
    lsm = xr.DataArray(lsm_np, dims=["latitude", "longitude"],
                       coords=dict(latitude=gt.LAT, longitude=np.arange(0, 360, 1.5)))
    mask = lsm_np >= 0.5 if var in ("tas", "pr") else np.ones(lsm_np.shape, bool)
    worst, n = 0.0, 0
    for k, issue in enumerate(gt.thursdays(gt.EVAL_YEARS)):
        if k % n_every:
            continue
        for lead in gt.WINDOWS.values():
            probs, onehot, valid, _ = gt.forecast_one(g, issue, lead, mask)
            target = issue + timedelta(lead)
            S = g.at(gt.reference_dates(target))
            q = xr.DataArray(np.quantile(S, [0.2, 0.4, 0.6, 0.8], axis=0), dims=["quintile", "latitude", "longitude"],
                             coords=dict(quintile=[0.2, 0.4, 0.6, 0.8], latitude=gt.LAT, longitude=lsm.longitude))
            obs = xr.DataArray(g.at([target])[0], dims=["latitude", "longitude"], coords=dict(lsm.coords))
            obs_p = fe.conditional_obs_probs(obs, q)
            ww = np.where(valid, W, 0)
            for m in ("uniform", "trend_a25", "analogue25"):
                fc = xr.DataArray(probs[m], dims=["quintile", "latitude", "longitude"],
                                  coords=dict(quintile=[0.2, 0.4, 0.6, 0.8, 1.0], latitude=gt.LAT, longitude=lsm.longitude))
                pkg = float(quiet(fe.work_out_RPSS, fc, obs_p, var, lsm).compute())
                ours = 1 - (ww * gt.rps(probs[m], onehot)).sum() / (ww * gt.rps(probs["uniform"], onehot)).sum()
                worst = max(worst, abs(pkg - float(ours)))
                n += 1
    return var, dict(weeks_checked=n // 3, scores_checked=n, max_abs_rpss_difference=worst)


def paired_diff(rows_a, rows_b, m, draws=10000, seed=42):
    """RPSS(a) - RPSS(b) for method m, and a 95% interval resampling whole issue years jointly."""
    yrs = sorted({r["issue"][:4] for r in rows_a})
    assert [r["issue"] for r in rows_a] == [r["issue"] for r in rows_b]
    s = {k: np.array([[sum(r[col] for r in rows if r["issue"][:4] == y) for y in yrs]
                      for col in (m, "uniform")]) for k, rows in (("a", rows_a), ("b", rows_b))}
    pick = np.random.default_rng(seed).integers(0, len(yrs), (draws, len(yrs)))
    ra = 1 - s["a"][0][pick].sum(1) / s["a"][1][pick].sum(1)
    rb = 1 - s["b"][0][pick].sum(1) / s["b"][1][pick].sum(1)
    point = (1 - s["a"][0].sum() / s["a"][1].sum()) - (1 - s["b"][0].sum() / s["b"][1].sum())
    return float(point), np.quantile(ra - rb, [0.025, 0.975]).tolist()


# ---------------------------------------------------------------- part 3: live competition weeks
def competition_issues(official):
    rows = list(csv.DictReader(open(official / "competition_dates_ED2_Aug25_Aug31.csv")))
    return sorted({datetime.strptime(r["Start date"], "%A %d-%b-%Y %H:%M").date() for r in rows if r.get("Start date")})


def live(official, var):
    import xarray as xr
    from AI_WQ_package import forecast_evaluation as fe
    g = LiveGrid(official, var)
    lsm_np = official_mask(official)
    coords = dict(latitude=gt.LAT, longitude=np.arange(0, 360, 1.5))
    lsm = xr.DataArray(lsm_np, dims=["latitude", "longitude"], coords=coords)
    allm = np.ones(lsm_np.shape, bool)
    out, qdiff, obs_vs_training, cutoff_checks = {}, 0.0, [], 0
    for win, lead in gt.WINDOWS.items():
        rows = []
        for issue in competition_issues(official):
            target = issue + timedelta(lead)
            s = target.strftime("%Y%m%d")
            fo = official / "obs" / f"{var}_obs_{STAT[var]}_{s}.nc"
            fq = official / "clim" / f"{var}_20yrCLIM_{STAT[var]}_quintiles_{s}.nc"
            if not (fo.exists() and fq.exists()):
                continue
            with xr.open_dataset(fo) as ds:   # obs files name the field t2m / msl / pr
                (name,) = [k for k in ds.data_vars if k != "time_bnds"]
                obs = ds[name].squeeze().load()
                obs = obs.drop_vars([c for c in obs.coords if c not in ("latitude", "longitude")])
            with xr.open_dataset(fq) as ds:
                q = ds[var].squeeze().rename(quantile="quintile").load()
                q = q.drop_vars([c for c in q.coords if c not in ("quintile", "latitude", "longitude")])
            obs = obs.assign_coords(coords)
            q = q.assign_coords(coords)
            # forecasts: every input week must end by Day 1 00 UTC (also checked inside forecast_one)
            ref = gt.reference_dates(target)
            cutoff_checks += check_cutoff([week_end(d) for d in ref], issue)
            probs, _, _, _ = gt.forecast_one(g, issue, lead, allm)
            S = g.at(ref)
            q_ours = np.quantile(S, [0.2, 0.4, 0.6, 0.8], axis=0)
            qdiff = max(qdiff, float(np.nanmax(np.abs(q_ours - q.values) / (np.abs(q.values) + 1e-3))))
            tr = g.at([target])[0]
            if np.isfinite(tr).all():   # the official obs and the training file describe the same week
                obs_vs_training.append(float(np.abs(tr - obs.values).max()))
            has_last = np.isfinite(g.at([issue - timedelta(7)])[0]).all()
            obs_p = fe.conditional_obs_probs(obs, q)
            row = dict(issue=issue.isoformat(), target=target.isoformat(), has_last_week=bool(has_last))
            for m in LIVE_METHODS:
                if m in NEEDS_LAST_WEEK and not has_last:
                    continue
                fc = xr.DataArray(probs[m], dims=["quintile", "latitude", "longitude"],
                                  coords=dict(quintile=[0.2, 0.4, 0.6, 0.8, 1.0], **coords))
                row[m] = float(quiet(fe.calculate_RPS, fc, obs_p, var, lsm).compute())   # weighted mean RPS
                row[m + "_rpss_week"] = float(quiet(fe.work_out_RPSS, fc, obs_p, var, lsm).compute())
            rows.append(row)
        out[win] = rows
        print(var, win, len(rows), "live weeks", flush=True)
    return var, out, dict(max_rel_threshold_difference=qdiff,
                          weeks_obs_in_training=len(obs_vs_training),
                          max_abs_obs_minus_training=max(obs_vs_training) if obs_vs_training else None,
                          cutoff_inputs_checked=cutoff_checks, training_last_week=g.last_complete.isoformat())


def live_summary(rows, m, draws=10000, seed=42):
    sub = [r for r in rows if m in r]
    f = np.array([r[m] for r in sub])
    c = np.array([r["uniform"] for r in sub])
    nb = int(np.ceil(len(sub) / BLOCK))
    fb = np.array([f[i * BLOCK:(i + 1) * BLOCK].sum() for i in range(nb)])
    cb = np.array([c[i * BLOCK:(i + 1) * BLOCK].sum() for i in range(nb)])
    pick = np.random.default_rng(seed).integers(0, nb, (draws, nb))
    stat = 1 - fb[pick].sum(1) / cb[pick].sum(1)
    lo, hi = np.quantile(stat, [0.025, 0.975]).tolist()
    return dict(n_issues=len(sub), first_issue=sub[0]["issue"], last_issue=sub[-1]["issue"],
                rpss=float(1 - f.sum() / c.sum()), ci95=[lo, hi], beats_climatology=bool(lo > 0),
                weeks_better=int((f < c).sum()),
                trend_a25_same_weeks=float(1 - sum(r["trend_a25"] for r in sub) / c.sum()))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("official", type=Path)
    p.add_argument("wb2", type=Path)
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--parts", default="data,hindcast,live")
    a = p.parse_args()
    t0 = time.time()
    VARS = ["tas", "mslp", "pr"]
    parts = a.parts.split(",")
    res = {}
    with Pool(a.workers) as pool:
        if "data" in parts:
            res["data_comparison"] = dict(zip(VARS, pool.starmap(compare_data, [(a.official, a.wb2, v) for v in VARS])))
            print(json.dumps(res["data_comparison"], indent=1), flush=True)
        if "live" in parts:
            lv = pool.starmap(live, [(a.official, v) for v in VARS])
            res["live"] = {}
            for var, wins, checks in lv:
                for win, rows in wins.items():
                    res["live"][f"{var}/{win}"] = dict(
                        checks=checks,
                        summary={m: live_summary(rows, m) for m in LIVE_METHODS if m != "uniform"},
                        weekly=rows)
            print(json.dumps({k: {m: (round(s["rpss"], 4), [round(x, 4) for x in s["ci95"]], s["n_issues"])
                                  for m, s in v["summary"].items()} for k, v in res["live"].items()}, indent=1), flush=True)
        if "hindcast" in parts:
            hc = pool.starmap(hindcast, [(a.official, v) for v in VARS])
            chk = dict(pool.starmap(package_check, [(a.official, v) for v in VARS]))
            raw = {var: rows for var, rows, _, _ in hc}
            old = json.loads((ROOT / "results" / "grid_task.json").read_text())
            summary = gt.summarise(raw)
            comp = {}
            for var in VARS:
                for win in gt.WINDOWS:
                    ev_new = [r for r in raw[var][win] if int(r["issue"][:4]) in gt.EVAL_YEARS]
                    ev_old = [r for r in old["weekly"][var][win] if int(r["issue"][:4]) in gt.EVAL_YEARS]
                    comp[f"{var}/{win}"] = {}
                    for m in ("trend_a25", "analogue25", "trend", "persist_anom", "persist_hard"):
                        d, ci = paired_diff(ev_new, ev_old, m)
                        comp[f"{var}/{win}"][m] = dict(
                            official=summary[f"{var}/{win}/eval"][m]["rpss"],
                            official_ci95=summary[f"{var}/{win}/eval"][m]["ci95"],
                            wb2=old["summary"][f"{var}/{win}/eval"][m]["rpss"],
                            wb2_ci95=old["summary"][f"{var}/{win}/eval"][m]["ci95"],
                            official_minus_wb2=d, diff_ci95=ci,
                            same_verdict=bool(summary[f"{var}/{win}/eval"][m]["beats_climatology"]
                                              == old["summary"][f"{var}/{win}/eval"][m]["beats_climatology"]))
                    comp[f"{var}/{win}"]["obs_share_official"] = summary[f"{var}/{win}/eval"]["obs_share"]
                    comp[f"{var}/{win}"]["obs_share_wb2"] = old["summary"][f"{var}/{win}/eval"]["obs_share"]
            mix, dev = gt.pick_mix(raw)
            res["hindcast"] = dict(
                note="same code, years, references and bootstrap as grid_task.json; only the data and mask changed",
                eval_years="2012-2021", dev_years="2007-2011", trend_mix_used="trend_a25 (fixed before, not retuned)",
                dev_pick_with_official_data=dict(chosen=mix, dev_mean_rpss=dev),
                seconds={var: s for var, _, s, _ in hc}, package_work_out_RPSS_check=chk,
                comparison=comp, summary=summary)
            res["training_files"] = {var: dict(n=len(f), first=f[0], last=f[-1]) for var, _, _, f in hc}
    from importlib.metadata import version
    out_path = ROOT / "results" / "official_obs.json"
    prev = json.loads(out_path.read_text()) if out_path.exists() else {}
    prev.update(res)
    prev.update(
        what=("Official AI Weather Quest data: ERA5-based training files, weekly observations, 20-year quintile files "
              "and land-sea mask, downloaded with the official AI-WQ package after registration. Hindcast replay and "
              "past competition weeks; not a live submission and not a leaderboard rank."),
        source=dict(package="AI-WQ-package", package_version=version("AI-WQ-package"),
                    download_toolkit=f"sites-toolkit {version('sites-toolkit')} (ECBox)",
                    functions=["retrieve_training_data.retrieve_annual_training_data",
                               "retrieve_evaluation_data.retrieve_weekly_obs",
                               "retrieve_evaluation_data.retrieve_20yr_quantile_clim",
                               "retrieve_evaluation_data.retrieve_land_sea_mask",
                               "forecast_evaluation.conditional_obs_probs / calculate_RPS / work_out_RPSS"],
                    land_sea_mask_sha256=sha256(a.official / "land_sea_mask_1pt5DEG.nc"),
                    counts=dict(training_files=len(list((a.official / "training").glob("*.nc"))),
                                weekly_obs_files=len(list((a.official / "obs").glob("*.nc"))),
                                quintile_files=len(list((a.official / "clim").glob("*.nc"))))),
        cutoff_rule=("Day 1 = Thursday 00:00 UTC initialisation; inputs must have timestamps at or before it "
                     "(terms and submitting-forecasts pages); enforced by scripts/cutoff.py check_cutoff"),
        live_bootstrap=f"10000 draws of blocks of {BLOCK} consecutive issue dates, seed 42, percentile 95% interval",
        hindcast_bootstrap="10000 draws of whole issue years, seed 42, percentile 95% interval",
        decision="beats climatology if period RPSS > 0 and the 95% interval is above 0",
        versions=dict(python=platform.python_version(), numpy=np.__version__),
        compute=dict(gpu="none", cpu_processes=a.workers, threads_per_process=os.environ.get("OMP_NUM_THREADS")))
    prev.setdefault("seconds", {})
    prev["seconds"].update({p_: round(time.time() - t0, 1) for p_ in [",".join(parts)]})
    out_path.write_text(json.dumps(prev, separators=(",", ":"), allow_nan=False) + "\n")
    print("wrote", out_path, round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    main()

"""Download the official AI Weather Quest data with the official AI-WQ package (needs registration).

The password is read from ~/.aiwq_password inside this process and handed straight to the
package. It is never printed, logged or written anywhere; error messages are scrubbed.
Nothing is uploaded or submitted: this script only calls the package's download functions.

  mask       retrieve_evaluation_data.retrieve_land_sea_mask
  dates      the competition dates file (the same file retrieve_all_competition_fcdates reads)
  training   retrieve_training_data.retrieve_annual_training_data for --years and --vars
  obs        retrieve_evaluation_data.retrieve_weekly_obs for every Monday window start
             (issue + 18 and issue + 25 days) of the competition dates up to --until
  clim       retrieve_evaluation_data.retrieve_20yr_quantile_clim for the same Mondays

Usage: python scripts/official_fetch.py OUT_DIR mask|dates|training|obs|clim [--years 1986-2022]
Each file is fetched once; files already present are skipped. A log line per file is printed.
"""
import argparse
import contextlib
import csv
import io
import os
import time
from datetime import date, datetime, timedelta
from pathlib import Path

DATES_FILE = "competition_dates_ED2_Aug25_Aug31.csv"


def _password():
    with open(os.path.expanduser("~/.aiwq_password")) as f:
        return f.read().strip()


def _scrub(text, secret):
    return text.replace(secret, "***") if secret else text


def safe_call(f, *args, secret, **kw):
    """Run a download; on failure return a scrubbed error text instead of raising (no traceback)."""
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            f(*args, **kw)
        return None
    except Exception as e:  # report the chain of messages, never the arguments
        msgs, cur = [], e
        while cur is not None and len(msgs) < 4:
            msgs.append(f"{type(cur).__name__}: {cur}")
            cur = cur.__cause__ or cur.__context__
        return _scrub(" <- ".join(msgs), secret)[:500]


def competition_mondays(out, until):
    rows = list(csv.DictReader(open(out / DATES_FILE)))
    issues = sorted({datetime.strptime(r["Start date"], "%A %d-%b-%Y %H:%M").date() for r in rows
                     if r.get("Start date")})
    issues = [d for d in issues if d + timedelta(31) <= until]   # window must be over
    return issues, sorted({d + timedelta(k) for d in issues for k in (18, 25)})


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("what", choices=["mask", "dates", "training", "obs", "clim"])
    p.add_argument("--years", default="1986-2022")
    p.add_argument("--vars", default="tas,mslp,pr")
    p.add_argument("--until", default=date.today().isoformat(), help="last day a window may end")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    from AI_WQ_package import retrieve_evaluation_data as red
    from AI_WQ_package import retrieve_training_data as rtd
    pw = _password()
    jobs = []   # (label, local file, function, args)
    if a.what == "mask":
        jobs.append(("mask", a.out / "land_sea_mask_1pt5DEG.nc", red.retrieve_land_sea_mask, (pw, str(a.out))))
    elif a.what == "dates":
        jobs.append(("dates", a.out / DATES_FILE, red.ecbox_loading, (DATES_FILE, str(a.out / DATES_FILE), pw)))
    elif a.what == "training":
        y0, y1 = map(int, a.years.split("-"))
        d = a.out / "training"
        d.mkdir(exist_ok=True)
        for var in a.vars.split(","):
            stat = "WEEKLYSUM" if var == "pr" else "WEEKLYMEAN"
            for y in range(y0, y1 + 1):
                jobs.append((f"{var} {y}", d / f"{var}_sevenday_{stat}_{y}.nc",
                             rtd.retrieve_annual_training_data, (y, var, pw, str(d))))
    else:
        _, mondays = competition_mondays(a.out, date.fromisoformat(a.until))
        d = a.out / a.what
        d.mkdir(exist_ok=True)
        for var in a.vars.split(","):
            for m in mondays:
                s = m.strftime("%Y%m%d")
                if a.what == "obs":
                    name = f"{var}_obs_{'WEEKLYSUM' if var == 'pr' else 'WEEKLYMEAN'}_{s}.nc"
                    jobs.append((f"obs {var} {s}", d / name, red.retrieve_weekly_obs, (s, var, pw, str(d))))
                else:
                    name = f"{var}_20yrCLIM_{'WEEKLYSUM' if var == 'pr' else 'WEEKLYMEAN'}_quintiles_{s}.nc"
                    jobs.append((f"clim {var} {s}", d / name, red.retrieve_20yr_quantile_clim, (s, var, pw, str(d))))
    failures = 0
    for label, path, f, args in jobs:
        if path.exists() and path.stat().st_size > 0:
            continue
        t0 = time.time()
        err = safe_call(f, *args, secret=pw)
        size = path.stat().st_size if path.exists() else 0
        print(f"{label}: {'ok' if err is None else 'FAILED'} {size} bytes {time.time() - t0:.1f}s"
              + ("" if err is None else f" | {err}"), flush=True)
        if err is not None:
            failures += 1
            if failures >= 3 and a.what in ("mask", "dates", "training"):
                print("three failures: stopping (no retry loop)")
                break
    del pw


if __name__ == "__main__":
    main()

"""Turn quintile probabilities into the official submission array. Never uploads anything.

Builds the same (quintile, latitude, longitude) DataArray as
AI_WQ_package.forecast_submission.AI_WQ_create_empty_dataarray, but without the call that
asks the ECMWF server for team identifiers (that needs a registration password). The
team/model identifiers are left as placeholders. Then runs the package's offline checks
(grid, quintile coordinate, 0..1 range, sum to 1). Submission itself needs the owner's
registration and consent: see the README "Open work".

The forecast comes from grid_task.forecast_one, which refuses any input that ends after Day 1
(the issue Thursday, 00 UTC): see scripts/cutoff.py for the competition rule.

Usage: python scripts/grid_submission.py DATA_DIR OUT.nc [--issue 2021-12-30 --var tas --period 1]
(writes the trend-aware climatology for that hindcast date, as a format example)
"""
import argparse
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import xarray as xr
from AI_WQ_package import check_fc_submission as chk

SPECS = {"tas": ("2 metre temperature probability", "time: mean (interval: 6 hours)", "t2m", 24.75),
         "mslp": ("Mean sea level pressure probability", "time: mean (interval: 6 hours)", "mslp", 24.75),
         "pr": ("Total precipitation probability", "time: sum (interval: 24 hours)", "tp", 25.0)}


def submission_array(prob, variable, issue, period):
    """prob: (5, 121, 240), latitude 90..-90, longitude 0..358.5. issue: a Thursday."""
    if issue.weekday() != 3:
        raise ValueError("issue date must be a Thursday")
    name, method, short, end1 = SPECS[variable]
    start, end = (18.0, end1) if str(period) == "1" else (25.0, end1 + 7)
    t = np.datetime64(issue.isoformat() + "T00:00:00")
    coords = dict(quintile=("quintile", np.arange(1, 6) / 5),
                  latitude=("latitude", np.arange(90.0, -91.0, -1.5)),
                  longitude=("longitude", np.arange(0.0, 360.0, 1.5)),
                  forecast_issue_date=t,
                  forecast_period_start=t + np.timedelta64(int(start * 24), "h"),
                  forecast_period_end=t + np.timedelta64(int(end * 24), "h"))
    if variable == "tas":
        coords["height"] = 2
    da = xr.DataArray(np.asarray(prob, np.float64), dims=["quintile", "latitude", "longitude"], coords=coords,
                      attrs=dict(standard_name=name, cell_methods=method, units="1",
                                 Conventions="CF-1.6", forecast_period_bounds_units="days into forecast",
                                 forecast_period_bounds=f"[{start},{end}]", shortName=short,
                                 originating_centre="PLACEHOLDER", expver="PLACEHOLDER",
                                 teamname="PLACEHOLDER", modelname="PLACEHOLDER"))
    da = chk.check_and_flip_latitudes(da)
    da = chk.check_and_convert_longitudes(da)
    chk.check_quintile_range(da)
    chk.check_data_characteristics(da, variable, issue.strftime("%Y%m%d"), str(period))
    return da


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    from grid_task import Grid, forecast_one, WINDOWS
    p = argparse.ArgumentParser()
    p.add_argument("data", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--issue", default="2021-12-30")
    p.add_argument("--var", default="tas")
    p.add_argument("--period", default="1")
    a = p.parse_args()
    issue = date.fromisoformat(a.issue)
    g = Grid(a.data, a.var)
    lead = WINDOWS["days19-25" if a.period == "1" else "days26-32"]
    probs, *_ = forecast_one(g, issue, lead, np.ones((121, 240), bool))
    da = submission_array(probs["trend"], a.var, issue, a.period)
    da.to_netcdf(a.out)
    print(da)
    print("window:", issue + timedelta(lead), "to", issue + timedelta(lead + 6))

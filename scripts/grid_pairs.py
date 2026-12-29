"""Paired follow-up comparisons on the eval years, read from results/grid_task.json (no new data).

analogue25 - trend mix: both put 25% weight on a signal and 75% on 20%, so this is a fair
pair. Positive = the analogue mix is better. 95% interval from whole issue years, as before.
Also the period RPSS of the chosen trend mix per eval year (to see if one year drives it).

Usage: python scripts/grid_pairs.py   -> results/grid_pairs.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from grid_task import EVAL_YEARS, block_bootstrap, period  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    res = json.loads((ROOT / "results" / "grid_task.json").read_text())
    mix = res["trend_mix_choice"]["chosen"]
    out = dict(source="results/grid_task.json", trend_mix=mix, eval_years=res["eval_years"], pairs={})
    for var, wins in res["weekly"].items():
        for win, rows in wins.items():
            ev = [r for r in rows if int(r["issue"][:4]) in EVAL_YEARS]
            d = period(ev, "analogue25") - period(ev, mix)
            out["pairs"][f"{var}/{win}"] = dict(
                analogue25_minus_trend_mix=d,
                ci95=block_bootstrap(ev, "analogue25", other=mix),
                weeks_analogue_better=int(sum(r["analogue25"] < r[mix] for r in ev)),
                n_weeks=len(ev),
                trend_mix_rpss_by_year={str(y): period([r for r in ev if int(r["issue"][:4]) == y], mix)
                                        for y in EVAL_YEARS})
    (ROOT / "results" / "grid_pairs.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    for k, v in out["pairs"].items():
        print(k, round(v["analogue25_minus_trend_mix"], 4), [round(x, 4) for x in v["ci95"]],
              v["weeks_analogue_better"], {y: round(r, 3) for y, r in v["trend_mix_rpss_by_year"].items()})

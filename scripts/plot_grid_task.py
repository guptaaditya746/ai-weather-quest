"""Charts for the gridded hindcast: results/grid_task.json and grid_task_maps.json -> docs/figures/.

grid_task.png      period RPSS with 95% year-block intervals, every reference, eval years
grid_task_map.png  world maps of period RPSS for the chosen trend mix, days 19-25 and 26-32
grid_task_bins.png how often the observed week fell in each quintile on eval years (20% = no shift)
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs" / "figures"
VARS = {"tas": "2 m temperature", "mslp": "Sea-level pressure", "pr": "Precipitation"}
WINS = {"days19-25": "days 19-25", "days26-32": "days 26-32"}
COL = {"days19-25": "#257de0", "days26-32": "#f47230"}
INK, INK2 = "#191919", "#666666"


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(INK2)
    ax.spines["bottom"].set_color(INK2)
    ax.tick_params(colors=INK2)


def forest(res):
    s = res["summary"]
    mix = res["trend_mix_choice"]["chosen"]
    rows = [("persist_hard", "Persistence (100% on last week's bin)"),
            ("persist_anom", "Persistence of last week's anomaly"),
            ("trend", "Trend-aware climatology (raw)"),
            (mix, f"Trend mix ({int(mix[-2:])}% trend, picked on 2007-2011)"),
            ("analogue25", "25% analogue mix (station recipe)")]
    fig, axes = plt.subplots(2, 3, figsize=(15, 7.5), gridspec_kw=dict(height_ratios=[1.3, 0.8]))
    for c, (v, vname) in enumerate(VARS.items()):
        for r, keep in enumerate((rows, rows[3:])):
            ax = axes[r, c]
            for k, (m, label) in enumerate(keep):
                for j, (w, wname) in enumerate(WINS.items()):
                    e = s[f"{v}/{w}/eval"][m]
                    y = k + (j - 0.5) * 0.3
                    lo, hi = e["ci95"]
                    ax.plot([lo, hi], [y, y], color=COL[w], lw=2)
                    ax.plot(e["rpss"], y, "o", color=COL[w], ms=7, mec="white", mew=1.5,
                            label=wname if (k == 0 and c == 0) else None)
                    if r == 1:
                        ax.annotate(f"{e['rpss']:+.4f}", (hi, y), xytext=(4, 0), textcoords="offset points",
                                    va="center", fontsize=8, color=INK2)
            ax.axvline(0, color=INK, lw=1)
            ax.set_yticks(range(len(keep)))
            ax.set_yticklabels([lab for _, lab in keep] if c == 0 else [], fontsize=9, color=INK)
            ax.invert_yaxis()
            style(ax)
            if r == 0:
                ax.set_title(vname, fontsize=12, color=INK)
            ax.set_xlabel("period RPSS (0 = uniform 20%, above 0 = better)" if r == 1 else "", fontsize=9, color=INK2)
        axes[1, c].margins(x=0.25)
        axes[1, c].xaxis.set_major_locator(plt.MaxNLocator(4))
    axes[0, 0].legend(frameon=False, loc="lower left", fontsize=9)
    fig.text(0.01, 0.97, f"ERA5 hindcast replay, Thursday issues {res['eval_years']} (untouched years), 1.5° grid. "
             "Top: all references. Bottom: zoom on the two 25% mixes. Bars: 95% interval, whole years resampled.",
             fontsize=10, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(FIG / "grid_task.png", dpi=110)
    plt.close(fig)


def world(maps, res):
    mix = res["trend_mix_choice"]["chosen"]
    cmap = LinearSegmentedColormap.from_list("div", ["#c2410c", "#f47230", "#efefef", "#257de0", "#174a8b"])
    fig, axes = plt.subplots(3, 2, figsize=(13, 10), gridspec_kw=dict(hspace=0.35))
    for r, v in enumerate(VARS):
        for c, w in enumerate(WINS):
            ax = axes[r, c]
            z = np.array([[np.nan if x is None else x for x in row] for row in maps["maps"][f"{v}/{w}"][mix]], float)
            im = ax.imshow(z, cmap=cmap, vmin=-0.1, vmax=0.1, extent=(0, 360, -90, 90), aspect="auto",
                           interpolation="nearest")
            ax.set_facecolor("#d9d9d9")
            ax.set_title(f"{VARS[v]}, {WINS[w]}", fontsize=11, color=INK)
            ax.set_xticks([0, 90, 180, 270, 360])
            ax.set_yticks([-60, 0, 60])
            style(ax)
            if r == 2:
                ax.set_xlabel("longitude (degrees east)", color=INK2)
    fig.colorbar(im, ax=axes, shrink=0.6, label="period RPSS per 3° box (blue = better than 20%, orange = worse)")
    fig.suptitle(f"Where the trend mix ({int(mix[-2:])}% trend) helps, eval years {res['eval_years']}. "
                 "Grey = masked (sea for temperature and rain, dry deserts for rain)", fontsize=11, color=INK)
    fig.savefig(FIG / "grid_task_map.png", dpi=100, bbox_inches="tight")
    plt.close(fig)


def bins(res):
    s = res["summary"]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), sharey=True)
    x = np.arange(5)
    for c, (v, vname) in enumerate(VARS.items()):
        ax = axes[c]
        for j, (w, wname) in enumerate(WINS.items()):
            share = np.array(s[f"{v}/{w}/eval"]["obs_share"]) * 100
            ax.bar(x + (j - 0.5) * 0.38, share, 0.36, color=COL[w], label=wname)
        ref = np.array(s[f"{v}/days19-25/eval"]["ref_share"]) * 100
        ax.plot(x, ref, "_", color=INK, ms=26, mew=2, label="inside the 20 reference years")
        ax.axhline(20, color=INK2, lw=1, ls="--")
        ax.set_xticks(x)
        ax.set_xticklabels(["lowest", "2", "3", "4", "highest"])
        ax.set_title(vname, fontsize=12, color=INK)
        style(ax)
    axes[0].set_ylabel("% of area-weighted cells and weeks", color=INK2)
    axes[0].legend(frameon=False, fontsize=8, loc="upper left")
    fig.suptitle(f"Which quintile did the real week fall in? Eval years {res['eval_years']} "
                 "(20% each if the past 20 years were a fair guide)", fontsize=11, color=INK)
    fig.tight_layout()
    fig.savefig(FIG / "grid_task_bins.png", dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    res = json.loads((ROOT / "results" / "grid_task.json").read_text())
    maps = json.loads((ROOT / "results" / "grid_task_maps.json").read_text())
    forest(res)
    world(maps, res)
    bins(res)

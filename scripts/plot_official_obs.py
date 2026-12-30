"""Chart for results/official_obs.json -> docs/figures/official_obs.png.

For each variable and window: period RPSS with 95% intervals of the trend mix and the 25% analogue
mix, scored three ways: WeatherBench 2 ERA5 (2012-2021, as before), the official training data and
land-sea mask (same years), and the official observations of past competition weeks (2025-2026).
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
VARS = {"tas": "Temperature", "mslp": "Pressure", "pr": "Rain"}
WINS = {"days19-25": "days 19-25", "days26-32": "days 26-32"}
METHODS = {"trend_a25": "Trend mix (25% trend)", "analogue25": "25% analogue mix"}
INK, INK2 = "#191919", "#666666"
SOURCES = [("wb2", "ERA5 from WeatherBench 2, 2012-2021", "#9c9c9c"),
           ("official", "Official training data + mask, 2012-2021", "#257de0"),
           ("live", "Official observations, competition weeks 2025-26", "#f47230")]


def main():
    res = json.loads((ROOT / "results" / "official_obs.json").read_text())
    comp, live = res["hindcast"]["comparison"], res["live"]
    fig, axes = plt.subplots(1, 2, figsize=(14, 6.5), sharey=True)
    labels = []
    for ax, (m, mname) in zip(axes, METHODS.items()):
        k = 0
        for v, vname in VARS.items():
            for w, wname in WINS.items():
                c = comp[f"{v}/{w}"][m]
                lv = live[f"{v}/{w}"]["summary"][m]
                vals = {"wb2": (c["wb2"], c["wb2_ci95"]), "official": (c["official"], c["official_ci95"]),
                        "live": (lv["rpss"], lv["ci95"])}
                for j, (key, lab, col) in enumerate(SOURCES):
                    y = k + (j - 1) * 0.25
                    r, (lo, hi) = vals[key]
                    ax.plot([lo, hi], [y, y], color=col, lw=2, solid_capstyle="round")
                    ax.plot(r, y, "o", color=col, ms=7, mec="white", mew=1.5, label=lab if k == 0 else None)
                if m == "trend_a25":
                    labels.append(f"{vname}, {wname}")
                k += 1
        ax.axvline(0, color=INK, lw=1)
        ax.set_title(mname, color=INK, fontsize=12, loc="left")
        ax.set_xlabel("Period RPSS (above 0 = better than climatology)", color=INK2)
        ax.grid(axis="x", color="#e5e5e5", lw=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.tick_params(colors=INK2)
    axes[0].set_yticks(range(len(labels)))
    axes[0].set_yticklabels(labels, color=INK)
    axes[0].invert_yaxis()
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.01, 0.95),
               ncol=3, frameon=False, fontsize=10)
    fig.suptitle("Same references, three data sources: dots = period RPSS, lines = 95% interval. "
                 "Rain gains with official data come from tied zero-rain thresholds (see text)",
                 x=0.01, ha="left", color=INK, fontsize=13, y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.89))
    out = ROOT / "docs" / "figures" / "official_obs.png"
    fig.savefig(out, dpi=130)
    print("wrote", out)


if __name__ == "__main__":
    main()

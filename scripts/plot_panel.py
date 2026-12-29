"""Chart of the six-station check: blend minus climatology RPS per station and overall."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TEAL, ORANGE, GRAY, INK, MUTED = "#005E73", "#B44316", "#8A8FA3", "#1F2230", "#6B6F80"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#C9CCD6", "axes.labelcolor": INK, "text.color": INK,
                     "xtick.color": MUTED, "ytick.color": INK, "axes.titleweight": "bold",
                     "axes.titlelocation": "left", "axes.titlesize": 12})

NAMES = {"USW00094728": "New York (Central Park)", "USW00023174": "Los Angeles airport",
         "USW00024233": "Seattle-Tacoma airport", "USW00094846": "Chicago O'Hare",
         "USW00012960": "Houston airport", "USW00012839": "Miami airport"}
data = json.loads(Path("results/panel.json").read_text())
leads = [("19", "days 19-25", TEAL), ("26", "days 26-32", ORANGE)]
sites = list(data["19"]["station_delta"])
fig, ax = plt.subplots(figsize=(8.2, 4.4), layout="constrained")
ax.axvline(0, color=INK, lw=0.8)
for j, (lead, label, colour) in enumerate(leads):
    off = (j - 0.5) * 0.26
    for y, site in enumerate(sites):
        ax.scatter(data[lead]["station_delta"][site], y + 1.4 + off, s=40, color=colour, zorder=3,
                   label=label if y == 0 else None)
    lo, hi = data[lead]["interval"]
    ax.plot([lo, hi], [off, off], color=colour, lw=3, alpha=0.45, solid_capstyle="round")
    ax.scatter(data[lead]["delta"], off, s=80, color=colour, zorder=3, marker="D")
ax.set_yticks([0] + [y + 1.4 for y in range(len(sites))],
              ["All six, 95% interval"] + [NAMES.get(s, s) for s in sites])
ax.get_yticklabels()[0].set_fontweight("bold")
ax.invert_yaxis()
ax.set_xlabel("change in ranked probability score vs climatology (left of 0 = blend is better)")
ax.grid(axis="x", color="#ECEDF1")
ax.legend(frameon=False, title="forecast window", loc="lower right")
ax.set_title("The analogue blend barely beats climatology, and only at days 19-25")
fig.text(0.01, -0.04, "Weekly high temperature, 2006-2025, five categories. Interval: 5,000 draws of whole years, "
         "all stations together. Scores are near 0.8, so these changes are below 0.5%.", fontsize=8, color=MUTED)
Path("docs/figures").mkdir(parents=True, exist_ok=True)
fig.savefig("docs/figures/panel.png", dpi=200, bbox_inches="tight")

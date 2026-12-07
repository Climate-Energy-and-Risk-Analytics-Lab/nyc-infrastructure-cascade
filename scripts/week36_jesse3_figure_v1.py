"""Week 36: figure for the paired pilot (legacy power layer against Jesse's three-snapshot power state).

Left:  one point per storm and horizon - change in mean failed sites, jesse3 minus legacy, as a share of legacy,
       against the storm's expected number of flood seeds. Blue = by 6 h, orange = by 96 h.
Right: one point per run of the storms run at the larger size - change in failed sites by 96 h in that run against
       the number of project power nodes out in Jesse's paired run at the peak.

  python scripts/week36_jesse3_figure_v1.py --json analysis/week36_jesse3/week36_jesse3_pilot_v1.json
"""
import argparse, json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ap = argparse.ArgumentParser(); ap.add_argument("--json", default="analysis/week36_jesse3/week36_jesse3_pilot_v1.json"); ap.add_argument("--out", default="")
a = ap.parse_args()
R = json.load(open(a.json))["results"]["static"]
out = a.out or os.path.join(os.path.dirname(a.json), "week36_jesse3_pilot_v1.png")
INK, MUTED, GRID, BLUE, ORANGE = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left"})
fig, (ax, bx) = plt.subplots(1, 2, figsize=(14.5, 5.8), dpi=160, gridspec_kw={"wspace": 0.28})

x = np.array([r["expected_seeds"] for r in R.values()])
y6 = np.array([100 * r["failed_by"]["6"]["rel"] for r in R.values()]); y96 = np.array([100 * r["failed_by"]["96"]["rel"] for r in R.values()])
ax.axhline(0, color=MUTED, lw=1, zorder=1)
ax.scatter(x, y6, s=46, color=BLUE, edgecolor="white", linewidth=1.2, zorder=3, label="by 6 h after the peak")
ax.scatter(x, y96, s=46, color=ORANGE, edgecolor="white", linewidth=1.2, marker="D", zorder=3, label="by 96 h after the peak")
ax.set_xlabel("Storm size: expected number of sites failed directly by flooding"); ax.set_ylabel("Change in failed sites, % of the previous version")
runs = sorted({r["runs"] for r in R.values()})
ax.set_title("Fewer early failures in every storm;\nmore late failures only in the larger ones", color=INK, fontsize=12.5, fontweight="bold", pad=24)
ax.text(0, 1.02, f"{len(R)} storms, static flooding, {runs[0]} to {runs[-1]} paired runs each. The storms share their random draws.", transform=ax.transAxes, color=MUTED, fontsize=9.5)
ax.grid(axis="y", color=GRID, lw=0.8, zorder=0); ax.tick_params(length=0)
ax.legend(frameon=False, loc="lower left", fontsize=10, labelcolor=INK, handletextpad=0.3)
i = int(np.argmax(x)); ax.set_xlim(x.min() - 25, x.max() * 1.13)
ax.annotate(f"{y96[i]:+.0f} %", (x[i], y96[i]), xytext=(9, -4), textcoords="offset points", ha="left", color=INK, fontsize=10)
ax.annotate(f"{y6[i]:+.0f} %", (x[i], y6[i]), xytext=(9, -4), textcoords="offset points", ha="left", color=INK, fontsize=10)

big = {s: r for s, r in R.items() if r.get("tier") == "focus"}
k = np.concatenate([np.array(r["jesse_state_per_run"]) for r in big.values()])
d = np.concatenate([np.array(r["totals_96"]["jesse3"]) - np.array(r["totals_96"]["legacy"]) for r in big.values()])
bx.axhline(0, color=MUTED, lw=1, zorder=1)
bx.scatter(k + np.random.default_rng(0).uniform(-0.25, 0.25, len(k)), d, s=22, color=BLUE, alpha=0.45, edgecolor="none", zorder=3)
bx.set_xlabel("Project power nodes out in Jesse's paired run, at the storm peak"); bx.set_ylabel("Change in failed sites by 96 h, that run")
bx.set_title("The increase comes from the few runs\nin which a whole bus goes out", color=INK, fontsize=12.5, fontweight="bold", pad=24)
bx.text(0, 1.02, f"{len(k):,} paired runs of {len(big)} storms; each dot is one run", transform=bx.transAxes, color=MUTED, fontsize=9.5)
bx.grid(axis="y", color=GRID, lw=0.8, zorder=0); bx.tick_params(length=0)
lo, hi = k <= 5, k >= 6
if lo.any(): bx.text(0.20, 0.10, f"0 to 5 nodes out: {lo.mean():.0%} of runs,\nmean change {d[lo].mean():+.0f} sites", transform=bx.transAxes, color=INK, fontsize=10, va="center")
if hi.any(): bx.text(0.44, 0.60, f"6 or more out: {hi.mean():.0%} of runs,\nmean change {d[hi].mean():+.0f} sites", transform=bx.transAxes, color=INK, fontsize=10, va="center")
fig.savefig(out, bbox_inches="tight", facecolor="white"); print("[written]", out)

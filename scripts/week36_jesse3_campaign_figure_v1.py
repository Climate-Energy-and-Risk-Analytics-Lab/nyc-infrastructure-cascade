"""Week 36: figure for the 1,000-run campaign (previous power layer against Jesse's three-snapshot power state).

Top row, one storm each: how the 1,000 runs are distributed over the number of sites failed by 96 h after the peak,
previous version (blue) against Jesse's layer (orange), same run index in both.
  left    a small storm that already had two outcomes: nothing changes
  middle  a large storm: Jesse's layer adds a high outcome in about a quarter of the runs
  right   the mid-century GeoClaw storm with arrival timing: the high outcome goes from nearly certain to about half
Bottom row:
  left    change in failed sites, summed over the 71 storms, by horizon, for static and for arrival labels
  right   surrogate error at 96 h on the 13 test storms: the poster surrogate on its own labels, the same checkpoints
          against the new labels, and retrained on the new labels; the tick is the error between two halves of the
          simulator's own runs

Every number on the figure is read from analysis/week36_jesse3/campaign and analysis/week36_jesse3/surrogate.

  python scripts/week36_jesse3_campaign_figure_v1.py
"""
import argparse, json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(REPO)
ap = argparse.ArgumentParser(); ap.add_argument("--dir", default="analysis/week36_jesse3"); ap.add_argument("--out", default="")
a = ap.parse_args()
CD, SD = os.path.join(a.dir, "campaign"), os.path.join(a.dir, "surrogate", "numbers")
POSTER = "data/hpc_results_aug2026/gnn_fragility_numbers_v1"
out = a.out or os.path.join(a.dir, "week36_jesse3_campaign_v1.png")
INK, MUTED, GRID, BLUE, ORANGE, AQUA = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230", "#00b894"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5, "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left"})

camp = {m: json.load(open(f"{CD}/week36_jesse3_campaign_{m}_v1.json")) for m in ("static", "arrival")}
runs = {m: json.load(open(f"{CD}/week36_jesse3_campaign_{m}_runs_v1.json"))["storms"] for m in ("static", "arrival")}


def split(l, j):
    """Midpoint of the largest gap in the pooled, sorted run totals between the 2.5th and 97.5th percentile."""
    x = np.sort(np.concatenate([l, j])); n = len(x); lo, hi = int(0.025 * n), int(0.975 * n)
    k = int(np.argmax(np.diff(x[lo:hi]))); return float((x[lo + k] + x[lo + k + 1]) / 2)


fig = plt.figure(figsize=(15.5, 10.2), dpi=160)
gs = fig.add_gridspec(2, 6, hspace=0.58, wspace=1.3)
top = [fig.add_subplot(gs[0, 0:2]), fig.add_subplot(gs[0, 2:4]), fig.add_subplot(gs[0, 4:6])]
dx, ex = fig.add_subplot(gs[1, 0:3]), fig.add_subplot(gs[1, 3:6])


def title(ax, head, sub, sub2=None):
    ax.set_title(head, color=INK, fontsize=12, fontweight="bold", pad=38 if sub2 else 22)
    ax.text(0, 1.10 if sub2 else 1.03, sub, transform=ax.transAxes, color=MUTED, fontsize=9.2)
    if sub2:
        ax.text(0, 1.03, sub2, transform=ax.transAxes, color=INK, fontsize=9.6)


panels = [("static", "syn2_t580w24_wl2p439", "A small two-outcome storm: unchanged", "static labels"),
          ("static", "syn_ts_605_5_3p7563", "A large storm gains a rare bad outcome", "static labels"),
          ("arrival", "geoclaw_2050", "A storm on the edge tips half as often", "arrival timing")]
for ax, (m, s, head, mode_txt) in zip(top, panels):
    l = np.array(runs[m][s]["totals_96"]["legacy"]); j = np.array(runs[m][s]["totals_96"]["jesse3"]); thr = split(l, j)
    lo, hi = min(l.min(), j.min()), max(l.max(), j.max()); w = 125
    edges = np.arange(np.floor(lo / w) * w, np.ceil(hi / w) * w + w, w)
    hl = np.histogram(l, edges)[0] / 10; hj = np.histogram(j, edges)[0] / 10          # % of 1,000 runs
    c = (edges[:-1] + edges[1:]) / 2
    ax.bar(c - w * 0.21, hl, width=w * 0.38, color=BLUE, zorder=3, label="previous power layer")
    ax.bar(c + w * 0.21, hj, width=w * 0.38, color=ORANGE, zorder=3, label="Jesse's power layer")
    ax.axvline(thr, color=MUTED, lw=1, ls=(0, (3, 3)), zorder=2)
    sl, sj = 100 * (l > thr).mean(), 100 * (j > thr).mean()
    title(ax, head, f"{s}, {mode_txt}, {len(l):,} paired runs", f"Runs above the dashed split: previous {sl:.1f} %, Jesse's {sj:.1f} %")
    ymax = max(hl.max(), hj.max()); ax.set_ylim(0, ymax * 1.12)
    ax.set_xlabel("Sites failed by 96 h after the peak, one run"); ax.set_ylabel("% of runs")
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0); ax.tick_params(length=0)
top[0].legend(frameon=False, loc="center", bbox_to_anchor=(0.50, 0.62), fontsize=9.6, labelcolor=INK, handlelength=1.2, handletextpad=0.5)

# ---- bottom left: change by horizon, both label modes --------------------------------------------------------------
xs, labs, vals, groups = [], [], [], []
pos = 0
for m, name in (("static", "static labels"), ("arrival", "arrival labels")):
    s = camp[m]["summary"]; start = pos
    for h in s["horizons"]:
        xs.append(pos); labs.append(f"{h}"); vals.append(100 * s["all"][str(h)]["rel"]); pos += 1
    groups.append((name, start, pos - 1)); pos += 1.2
dx.axhline(0, color=MUTED, lw=1, zorder=1)
dx.bar(xs, vals, width=0.62, color=MUTED, zorder=3)
for x, v in zip(xs, vals):
    dx.text(x, v + (0.5 if v >= 0 else -0.5), f"{v:+.1f}", ha="center", va="bottom" if v >= 0 else "top", color=INK, fontsize=9.2)
dx.set_xticks(xs); dx.set_xticklabels(labs)
for name, x0, x1 in groups:
    dx.text((x0 + x1) / 2, -0.15, name + ", hours after the peak", transform=dx.get_xaxis_transform(), ha="center", color=INK, fontsize=10)
dx.set_ylim(min(vals) - 3.5, max(vals) + 3.5)
dx.set_ylabel("Change in failed sites, %")
s_ = camp["static"]["summary"]
title(dx, "On average: fewer early failures, about the same late",
      f"Jesse's layer against the previous one; failed sites summed over {s_['storms']} storms, {s_['runs']:,} paired runs each")
dx.grid(axis="y", color=GRID, lw=0.8, zorder=0); dx.tick_params(length=0)

# ---- bottom right: surrogate error ------------------------------------------------------------------------------------
ARM = "a1a_lognormal_l1"


def mean96(path, block="model", key="mae_all_per_t"):
    t = json.load(open(path))["test_per_scenario"]; return 100 * float(np.mean([t[s][block][key][-1] for s in t]))


series = [("poster surrogate, previous labels", BLUE, lambda cell, k: f"{POSTER}/e2e_{ARM}_{cell}_s{k}.json"),
          ("same checkpoints, new labels", AQUA, lambda cell, k: f"{SD}/asis_e2e_{ARM}_{cell}_s{k}.json"),
          ("retrained, new labels", ORANGE, lambda cell, k: f"{SD}/retrained_e2e_{ARM}_{cell}_s{k}.json")]
cells = [("static labels", "static_plain"), ("arrival labels", "arrival_timing")]
bw = 0.24
for gi, (gname, cell) in enumerate(cells):
    for si, (name, col, path) in enumerate(series):
        v = float(np.mean([mean96(path(cell, k)) for k in (1, 2)])); fl = float(np.mean([mean96(path(cell, k), "floor_split_half") for k in (1, 2)]))
        x = gi + (si - 1) * (bw + 0.03)
        ex.bar(x, v, width=bw, color=col, zorder=3, label=name if gi == 0 else None)
        ex.text(x, v + 0.08, f"{v:.2f}", ha="center", va="bottom", color=INK, fontsize=9.6)
        ex.plot([x - bw / 2, x + bw / 2], [fl, fl], color=INK, lw=2, zorder=4, solid_capstyle="butt")
        if gi == len(cells) - 1 and si == len(series) - 1:
            ex.annotate("black tick: two halves of\nthe simulator's own runs", (x + bw / 2, fl), xytext=(10, 0), textcoords="offset points", ha="left", va="center", color=INK, fontsize=9)
ex.set_xticks(range(len(cells))); ex.set_xticklabels([c[0] for c in cells], color=INK, fontsize=10)
ex.set_xlim(-0.55, len(cells) + 0.12); ex.set_ylim(0, 7.4)
ex.set_ylabel("Error at 96 h, points")
title(ex, "The surrogate has to be retrained; then most of its accuracy returns",
      "Mean |surrogate - simulator| failure probability over all sites; 13 test storms, two seeds")
ex.grid(axis="y", color=GRID, lw=0.8, zorder=0); ex.tick_params(length=0)
ex.legend(frameon=False, loc="upper left", fontsize=9.6, labelcolor=INK, handlelength=1.2, handletextpad=0.5)

fig.savefig(out, bbox_inches="tight", facecolor="white"); print("[written]", out)

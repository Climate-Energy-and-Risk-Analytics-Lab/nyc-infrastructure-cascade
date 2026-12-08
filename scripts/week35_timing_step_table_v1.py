"""Week 35: table of the time-step sensitivity study (arms written by week35_timing_step_run_v1.py).

For every storm and evaluation step: the baseline (arm U) mean number of failed sites, the paired change when the
whole flood arrives 6 h earlier (W - U), the paired change when only the telecom demand-surge clock is moved 6 h
later (Pplus - U; U equals the translated reference R, checked where R was run), and their ratio. The mirror pair
(flood 6 h later V - U; surge 6 h earlier Pminus - U) is reported where run. Pairs share run index and random draws.
Counts are sites failed by peak + 96 h and by peak + 360 h. Intervals: 95 % bootstrap over runs (2,000 resamples,
the same resampled runs in numerator and denominator).

  python scripts/week35_timing_step_table_v1.py --root data/simulation_dyn_check/w35_step_v1 --out-dir analysis/week35_timing_step
"""
import argparse, glob, json, os, sys
import numpy as np

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--root", default="data/simulation_dyn_check/w35_step_v1"); ap.add_argument("--out-dir", default="analysis/week35_timing_step")
ap.add_argument("--boot", type=int, default=2000); ap.add_argument("--no-plot", action="store_true")
a = ap.parse_args()
ORDER = ["campaign", "6", "3", "2", "1"]; HZ = ("t96", "t360")


def load(storm, grid, arm):
    p = os.path.join(a.root, storm, f"g{grid}", arm, f"cascade_results_nyc_{storm}.json")
    if not os.path.exists(p): return None
    runs = json.load(open(p)); meta = json.load(open(os.path.join(os.path.dirname(p), "arm_meta_v1.json"))) if os.path.exists(os.path.join(os.path.dirname(p), "arm_meta_v1.json")) else {}
    out = {h: np.array([r["by_timestep"][h] for r in runs], dtype=float) for h in HZ}
    out["telecom_intra"] = np.array([r.get("cause_counts", {}).get("intra_telecom", 0) for r in runs], dtype=float)
    out["seeds"] = np.array([r["direct_failures"] for r in runs]); out["n"] = len(runs); out["sec_per_run"] = meta.get("seconds", float("nan")) / max(len(runs), 1); out["depth_source"] = meta.get("depth_source", "")
    out["fingerprint"] = [(r["by_timestep"]["t96"], r["by_timestep"]["t360"]) for r in runs]   # intermediate looks differ by the origin rule (Week 25); the end states must not
    return out


def paired(x, y, rng):
    d = x - y; n = len(d); b = np.array([d[rng.integers(0, n, n)].mean() for _ in range(a.boot)])
    return {"mean": float(d.mean()), "sd": float(d.std(ddof=1)), "lo": float(np.percentile(b, 2.5)), "hi": float(np.percentile(b, 97.5)), "up": int((d > 0).sum()), "down": int((d < 0).sum())}


def ratio(num, den, rng):
    n = len(num); idx = rng.integers(0, n, (a.boot, n)); nm, dm = num[idx].mean(1), den[idx].mean(1); ok = np.abs(dm) > 1e-9; r = nm[ok] / dm[ok]
    return {"value": float(num.mean() / den.mean()) if abs(den.mean()) > 1e-9 else None, "lo": float(np.percentile(r, 2.5)) if ok.any() else None, "hi": float(np.percentile(r, 97.5)) if ok.any() else None,
            "denominator_interval_excludes_zero": bool(np.percentile(dm, 2.5) > 0 or np.percentile(dm, 97.5) < 0)}


storms = sorted(os.path.basename(p) for p in glob.glob(os.path.join(a.root, "*")) if os.path.isdir(p))
if not storms: sys.exit(f"STOP: nothing under {a.root}")
rng = np.random.default_rng(0); res = {}
for s in storms:
    res[s] = {}
    for g in ORDER:
        A = {arm: load(s, g, arm) for arm in ("U", "W", "V", "R", "Pplus", "Pminus")}
        if A["U"] is None: continue
        U = A["U"]; row = {"n": U["n"], "mean_seeds": float(U["seeds"].mean()), "depth_source": U["depth_source"], "sec_per_run": {k: v["sec_per_run"] for k, v in A.items() if v}, "arms": [k for k, v in A.items() if v]}
        if A["R"] is not None: row["R_equals_U_runs"] = int(sum(x == y for x, y in zip(A["R"]["fingerprint"], U["fingerprint"])))
        for h in HZ:
            o = {"U_mean": float(U[h].mean()), "U_sd": float(U[h].std(ddof=1)), "super_cascade_share_U": float((U[h] >= 3000).mean())}
            for arm in ("W", "V", "Pplus", "Pminus"):
                if A[arm] is not None and A[arm]["n"] == U["n"]: o[f"{arm}_minus_U"] = paired(A[arm][h], U[h], rng)
            if "W_minus_U" in o and "Pplus_minus_U" in o: o["ratio_surge_later_over_flood_earlier"] = ratio(A["Pplus"][h] - U[h], A["W"][h] - U[h], rng)
            if "V_minus_U" in o and "Pminus_minus_U" in o: o["ratio_surge_earlier_over_flood_later"] = ratio(A["Pminus"][h] - U[h], A["V"][h] - U[h], rng)
            row[h] = o
        row["telecom_intra_mean"] = {k: float(v["telecom_intra"].mean()) for k, v in A.items() if v}
        res[s][g] = row
os.makedirs(a.out_dir, exist_ok=True); json.dump(res, open(os.path.join(a.out_dir, "week35_timing_step_v1.json"), "w"), indent=1)

f = lambda d: "n/a" if d is None else f"{d['mean']:+.0f} [{d['lo']:+.0f}, {d['hi']:+.0f}]"
fr = lambda r: "n/a" if not r or r["value"] is None else (f"{r['value']:.0%} [{r['lo']:.0%}, {r['hi']:.0%}]" if r["denominator_interval_excludes_zero"] else f"{r['value']:.0%} (denominator not different from 0)")
L = ["# Week 35: flood timing against surge timing, by evaluation step", "",
     "Arms share random draws run by run. Change = arm minus baseline, mean over runs with a 95 % bootstrap interval. Ratio = (surge clock 6 h later) / (flood 6 h earlier).",
     "Step 'campaign' = 6-h steps before the peak and looks at peak + 0/6/24/48/96/144/240/360 h; a numbered step is uniform to peak + 96 h.", ""]
for s in storms:
    for h, name in (("t360", "peak + 360 h"), ("t96", "peak + 96 h")):
        L += [f"## {s}: sites failed by {name}", "", "| Step | Runs | Baseline mean | Flood 6 h earlier | Surge 6 h later | Ratio | Flood 6 h later | Surge 6 h earlier | Runs above 3,000 (baseline) | Translated reference = baseline at 96 h and 360 h |", "|---|---|---|---|---|---|---|---|---|---|"]
        for g in ORDER:
            if g not in res[s]: continue
            r = res[s][g]; o = r[h]
            L.append(f"| {g if g == 'campaign' else g + ' h'} | {r['n']} | {o['U_mean']:.0f} | {f(o.get('W_minus_U'))} | {f(o.get('Pplus_minus_U'))} | {fr(o.get('ratio_surge_later_over_flood_earlier'))} | {f(o.get('V_minus_U'))} | {f(o.get('Pminus_minus_U'))} | {o['super_cascade_share_U']:.0%} | " + (f"{r['R_equals_U_runs']} of {r['n']} runs" if "R_equals_U_runs" in r else "not run") + " |")
        L.append("")
    L += [f"Seconds per run, baseline arm: " + ", ".join(f"{g}: {res[s][g]['sec_per_run'].get('U', float('nan')):.1f}" for g in ORDER if g in res[s]) + f". Depth source: {next(iter(res[s].values()))['depth_source']}.", "",
          "Telecom overload failures per run (cause count at the last look): " + "; ".join(f"{g}: " + ", ".join(f"{k} {v:.0f}" for k, v in res[s][g]["telecom_intra_mean"].items()) for g in ORDER if g in res[s]), ""]
open(os.path.join(a.out_dir, "RESULTS_week35_timing_step_v1.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))

if not a.no_plot:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    INK, SOFT, C1, C2, GRID = "#1E1B3A", "#6B6889", "#5B4BC4", "#A8480C", "#E4E2EE"
    fig, axes = plt.subplots(1, len(storms), figsize=(5.4 * len(storms), 4.4), squeeze=False)
    for ax, s in zip(axes[0], storms):
        gs = [g for g in ORDER if g in res[s] and "W_minus_U" in res[s][g]["t360"] and "Pplus_minus_U" in res[s][g]["t360"]]; x = np.arange(len(gs))
        for k, (key, col, lab, dx) in enumerate((("W_minus_U", C1, "Whole flood 6 h earlier", -0.08), ("Pplus_minus_U", C2, "Only the surge clock 6 h later", 0.08))):
            m = np.array([res[s][g]["t360"][key]["mean"] for g in gs]); lo = np.array([res[s][g]["t360"][key]["lo"] for g in gs]); hi = np.array([res[s][g]["t360"][key]["hi"] for g in gs])
            ax.errorbar(x + dx, m, yerr=[m - lo, hi - m], color=col, marker="o", ms=7, lw=2, capsize=4, label=lab)
        ax.axhline(0, color=SOFT, lw=1); ax.set_xticks(x); ax.set_xticklabels([g if g == "campaign" else f"{g} h" for g in gs]); ax.set_xlabel("Evaluation step", color=INK)
        ax.set_title(s, fontsize=10, loc="left", color=INK); ax.grid(True, axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True); ax.tick_params(colors=INK)
        for sp in ("top", "right"): ax.spines[sp].set_visible(False)
    axes[0][0].set_ylabel("Change in failed sites by peak + 360 h\n(mean over paired runs, 95 % interval)", color=INK)
    h_, l_ = axes[0][0].get_legend_handles_labels(); fig.legend(h_, l_, loc="lower center", ncol=2, frameon=False, fontsize=9); fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(os.path.join(a.out_dir, "week35_timing_step_v1.png"), dpi=200); plt.close(fig)
print(f"[written] {a.out_dir}")

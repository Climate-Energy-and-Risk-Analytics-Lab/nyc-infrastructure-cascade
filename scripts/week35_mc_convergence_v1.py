"""Week 35: how many simulator runs are enough? Error of an N-run estimate of each site's failure probability,
against an independent reference pool, with the surrogate's recorded error and the time each method needs.

Data: chunks written by week35_sim_chunks_v1.py. Test pool = chunks --test (default 0-4), reference pool =
chunks --ref (default 5-9); the two pools share no random draws. Horizon: failed by 96 h (the others are stored too).

Definitions (i runs over the 6,231 sites; q_i = N-run estimate; r_i = reference frequency over M runs):
  all      mean over all sites of |q_i - r_i|
  at_risk  the same mean over sites with r_i > 0.05
  share    sum_i |q_i - r_i| / sum_i r_i     (site errors added up, as a share of the expected number of failures;
           an error moved to another site scores the same wherever that site is: distance does not enter)
  worst    max_i |q_i - r_i|
  rare_rel mean over sites with 0 < r_i <= 0.02 of |q_i - r_i| / r_i ;  rare_zero = share of those sites with q_i = 0
  count    |sum_i q_i - sum_i r_i| / sum_i r_i
For each N the test pool is cut into disjoint blocks of N runs; mean, min and max over blocks are reported.
Theory line: sqrt(2/pi) * sqrt(p_i (1 - p_i) (1/N + 1/M)), averaged over the same sites, p_i from both pools
(normal approximation of a binomial; the 1/M term is the reference pool's own noise).
Surrogate: its recorded error for the storm (audit files; measured against the 1,000-run production labels, which
are chunk 0), and the N at which the simulator's mean error equals it (log-log interpolation).

  python scripts/week35_mc_convergence_v1.py --chunks /tmp/week35/conv --out-dir analysis/week35_run_count
"""
import argparse, glob, json, math, os, re, sys
import numpy as np

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--chunks", required=True); ap.add_argument("--out-dir", required=True)
ap.add_argument("--test", default="0-4"); ap.add_argument("--ref", default="5-9")
ap.add_argument("--sizes", nargs="*", type=int, default=[50, 100, 200, 500, 1000, 2000, 5000])
ap.add_argument("--gnn", nargs="*", default=["data/hpc_results_aug2026/gnn_fragility_numbers_v1/e2e_a1a_lognormal_l1_static_plain_s1.json",
                                              "data/hpc_results_aug2026/gnn_fragility_numbers_v1/e2e_a1a_lognormal_l1_static_plain_s2.json"])
ap.add_argument("--tracked-counts", default="data/hpc_results_aug2026/gnn_morestorms_numbers_v1/mix57_full_ctx_static_mask_s1.json")
ap.add_argument("--torch-sec-per-run", type=float, default=0.684, help="static, one Torch CPU core: 11.4 min per 1,000 runs (campaign logs)")
ap.add_argument("--no-plot", action="store_true")
a = ap.parse_args()
H = 3  # failed by 96 h


def span(s):
    lo, hi = (int(x) for x in s.split("-")); return list(range(lo, hi + 1))


def load(path):
    z = np.load(path, allow_pickle=False); shp = tuple(z["shape"])
    Y = np.unpackbits(z["bits"])[: int(np.prod(shp))].reshape(shp)
    return Y, z["seeds_per_run"], float(z["seconds"]), str(z["git_head"]), str(z["engine"])


def metrics(q, r, risk, rare):
    d = np.abs(q - r); o = {"all": d.mean(), "share": d.sum() / r.sum(), "worst": d.max(), "count": abs(q.sum() - r.sum()) / r.sum()}
    o["at_risk"] = d[risk].mean() if risk.any() else float("nan")
    o["rare_rel"] = (d[rare] / r[rare]).mean() if rare.any() else float("nan")
    o["rare_zero"] = (q[rare] == 0).mean() if rare.any() else float("nan")
    return o


def crossing(ns, ys, target):
    """N at which the curve ys(ns) (decreasing) equals target, by log-log interpolation."""
    if not np.isfinite(target): return None
    if target >= ys[0]: return f"< {ns[0]}"
    if target <= ys[-1]: return f"> {ns[-1]}"
    for (n0, y0), (n1, y1) in zip(zip(ns, ys), zip(ns[1:], ys[1:])):
        if y0 >= target >= y1 and y0 > y1:
            return float(math.exp(math.log(n0) + (math.log(y0) - math.log(target)) / (math.log(y0) - math.log(y1)) * (math.log(n1) - math.log(n0))))
    return None


storms = sorted({re.sub(r"_c\d+\.npz$", "", os.path.basename(p)) for p in glob.glob(os.path.join(a.chunks, "*_c*.npz"))})
if not storms: sys.exit(f"STOP: no chunk files in {a.chunks}")
gnn = [json.load(open(p)) for p in a.gnn if os.path.exists(p)]
tracked = json.load(open(a.tracked_counts))["test_per_scenario"] if os.path.exists(a.tracked_counts) else {}
os.makedirs(a.out_dir, exist_ok=True); out = {"horizon_h": 96, "test_chunks": a.test, "ref_chunks": a.ref, "sizes": a.sizes, "storms": {}}
print(f"storms: {storms}; surrogate files: {len(gnn)}; tracked counts: {'yes' if tracked else 'no'}")

for s in storms:
    A, B, secs, runs, heads = [], [], 0.0, 0, set()
    for k in span(a.test) + span(a.ref):
        p = os.path.join(a.chunks, f"{s}_c{k}.npz")
        if not os.path.exists(p): sys.exit(f"STOP: missing chunk {p}")
        Y, seeds, sec, head, eng = load(p); heads.add((head, eng)); secs += sec; runs += Y.shape[0]
        (A if k in span(a.test) else B).append(Y[:, :, H])
        if k == 0:
            ident = None
            if s in tracked:
                true = np.array(tracked[s]["model"]["per_run_non_seed_counts"]["true"]); mine = Y.sum(1) - seeds[:, None]
                n = min(len(true), len(mine)); ident = {"runs_compared": int(n), "runs_identical": int((true[:n] == mine[:n]).all(1).sum())}
    A = np.concatenate(A).astype(np.float32); B = np.concatenate(B).astype(np.float32); M = B.shape[0]; nsite = A.shape[1]
    r = B.mean(0).astype(np.float64); pall = np.concatenate([A, B]).mean(0).astype(np.float64)
    risk = r > 0.05; rare = (r > 0) & (r <= 0.02); var = pall * (1 - pall)
    rec = {"runs_test": int(A.shape[0]), "runs_ref": int(M), "sites": int(nsite), "expected_failures_ref": float(r.sum()), "sites_at_risk": int(risk.sum()), "sites_rare": int(rare.sum()),
           "sites_never_failed_in_either_pool": int((pall == 0).sum()), "sec_per_run_here": secs / runs, "identity_chunk0_vs_tracked": ident, "git_head_engine": sorted(heads), "by_n": {}}
    for N in a.sizes:
        R = A.shape[0] // N
        if R < 1: continue
        blocks = A[: R * N].reshape(R, N, nsite).mean(1).astype(np.float64); m = [metrics(q, r, risk, rare) for q in blocks]
        row = {"blocks": R}
        for k in m[0]:
            v = np.array([x[k] for x in m]); row[k] = {"mean": float(np.nanmean(v)), "min": float(np.nanmin(v)), "max": float(np.nanmax(v))}
        sd = np.sqrt(var * (1.0 / N + 1.0 / M)) * math.sqrt(2 / math.pi)
        row["theory"] = {"all": float(sd.mean()), "at_risk": float(sd[risk].mean()) if risk.any() else None, "share": float(sd.sum() / r.sum())}
        row["minutes_here"] = N * rec["sec_per_run_here"] / 60; row["minutes_torch_core"] = N * a.torch_sec_per_run / 60
        rec["by_n"][str(N)] = row
    ns = [int(n) for n in rec["by_n"]]
    if gnn and all(s in g["test_per_scenario"] for g in gnn):
        g = [x["test_per_scenario"][s]["model"] for x in gnn]; tc = float(np.mean([x["true_count_per_t"][H] for x in g]))
        ge = {"all": float(np.mean([x["mae_all_per_t"][H] for x in g])), "at_risk": float(np.mean([x["mae_pos_per_t"][H] for x in g]))}
        ge["share"] = ge["all"] * nsite / tc
        rec["surrogate"] = {"error": ge, "ms_per_pass": float(np.mean([x.get("speed_ms_per_pass", float("nan")) for x in gnn])), "measured_against": "1,000-run production labels (chunk 0)",
                            "equal_error_runs": {k: crossing(ns, [rec["by_n"][str(n)][k]["mean"] for n in ns], ge[k]) for k in ge}}
        for k, v in rec["surrogate"]["equal_error_runs"].items():
            rec["surrogate"].setdefault("equal_error_minutes_torch_core", {})[k] = v * a.torch_sec_per_run / 60 if isinstance(v, float) else v
    out["storms"][s] = rec
    print(f"\n== {s}: test {A.shape[0]} runs, reference {M} runs; expected failures {r.sum():.0f}; at-risk sites {risk.sum()}, rare sites {rare.sum()}; {rec['sec_per_run_here']:.2f} s per run here; chunk 0 vs tracked {ident}")
    print(f"{'N':>6} {'blocks':>6} | {'all sites':>10} {'theory':>8} | {'at-risk':>8} {'theory':>8} {'min':>7} {'max':>7} | {'share':>7} | {'worst':>6} | {'rare rel':>8} {'rare=0':>7} | {'count':>7} | {'min here':>8}")
    for n in ns:
        b = rec["by_n"][str(n)]
        print(f"{n:>6} {b['blocks']:>6} | {b['all']['mean']:>10.5f} {b['theory']['all']:>8.5f} | {b['at_risk']['mean']:>8.4f} {b['theory']['at_risk']:>8.4f} {b['at_risk']['min']:>7.4f} {b['at_risk']['max']:>7.4f} | {b['share']['mean']:>7.2%} | {b['worst']['mean']:>6.3f} | {b['rare_rel']['mean']:>8.2f} {b['rare_zero']['mean']:>7.1%} | {b['count']['mean']:>7.2%} | {b['minutes_here']:>8.1f}")
    if "surrogate" in rec:
        g = rec["surrogate"]; print(f"  surrogate ({g['ms_per_pass']:.1f} ms per pass): all {g['error']['all']:.5f}, at-risk {g['error']['at_risk']:.4f}, share {g['error']['share']:.2%}; simulator runs for equal error: {g['equal_error_runs']}")

# run counts from theory alone (independent runs, binomial): absolute and relative targets, one site and all sites at once
z1 = 1.959964; nsites = 6231
try:
    from statistics import NormalDist
    zall = NormalDist().inv_cdf(1 - 0.025 / nsites)
except Exception: zall = 4.50
th = {"z_one_site_95": z1, "z_all_sites_95_bonferroni": zall, "absolute": {}, "relative": {}}
for p in (0.5, 0.1, 0.01, 0.001):
    th["absolute"][str(p)] = {f"+-{e}": {"one_site": math.ceil(p * (1 - p) * (z1 / e) ** 2), "all_sites": math.ceil(p * (1 - p) * (zall / e) ** 2)} for e in (0.05, 0.02, 0.01)}
    th["relative"][str(p)] = {f"+-{int(d * 100)}%": {"one_site": math.ceil((1 - p) / p * (z1 / d) ** 2), "all_sites": math.ceil((1 - p) / p * (zall / d) ** 2)} for d in (0.5, 0.2, 0.1)}
out["theory_run_counts"] = th
json.dump(out, open(os.path.join(a.out_dir, "week35_run_count_v1.json"), "w"), indent=1)

L = ["# Week 35: how many simulator runs are enough?", "", f"Failed by 96 h. Test pool chunks {a.test}, reference pool chunks {a.ref} (independent draws). Metric definitions: see the script header.", ""]
L += ["## Runs needed in theory (independent runs; 95 % interval half-width)", "", "| Site failure probability | +-5 points | +-2 points | +-1 point | within 50 % of p | within 20 % of p | within 10 % of p |", "|---|---|---|---|---|---|---|"]
for p in th["absolute"]:
    ab, re_ = th["absolute"][p], th["relative"][p]
    L.append(f"| {float(p):.1%} | " + " | ".join(f"{ab[k]['one_site']:,}" for k in ab) + " | " + " | ".join(f"{re_[k]['one_site']:,}" for k in re_) + " |")
L += ["", f"For all {nsites:,} sites at once (Bonferroni) the multiplier on the run count is ({zall:.2f} / {z1:.2f})^2 = {(zall / z1) ** 2:.1f}.", ""]
for s, rec in out["storms"].items():
    L += [f"## {s}", "", f"Expected failures {rec['expected_failures_ref']:.0f}; {rec['sites_at_risk']} sites with reference frequency above 5 %, {rec['sites_rare']} rare sites (0 to 2 %). {rec['sec_per_run_here']:.2f} s per run on this machine. Chunk 0 against the tracked per-run counts: {rec['identity_chunk0_vs_tracked']}.", "",
          "| Runs N | Blocks | Mean error, all sites (points) | Mean error, at-risk sites (points) | min to max over blocks | Theory, at-risk | Site errors added up / failures | Worst site (points) | Rare sites: relative error | Rare sites estimated as 0 | Minutes, this machine | Minutes, one Torch core |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for n, b in rec["by_n"].items():
        L.append(f"| {int(n):,} | {b['blocks']} | {100 * b['all']['mean']:.2f} | {100 * b['at_risk']['mean']:.2f} | {100 * b['at_risk']['min']:.2f} to {100 * b['at_risk']['max']:.2f} | {100 * b['theory']['at_risk']:.2f} | {b['share']['mean']:.1%} | {100 * b['worst']['mean']:.1f} | {b['rare_rel']['mean']:.2f} | {b['rare_zero']['mean']:.0%} | {b['minutes_here']:.1f} | {b['minutes_torch_core']:.1f} |")
    if "surrogate" in rec:
        g = rec["surrogate"]; eq = g["equal_error_runs"]; em = g["equal_error_minutes_torch_core"]
        f = lambda v: f"{v:,.0f}" if isinstance(v, float) else str(v)
        fm = lambda v: f"{v:.1f} min" if isinstance(v, float) else "n/a"
        L += ["", f"Surrogate, one pass of {g['ms_per_pass']:.1f} ms (error measured against the 1,000-run production labels):", "",
              "| Metric | Surrogate error | Simulator runs for the same error | Simulator time, one Torch core |", "|---|---|---|---|",
              f"| Mean error, all sites | {100 * g['error']['all']:.2f} points | {f(eq['all'])} | {fm(em['all'])} |", f"| Mean error, at-risk sites | {100 * g['error']['at_risk']:.2f} points | {f(eq['at_risk'])} | {fm(em['at_risk'])} |",
              f"| Site errors added up / failures | {g['error']['share']:.1%} | {f(eq['share'])} | {fm(em['share'])} |"]
    L.append("")
open(os.path.join(a.out_dir, "RESULTS_week35_run_count_v1.md"), "w").write("\n".join(L) + "\n")

if not a.no_plot:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    INK, SOFT, SIM, SUR, GRID = "#1E1B3A", "#6B6889", "#5B4BC4", "#A8480C", "#E4E2EE"
    names = list(out["storms"]); fig, axes = plt.subplots(1, len(names), figsize=(5.6 * len(names), 4.6), sharey=True, squeeze=False)
    for ax, s in zip(axes[0], names):
        rec = out["storms"][s]; ns = [int(n) for n in rec["by_n"]]; b = [rec["by_n"][str(n)] for n in ns]
        y = [100 * x["at_risk"]["mean"] for x in b]; lo = [100 * x["at_risk"]["min"] for x in b]; hi = [100 * x["at_risk"]["max"] for x in b]
        ax.fill_between(ns, lo, hi, color=SIM, alpha=0.15, linewidth=0); ax.plot(ns, y, color=SIM, lw=2, marker="o", ms=6, label="Simulator, N runs (mean; band = min to max over blocks)")
        ax.plot(ns, [100 * x["theory"]["at_risk"] for x in b], color=SOFT, lw=1.5, ls="--", label="Binomial theory")
        if "surrogate" in rec:
            ge = 100 * rec["surrogate"]["error"]["at_risk"]; ax.axhline(ge, color=SUR, lw=2, label="Surrogate, one pass"); eq = rec["surrogate"]["equal_error_runs"]["at_risk"]
            ax.annotate(f"surrogate {ge:.1f} points" + (f" = simulator at about {eq:,.0f} runs" if isinstance(eq, float) else f" (simulator: {eq} runs)"), xy=(ns[0], ge), xytext=(0, -5), textcoords="offset points", ha="left", va="top", fontsize=9, color=INK)
        ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xticks(ns); ax.set_xticklabels([f"{n:,}" for n in ns], rotation=0, fontsize=8); ax.minorticks_off()
        ax.set_title(s, fontsize=10, color=INK, loc="left"); ax.set_xlabel("Simulator runs N", color=INK); ax.grid(True, which="major", color=GRID, lw=0.8); ax.set_axisbelow(True)
        for sp in ("top", "right"): ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"): ax.spines[sp].set_color(SOFT)
        ax.tick_params(colors=INK)
    axes[0][0].set_ylabel("Mean absolute error at at-risk sites\n(percentage points, failed by 96 h)", color=INK)
    from matplotlib.ticker import FuncFormatter
    lo_, hi_ = axes[0][0].get_ylim(); axes[0][0].set_yticks([v for v in (0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50) if lo_ <= v <= hi_])
    axes[0][0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    h, l = axes[0][0].get_legend_handles_labels(); nc = 3 if len(names) >= 3 else 1
    fig.legend(h, l, loc="lower center", ncol=nc, frameon=False, fontsize=9); fig.tight_layout(rect=(0, 0.07 if nc == 3 else 0.2, 1, 1))
    fig.savefig(os.path.join(a.out_dir, "week35_run_count_at_risk_v1.png"), dpi=200); plt.close(fig)
print(f"\n[written] {a.out_dir}: week35_run_count_v1.json, RESULTS_week35_run_count_v1.md" + ("" if a.no_plot else ", week35_run_count_at_risk_v1.png"))

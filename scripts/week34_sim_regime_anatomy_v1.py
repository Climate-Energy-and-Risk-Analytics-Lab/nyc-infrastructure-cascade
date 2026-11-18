"""Week 34 audit: what separates the low and the high outcome regime of one storm (static mode, as committed engine).

For each run: non-seed failures at 96 h, failures by cause, and the seed set. The runs are split at the largest
empty interval of the 96-h counts (or at --split). Reported: failures by cause in each regime; the seed sites whose
flooding best separates the regimes; and, for the best separator, the dependency chain it starts.

Usage: python scripts/week34_sim_regime_anatomy_v1.py --repo . --storm syn2_t580w24_wl2p439 --runs 200 --out <json>
"""
import argparse, os, sys, time, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import week34_audit_common_v1 as C

ap = argparse.ArgumentParser()
ap.add_argument("--repo", default="."); ap.add_argument("--storm", required=True); ap.add_argument("--runs", type=int, default=200)
ap.add_argument("--split", type=float, default=None); ap.add_argument("--out", default="")
a = ap.parse_args(); C.setup(a.repo)
w = C.load_world(a.storm); E = C.engines(w.cj); runs = []; t0 = time.time()
for r, u, Gs in C.draws(w, a.runs):
    seeds = C.seeds_from(w, u, w.p_ref)
    _, ft, cause = E["cause"](Gs, seeds, w.ctx, time_steps=C.GRID)
    runs.append((sum(1 for t in ft.values() if t <= 96) - len(seeds), seeds, collections.Counter(cause[n] for n, t in ft.items() if t <= 96)))
    if (r + 1) % 25 == 0 or r + 1 == a.runs: print(f"[anatomy] {a.storm} run {r + 1}/{a.runs}  {time.time() - t0:.0f}s", flush=True)
tot = np.array([x[0] for x in runs], float); g = C.two_groups(tot)
split = a.split if a.split is not None else (0.5 * (g["gap_from"] + g["gap_to"]) if g.get("gap_share", 0) > 0 else float(np.median(tot)))
hi = tot > split
print(f"\n== {a.storm}: {a.runs} runs; non-seed failures at 96 h; two-group check: {g}")
print(f"split at {split:.0f}: low regime {int((~hi).sum())} runs (mean {tot[~hi].mean() if (~hi).any() else float('nan'):.0f}), high regime {int(hi.sum())} runs (mean {tot[hi].mean() if hi.any() else float('nan'):.0f})")
res = {"script": "week34_sim_regime_anatomy_v1", "storm": a.storm, "runs": a.runs, "git_head": C.git_head(), "two_groups": g, "split": split,
       "n_low": int((~hi).sum()), "n_high": int(hi.sum()), "nonseed96_per_run": tot}
if hi.any() and (~hi).any():
    causes = sorted({k for x in runs for k in x[2]}, key=lambda k: -np.mean([x[2][k] for x, h in zip(runs, hi) if h]))
    print(f"  {'cause of failure by 96 h':30s} {'low regime':>11s} {'high regime':>12s}")
    res["cause_by_regime"] = {}
    for k in causes:
        lo = float(np.mean([x[2][k] for x, h in zip(runs, hi) if not h])); hh = float(np.mean([x[2][k] for x, h in zip(runs, hi) if h]))
        res["cause_by_regime"][k] = {"low": lo, "high": hh}; print(f"  {k:30s} {lo:11.1f} {hh:12.1f}")
    sep = []
    for i in sorted({s for x in runs for s in x[1]}):
        m = np.array([i in x[1] for x in runs])
        if 2 <= m.sum() <= a.runs - 2:
            sep.append((abs(hi[m].mean() - hi[~m].mean()), i, int(m.sum()), float(hi[m].mean()), float(hi[~m].mean())))
    sep.sort(reverse=True)
    print("  seed sites that best separate the regimes: site, system, depth m, P(seed), runs flooded, P(high | flooded), P(high | not flooded)")
    res["separators"] = []
    for d, i, k, p1, p0 in sep[:8]:
        j = w.ids.index(i)
        res["separators"].append({"node_id": i, "name": w.name_of[i], "system": w.type_of[i], "depth_m": float(w.depth[j]), "p_seed": float(w.p_ref[j]), "runs_flooded": k, "p_high_if_flooded": p1, "p_high_if_not": p0})
        print(f"    {i:28s} {w.name_of[i][:26]:26s} {w.type_of[i]:8s} {w.depth[j]:5.2f} {w.p_ref[j]:5.2f} {k:5d}   {p1:.2f}   {p0:.2f}")
    if sep:
        node, chain = sep[0][1], []
        print(f"  dependency chain from the best separator ({node}):")
        frontier, seen = [node], {node}
        for depth_ in range(3):
            nxt = []
            for n0 in frontier:
                c = collections.Counter((d.get("edge_type"), w.type_of.get(v, "?")) for _, v, d in w.G.out_edges(n0, data=True))
                big = [(et, ty, k) for (et, ty), k in c.most_common(4)]
                chain.append({"from": n0, "name": w.name_of.get(n0, n0), "system": w.type_of.get(n0, "?"), "feeds": big})
                print(f"    {'  ' * depth_}{w.name_of.get(n0, n0)[:40]} [{w.type_of.get(n0, '?')}] feeds {big}")
                cand = [v for _, v, d in w.G.out_edges(n0, data=True)
                        if v not in seen and d.get("edge_type") in ("scada_monitoring", "power_dependency") and w.type_of.get(v) in ("power", "fuel")]
                for v in sorted(cand, key=lambda v: -w.G.out_degree(v))[:2]:      # follow the largest fan-outs (terminals first)
                    seen.add(v); nxt.append(v)
            frontier = nxt
        res["chain"] = chain
C.dump(a.out, res)

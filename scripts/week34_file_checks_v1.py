"""Week 34 audit, checks read from tracked result files (no simulation).

F1  Run-index coupling between storms: correlation of the simulator's per-run 96-h non-seed counts between held-out
    storms, by run index, against the same after shuffling run order (independent draws would give ~0).
F2  Direct-model score files: on how many of the 12 GISSR test storms the nearest-storm lookup scores at or below
    the split-half benchmark, and whether the model ever does; mean test loss per start.
F3  Two-group check of the simulator's per-run 96-h non-seed counts for each held-out storm (static and arrival labels).

Usage: python scripts/week34_file_checks_v1.py --repo . --out <json>
"""
import argparse, os, sys, json, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import week34_audit_common_v1 as C

ap = argparse.ArgumentParser(); ap.add_argument("--repo", default="."); ap.add_argument("--out", default="")
a = ap.parse_args(); C.setup(a.repo); res = {"git_head": C.git_head()}
M = "data/hpc_results_aug2026/gnn_morestorms_numbers_v1/"; D = "data/hpc_results_aug2026/gnn_direct_numbers_v1/"

def per_run(path, h=3):
    d = json.load(open(path))["test_per_scenario"]; out = {}
    for name, r in d.items():
        k = r["model"]["per_run_non_seed_counts"]; key = [x for x in k if "true" in x or "sim" in x][0]
        x = np.array(k[key], float); x = x.T if x.shape[0] == 4 else x; out[name] = x[:, h]
    return out

f1 = M + "mix57_full_ctx_static_mask_s1.json"
if not os.path.exists(f1): raise SystemExit(f"STOP: {f1} not found (the Week 29-30 score files are force-added on feat/direct-model)")
X = per_run(f1); names = [n for n in X if X[n].std() > 0]; A = np.array([X[n] for n in names]); Cm = np.corrcoef(A); iu = np.triu_indices(len(names), 1)
rng = np.random.default_rng(0); sh = np.array([np.abs(np.corrcoef(np.array([rng.permutation(r) for r in A]))[iu]) for _ in range(200)])
pairs = sorted(((Cm[i, j], names[i], names[j]) for i, j in zip(*iu)), reverse=True)[:5]
print(f"F1  per-run 96-h counts, correlation by run index over {len(names)} held-out storms: median {np.median(Cm[iu]):.3f}, max {Cm[iu].max():.3f}; "
      f"after shuffling run order the 99th percentile of |r| is {np.quantile(sh, 0.99):.3f}")
for r, n1, n2 in pairs: print(f"      r = {r:.3f}  {n1}  vs  {n2}")
res["F1"] = {"median_r": float(np.median(Cm[iu])), "max_r": float(Cm[iu].max()), "shuffled_abs_r_p99": float(np.quantile(sh, 0.99)), "top_pairs": [(float(r), n1, n2) for r, n1, n2 in pairs]}

print("F2  direct model (50 training storms): lookup vs split-half, by cell"); res["F2"] = {}
for cell in ("static_plain", "static_timing", "arrival_plain", "arrival_timing"):
    means = []
    for s in (1, 2):
        d = json.load(open(f"{D}direct_{cell}_n50_s{s}.json"))["test_per_scenario"]; means.append(float(np.mean([d[k]["model"]["soft_bce"] for k in d])))
    d = json.load(open(f"{D}direct_{cell}_n50_s1.json"))["test_per_scenario"]; g = [k for k in d if k != "geoclaw_2050"]
    below = [k for k in g if d[k]["b1_lookup"]["soft_bce"] <= d[k]["floor_split_half"]["soft_bce"]]
    mbelow = [k for k in d if d[k]["model"]["soft_bce"] <= d[k]["floor_split_half"]["soft_bce"]]
    lead = {k: d[k]["model"]["soft_bce"] - d[k]["b1_lookup"]["soft_bce"] for k in g}
    res["F2"][cell] = {"mean_loss_start1": means[0], "mean_loss_start2": means[1], "lookup_at_or_below_split_half": below, "model_at_or_below_split_half": mbelow, "lookup_lead_over_model": lead,
                       "lookup_chosen": {k: d[k]["b1_lookup"].get("chosen") for k in g}}
    print(f"    {cell:15s} model mean loss {means[0]:.4f} / {means[1]:.4f} | lookup at or below split-half on {len(below)}/12 GISSR storms | model at or below split-half on {len(mbelow)}/13")

print("F3  two-group check of per-run 96-h non-seed counts (simulator, 1,000 runs per storm)"); res["F3"] = {}
for label, f in (("static", "mix57_full_ctx_static_mask_s1.json"), ("arrival", "mix57_full_ctx_dynamic_timing_s1.json")):
    X = per_run(M + f); res["F3"][label] = {}
    print(f"    {label} labels: storm, mean, separated, gap, low (mean, share), high (mean, share), dip p")
    for n in sorted(X, key=lambda n: X[n].mean()):
        g = C.two_groups(X[n]); res["F3"][label][n] = dict(g, mean=float(X[n].mean()), histogram=np.histogram(X[n], bins=16)[0], bin_edges=np.histogram(X[n], bins=16)[1])
        if g.get("gap_share", 0) > 0:
            print(f"      {n[:26]:26s} {X[n].mean():7.0f}  {str(g['separated']):5s} {g['gap_from']:6.0f}..{g['gap_to']:<6.0f} ({g['low_mean']:6.0f}, {g['low_share']:4.0%})  ({g['high_mean']:6.0f}, {g['high_share']:4.0%})" + (f"  {g['dip_p']:.3f}" if g.get('dip_p') is not None else "  n/a"))
C.dump(a.out, res)

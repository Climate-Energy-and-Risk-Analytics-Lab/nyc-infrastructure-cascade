#!/usr/bin/env python3
"""
scripts/week36_jesse3_surrogate_audit_v1.py - scores one end-to-end surrogate checkpoint against the targets made with
Jesse's power layer. It runs scripts/week33_fragility_audit_v1.py unchanged (same model build, same gates, same E1-E5
numbers) and adds two things:

  1. every score block also reports the error where his layer acts:
       mae_type_<system>_per_t          [K]  mean |p - share| over the sites of that system
       mae_joined_power_per_t           [K]  over the 121 power nodes joined to his nodes
       mae_not_joined_per_t             [K]  over the other 6,110 sites
       joined_power_pred_count_per_t    [K]  expected number of joined nodes failed by each horizon, model
       joined_power_true_count_per_t    [K]  the same from the simulator's shares
  2. --expect says which gates must hold:
       all     a checkpoint trained on these targets: every gate of the Week 33 audit must pass
       cross   a checkpoint trained on the PREVIOUS labels (the poster surrogate), scored here against the new ones:
               its saved validation loss is against other targets, so G2 must fail and must be the only failure

    python scripts/week36_jesse3_surrogate_audit_v1.py --expect all|cross --ckpt <dir>/best.pt \
        --cache <jesse3 targets of the label mode> --arm a1a_lognormal_l1 --out <json> [--device cuda]

Environment: as the Week 33 audit for the checkpoint's cell. Prints "SURROGATE AUDIT OK (...)" or exits 1.
"""
import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
os.chdir(REPO)
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src" / "simulation"))

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--expect", required=True, choices=["all", "cross"])
ap.add_argument("--ckpt", required=True); ap.add_argument("--cache", required=True)
ap.add_argument("--arm", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--device", default="cpu")
ap.add_argument("--batch", default="tanmay_v1")
a = ap.parse_args()

import week33_fragility_audit_v1 as A              # noqa: E402  (imports src.gnn.data with the environment as set)
from src.gnn import data as D                      # noqa: E402
import intra_power as ip                           # noqa: E402

base = D.load_base_graph(); nts = list(base.node_types)
sizes = [base[nt].num_nodes for nt in nts]; N = sum(sizes); offs = np.concatenate([[0], np.cumsum(sizes)])
all_ids = [nid for nt in nts for nid in base[nt].node_ids]; pos = {nid: k for k, nid in enumerate(all_ids)}
lib = ip.load_power_library("data/external/jesse_power_3snap", library="three_snapshot", batch=a.batch)
join = ip.build_power_join("data/graph_v1_frozen/nyc_infra_nodes_all_flood.geojson", lib)
if N != 6231 or len(join) != 121 or not set(join) <= set(pos):
    sys.exit(f"STOP: graph has {N} sites, join has {len(join)} nodes; expected 6231 and 121 on the graph")
joined = np.zeros(N, bool); joined[[pos[n] for n in join]] = True
p0 = offs[nts.index("power")]
if not joined[p0:p0 + sizes[nts.index("power")]].sum() == 121:
    sys.exit("STOP: joined nodes are not all power nodes of the surrogate's graph")

_score = A.score


def score_with_power(p, pi):
    out = _score(p, pi)
    if p.shape[0] == N:
        err = np.abs(p - pi)
        for i, nt in enumerate(nts):                # plain lists only: the Week 33 audit averages every list of the two floor blocks
            out[f"mae_type_{nt}_per_t"] = err[offs[i]:offs[i + 1]].mean(axis=0).tolist()
        out["mae_joined_power_per_t"] = err[joined].mean(axis=0).tolist()
        out["mae_not_joined_per_t"] = err[~joined].mean(axis=0).tolist()
        out["joined_power_pred_count_per_t"] = p[joined].sum(axis=0).tolist()
        out["joined_power_true_count_per_t"] = pi[joined].sum(axis=0).tolist()
    return out


A.score = score_with_power
out_fp = Path(a.out)
if out_fp.exists():
    out_fp.unlink()                                 # a stale file must not be read as this run's result
sys.argv = ["week33_fragility_audit_v1.py", "--ckpt", a.ckpt, "--cache", a.cache, "--arm", a.arm, "--out", a.out, "--device", a.device]
code = 0
try:
    A.main()
except SystemExit as e:
    code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
if not out_fp.exists():
    print(f"SURROGATE AUDIT FAILED: the Week 33 audit wrote no result (exit {code})"); sys.exit(1)
r = json.load(open(out_fp))
fails = sorted(r.get("failures", []))
want = [] if a.expect == "all" else ["G2_val_loss_reproduced"]
ok = fails == want and (code == 0) == (a.expect == "all")
r["week36"] = {"script": "week36_jesse3_surrogate_audit_v1", "expect": a.expect, "cache": a.cache, "batch": a.batch,
               "gate_failures": fails, "gate_failures_expected": want, "pass": bool(ok), "n_joined": int(joined.sum())}
with open(out_fp, "w") as fh:
    json.dump(r, fh, default=float)
t = r["test_per_scenario"]
m96 = float(np.mean([t[s]["model"]["mae_all_per_t"][-1] for s in t])) * 100
j96 = float(np.mean([t[s]["model"]["mae_joined_power_per_t"][-1] for s in t])) * 100
fl96 = float(np.mean([t[s]["floor_split_half"]["mae_all_per_t"][-1] for s in t])) * 100
print(f"13-storm mean error at 96 h: all sites {m96:.3f} points, joined power nodes {j96:.3f} points; two halves of the simulator {fl96:.3f} points")
if a.expect == "cross":
    print(f"cross-score: the checkpoint was trained on the previous labels; gates failed {fails}, expected exactly {want}")
if ok:
    print(f"SURROGATE AUDIT OK ({a.expect}): {r['identity']['cell']} seed {r['identity']['torch_seed']} -> {a.out}")
else:
    print(f"SURROGATE AUDIT FAILED ({a.expect}): gates failed {fails}, expected {want}, audit exit code {code}"); sys.exit(1)

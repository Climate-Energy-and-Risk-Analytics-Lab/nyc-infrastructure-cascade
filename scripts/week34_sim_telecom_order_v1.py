"""Week 34 audit: does the telecom rule's result depend on the order in which sites are visited, at the
production settings?

For real dead sets (telecom sites killed by flood or by a dependency link at each look of real runs) the closure
is evaluated with the site list sorted, reversed and in four random orders, memo cleared each time.

Usage: python scripts/week34_sim_telecom_order_v1.py --repo . --storm syn_ts_880_9_2p6632 --runs 8 --out <json>
"""
import argparse, os, sys, random, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import week34_audit_common_v1 as C

ap = argparse.ArgumentParser(); ap.add_argument("--repo", default="."); ap.add_argument("--storm", required=True)
ap.add_argument("--runs", type=int, default=8); ap.add_argument("--out", default="")
a = ap.parse_args(); C.setup(a.repo)
from intra_telecom import telecom_closure
w = C.load_world(a.storm); E = C.engines(w.cj); tel = w.ctx["telecom"]
print(f"[telecom-order] settings: rho={tel.get('rho')}, crash_factor={tel.get('crash_factor')}, surge_peak={tel.get('surge_peak')}, spill hops={tel.get('max_spill_hops')}")
base = sorted(tel["nodes"]); rnd = random.Random(0); n_cases = n_diff = worst = 0; added = []; t0 = time.time()
for r, u, Gs in C.draws(w, a.runs):
    _, ft, cause = E["cause"](Gs, C.seeds_from(w, u, w.p_ref), w.ctx, time_steps=C.GRID)
    for look in (6, 24, 48, 96):
        dead = frozenset(n for n, t in ft.items() if t <= look and n in tel["nodes"] and cause[n] != "intra_telecom")
        outs = []
        for order in [base, base[::-1]] + [rnd.sample(base, len(base)) for _ in range(4)]:
            e = dict(tel); e["nodes"] = order; e["memo"] = {}; e["unserved_log"] = {}
            outs.append(telecom_closure(e, dead, float(look)))
        n_cases += 1; added.append(len(outs[0]) - len(dead))
        if any(o != outs[0] for o in outs):
            n_diff += 1; worst = max(worst, max(len(o) for o in outs) - min(len(o) for o in outs))
    print(f"[telecom-order] {a.storm} run {r + 1}/{a.runs}  {time.time() - t0:.0f}s", flush=True)
print(f"\n== {a.storm}: {n_cases} dead sets x 6 visiting orders; closure result differs between orders in {n_diff}; "
      f"largest spread in crashed sites {worst}; crashes added per closure: median {int(np.median(added))}, max {max(added)}")
C.dump(a.out, {"script": "week34_sim_telecom_order_v1", "storm": a.storm, "runs": a.runs, "git_head": C.git_head(), "dead_sets": n_cases, "orders": 6,
               "differs": n_diff, "largest_spread": worst, "crashes_added_median": float(np.median(added)), "crashes_added_max": int(max(added)),
               "settings": {k: tel.get(k) for k in ("rho", "crash_factor", "surge_peak", "surge_tau_h", "max_spill_hops")}})

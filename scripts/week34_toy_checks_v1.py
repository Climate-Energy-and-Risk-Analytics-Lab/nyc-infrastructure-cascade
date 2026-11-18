"""Week 34 audit, toy checks (seconds, no flood data).

T1  Four-site chain A -> B -> C -> D, 2-h buffers, A flooded at hour 0. Continuous time: B=2, C=4, D=6.
    Shows how the committed engine stamps dependency failures on different grids.
T2  Converging paths. 'naive' = stamp min(source + buffer) over the sources failed so far; 'exact' = earliest-time
    relaxation to convergence. Two parameter sets: (20, 13, 1, 1) on the production grid, (10, 1, 1, 1) on [0, 24].
T3  Split-half benchmark against a perfect model, for 1,000-run frequency targets (independent Bernoulli cells).

Usage: python scripts/week34_toy_checks_v1.py --repo . [--out analysis/audit_week34/toy_checks_v1.json]
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import week34_audit_common_v1 as C

ap = argparse.ArgumentParser(); ap.add_argument("--repo", default="."); ap.add_argument("--out", default="")
a = ap.parse_args(); C.setup(a.repo)
import networkx as nx
import cascade_joint as cj
E = C.engines(cj); res = {"git_head": C.git_head(), "engine_source_sha": E["source_sha"]}

def graph(order, edges):
    G = nx.DiGraph()
    for n in order: G.add_node(n, infra_type="power")
    for u, v, b in edges: G.add_edge(u, v, edge_type="power_dependency", buffer_hours=float(b))
    return G

print("T1  chain A->B->C->D, 2-h buffers (continuous time: B=2, C=4, D=6)")
chain = [("A", "B", 2), ("B", "C", 2), ("C", "D", 2)]; res["T1"] = {}
for grid in ([0, 6, 24, 48, 96], [0, 3, 6, 24, 48, 96], [0, 1, 2, 3, 4, 5, 6, 24, 48, 96]):
    row = {}
    for k in ("grid", "exact"):
        ft = E[k](graph("ABCD", chain), {"A"}, {}, time_steps=grid)[1]
        row[k] = {n: ft.get(n) for n in "BCD"}
    res["T1"][str(grid)] = row
    print(f"    looks {str(grid):34s} committed {row['grid']}   exact {row['exact']}")

print("T2  converging paths A->B, A->C, C->B, B->D")
res["T2"] = {}
for label, bufs, grid, truth in (("20/13/1/1 on the production grid", (20, 13, 1, 1), [0, 6, 24, 48, 96], {"C": 13, "B": 14, "D": 15}),
                                  ("10/1/1/1 on looks [0, 24]", (10, 1, 1, 1), [0, 24], {"C": 1, "B": 2, "D": 3})):
    edges = [("A", "B", bufs[0]), ("A", "C", bufs[1]), ("C", "B", bufs[2]), ("B", "D", bufs[3])]
    print(f"    {label}; true {truth}")
    res["T2"][label] = {}
    for order in ("ABCD", "ACBD"):
        row = {k: {n: E[k](graph(order, edges), {"A"}, {}, time_steps=grid)[1].get(n) for n in "BCD"} for k in ("naive", "exact")}
        res["T2"][label][order] = row
        print(f"      node order {order}: naive {row['naive']}   exact {row['exact']}")

print("T3  split-half benchmark vs a perfect model (n = 1,000 runs per cell, clip 1e-7)")
rng = np.random.default_rng(0)
def sbce(p, t, eps=1e-7):
    p = np.clip(p, eps, 1 - eps); return -(t * np.log(p) + (1 - t) * np.log(1 - p))
def H(t):
    o = np.zeros_like(t); m = (t > 0) & (t < 1); o[m] = -(t[m] * np.log(t[m]) + (1 - t[m]) * np.log(1 - t[m])); return o
res["T3"] = {}
for name, pi in (("probabilities uniform on 0.05-0.95", rng.uniform(0.05, 0.95, 400_000)),
                 ("rare events included (1e-4 to 0.5, log-uniform)", np.exp(rng.uniform(np.log(1e-4), np.log(0.5), 400_000)))):
    h1, h2 = rng.binomial(500, pi) / 500, rng.binomial(500, pi) / 500; full = (h1 + h2) / 2; ent = H(full).mean()
    perfect = sbce(pi, full).mean() - ent; split = 0.5 * (sbce(h1, h2).mean() + sbce(h2, h1).mean()) - ent
    res["T3"][name] = {"target_entropy": ent, "perfect_above_entropy": perfect, "split_half_above_entropy": split, "ratio": split / perfect}
    print(f"    {name}: perfect model {perfect:.5f} above target entropy, split-half {split:.5f} -> ratio {split / perfect:.1f}")
C.dump(a.out, res)

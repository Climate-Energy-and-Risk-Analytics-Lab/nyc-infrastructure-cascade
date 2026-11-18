"""Week 34 audit, facts read from the frozen graph and the depth tables (no simulation).

G1  dependency and within-system links by type; fuel layer fan-out (terminals, stations, fuel-supply targets)
G2  sources of the hospital water_supplies links, by facility subtype
G3  sites flagged external: counts by system, the water sites by name, and how many are wet in each storm
G4  fuel terminals: stations served, feeding substation, SCADA source, and their depths / seed probabilities in --storm

Usage: python scripts/week34_graph_facts_v1.py --repo . --storm syn2_t580w24_wl2p439 --out <json>
"""
import argparse, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import week34_audit_common_v1 as C

ap = argparse.ArgumentParser(); ap.add_argument("--repo", default="."); ap.add_argument("--storm", default="syn2_t580w24_wl2p439"); ap.add_argument("--out", default="")
a = ap.parse_args(); C.setup(a.repo)
import networkx as nx, pandas as pd
from fragility import failure_probability_vectorized
w = C.load_nodes(); G = nx.read_graphml(C.GRAPH); P = {p["node_id"]: p for p in w.props}; res = {"git_head": C.git_head()}

c = collections.Counter((d.get("edge_type"), G.nodes[u].get("infra_type"), G.nodes[v].get("infra_type")) for u, v, d in G.edges(data=True))
print(f"G1  graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} directed links")
res["G1"] = {" | ".join(map(str, k)): n for k, n in c.most_common()}
for k, n in c.most_common():
    if k[0] in ("power_dependency", "fuel_supplies", "water_supplies", "scada_monitoring", "fuel_distribution"): print(f"    {n:6d}  {k}")

src = collections.Counter(str(P[u].get("subtype")) for u, v, d in G.edges(data=True) if d.get("edge_type") == "water_supplies")
waste = sum(n for k, n in src.items() if any(x in k.upper() for x in ("WASTEWATER", "POLLUTION", "SLUDGE")))
print(f"G2  water_supplies links: {sum(src.values())}; from wastewater / pollution-control / sludge sites: {waste}; by subtype: {dict(src)}")
res["G2"] = {"links": sum(src.values()), "from_wastewater_pollution_sludge": waste, "by_subtype": dict(src)}

ext_ids = [i for i, e in zip(w.ids, w.ext) if e]
print(f"G3  external sites: {len(ext_ids)} {dict(collections.Counter(w.type_of[i] for i in ext_ids))}")
print("    external water sites:", [w.name_of[i] for i in ext_ids if w.type_of[i] == "water"])
wet_counts, add_seeds = {}, {}
for csv in C.DEPTH_TABLES:
    df = pd.read_csv(csv).set_index("node_id")
    for col in df.columns:
        if not col.endswith("_depth_m"): continue
        d = df[col].reindex(ext_ids).fillna(0.0); m = d > 0
        wet_counts[col[6:-8]] = int(m.sum())
        add_seeds[col[6:-8]] = float(failure_probability_vectorized(d[m].values, [w.type_of[i] for i in d[m].index]).sum()) if m.any() else 0.0
v = np.array(list(wet_counts.values()))
print(f"    wet external sites per storm over {len(v)} depth columns: min {v.min()}, median {np.median(v):.0f}, max {v.max()}; storms with at least one: {(v > 0).sum()}")
res["G3"] = {"external_by_system": dict(collections.Counter(w.type_of[i] for i in ext_ids)), "wet_external_per_storm": wet_counts, "expected_seeds_added_per_storm": add_seeds}

col = f"flood_{a.storm}_depth_m"; dep = None
for csv in C.DEPTH_TABLES:
    df = pd.read_csv(csv, usecols=lambda x: x in ("node_id", col))
    if col in df.columns: dep = dict(zip(df["node_id"], df[col].fillna(0.0)))
print(f"G4  fuel terminals (depths and seed probabilities for {a.storm})"); res["G4"] = []
for t in [n for n in G.nodes if w.type_of.get(n) == "fuel" and any(d.get("edge_type") == "fuel_distribution" for _, _, d in G.out_edges(n, data=True))]:
    nst = sum(1 for _, _, d in G.out_edges(t, data=True) if d.get("edge_type") == "fuel_distribution")
    for s, _, d in G.in_edges(t, data=True):
        if d.get("edge_type") != "power_dependency": continue
        sc = [u for u, _, dd in G.in_edges(s, data=True) if dd.get("edge_type") == "scada_monitoring"]
        row = {"terminal": w.name_of[t], "stations": nst, "substation": w.name_of[s], "substation_external": bool(P[s].get("external") in (True, "True", "true", 1)),
               "substation_depth_m": float(dep.get(s, 0)) if dep else None, "buffer_h": float(d.get("buffer_hours", 0)),
               "scada_sources": [{"node_id": u, "name": w.name_of[u], "depth_m": float(dep.get(u, 0)) if dep else None,
                                  "p_seed": float(failure_probability_vectorized(np.array([dep.get(u, 0.0)]), [w.type_of[u]])[0]) if dep else None} for u in sc]}
        res["G4"].append(row)
        print(f"    {row['terminal'][:38]:38s} {nst:4d} stations <- substation {row['substation'][:22]:22s} (external {row['substation_external']}, depth {row['substation_depth_m']:.2f} m, buffer {row['buffer_h']:.0f} h) <- SCADA {[(x['node_id'], round(x['depth_m'], 2), round(x['p_seed'], 2)) for x in row['scada_sources']]}")
C.dump(a.out, res)

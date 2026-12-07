"""Week 36 gates for the three-snapshot power coupling. Every gate must pass before a campaign is submitted.

  G1  the loader reproduces Jesse's own per-node failure counts, every storm, node and snapshot, both batches
  G2  the library's 71 storms are exactly the storms of the two depth tables (the determinism-control replicate
      syn_ts_810_14 included), and every one has a timing row; G2b: no failure in his runs is stamped before a
      storm's onset (19 storms peak less than 12 h after onset; his -12 h snapshot is empty there)
  G3  the join is the Week 19 one: 121 project power nodes, 101 of them not external; every power node the legacy
      flood rule can fail in any storm is inside the join (so the coupled arm leaves no legacy power seed behind)
  G4  with the coupling off, the new wrapper gives the records of scripts/gissr48_label_run_v1.py (static and arrival)
  G5  coupled static_peak is a pure time translation of the coupled static run (the Week 23 reduction check)
  G6  the default build is untouched: power_coupling.enabled is false and library is peak_only in the config, and the
      engine source is the audited one (scripts/week34_audit_common_v1.py)

G4 and G5 simulate a few runs (about two minutes together); --quick skips them.

  python scripts/week36_jesse3_gate_v1.py [--quick] [--scratch /tmp/week36_gate]
"""
import argparse, csv, json, os, subprocess, sys, tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(REPO)
sys.path.insert(0, os.path.join(REPO, "src", "simulation")); sys.path.insert(0, os.path.join(REPO, "scripts")); sys.path.insert(0, REPO)

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--quick", action="store_true"); ap.add_argument("--scratch", default=os.path.join(tempfile.gettempdir(), "week36_gate"))
ap.add_argument("--storm", default="syn_ts_605_5_3p7563", help="storm for G4/G5 (one with power failures before the peak)")
ap.add_argument("--runs", type=int, default=3)
a = ap.parse_args()
LIB = "data/external/jesse_power_3snap"; NODES = "data/graph_v1_frozen/nyc_infra_nodes_all_flood.geojson"
ok_all = True


def verdict(name, ok, detail):
    global ok_all
    ok_all &= bool(ok)
    print(f"{name}: {'PASS' if ok else 'FAIL'} - {detail}", flush=True)


import intra_power as ip

# ---- G1 -------------------------------------------------------------------------------------------------
for batch in ("tanmay_v1", "tanmay_v1_njnet"):
    lib = ip.load_power_library(LIB, library="three_snapshot", batch=batch)
    want = {}
    with open(os.path.join(LIB, f"{batch}_osi_marginals.csv"), newline="") as f:
        for r in csv.DictReader(f):
            want[(r["storm"], r["osi_node_id"])] = (int(r["n_failed_m12"]), int(r["n_failed_m6"]), int(r["n_failed_peak"]))
    bad = n = tot = 0
    for js in sorted(set(lib.scenarios.values())):
        runs = lib.runs(js)
        got = {}
        for run in runs:
            for o, h in run.items():
                c = got.setdefault(o, [0, 0, 0])
                for k, snap in enumerate(ip.THREE_SNAPSHOT_HOURS):
                    c[k] += h <= snap
        for o in lib.osi:
            n += 1; g = tuple(got.get(o, (0, 0, 0))); tot += g[2]
            bad += g != want[(js, o)]
        if len(runs) != 1000:
            bad += 1
    verdict(f"G1 {batch}", bad == 0 and n == 71 * 175, f"{n} storm-node pairs x 3 snapshots, {bad} differ from his counts; {tot:,} node failures at the peak")

# ---- G2 -------------------------------------------------------------------------------------------------
import week34_audit_common_v1 as C
import pandas as pd
cols = C.depth_columns()
lib = ip.load_power_library(LIB, library="three_snapshot", batch="tanmay_v1")
summ = pd.read_csv("data/flood/timing/node_timing_jesse22_plus_gissr48_v1_summary.csv")
ours = set(lib.scenarios)
verdict("G2", ours == set(cols) and ours == set(summ.scenario) and len(ours) == 71 and len(set(lib.scenarios.values())) == 71,
        f"library {len(ours)} storms, depth tables {len(cols)}, timing table {summ.scenario.nunique()}; "
        f"only in library {sorted(ours - set(cols))[:3]}, only in depth tables {sorted(set(cols) - ours)[:3]}")

# a snapshot that falls before the storm's first hydrograph hour must be empty in his runs (the timed arm would have to move it)
tp = dict(zip(summ.scenario, summ.t_peak_h)); early = []
for sc, js in lib.scenarios.items():
    for run in lib.runs(js):
        if any(h < -tp[sc] - 1e-9 for h in run.values()):
            early.append(sc); break
verdict("G2b", not early, f"storms whose peak is under 12 h after onset: {sum(v < 12 for v in tp.values())}, under 6 h: {sum(v < 6 for v in tp.values())}; "
        f"storms with a power failure stamped before onset: {early[:3] or 'none'}")

# ---- G3 -------------------------------------------------------------------------------------------------
from fragility import failure_probability_vectorized
import numpy as np
w = C.load_nodes()
join = ip.build_power_join(NODES, lib)
ext = {i for i, e in zip(w.ids, w.ext) if e}
power = [i for i, t in zip(w.ids, w.types) if t == "power"]
outside = set()
for table in C.DEPTH_TABLES:
    d = pd.read_csv(table).set_index("node_id")
    for c in d.columns:
        if c.startswith("flood_") and c.endswith("_depth_m"):
            dep = d[c].reindex(w.ids).fillna(0.0).to_numpy()
            p = failure_probability_vectorized(dep, w.types); p[w.ext] = 0.0
            outside |= {i for i, pi, t in zip(w.ids, p, w.types) if t == "power" and pi > 0 and i not in join}
verdict("G3", len(join) == 121 and len(set(join) - ext) == 101 and len(power) == 203 and not outside,
        f"{len(join)} of {len(power)} power nodes joined ({len(set(join) - ext)} not external, {len(set(join) & ext)} external), "
        f"{len(set(join.values()))} of his nodes used; power nodes the legacy rule can fail outside the join: {sorted(outside)[:3] or 'none'}")

# ---- G6 -------------------------------------------------------------------------------------------------
import yaml
pc = (yaml.safe_load(open("config/intra_cascade.yaml")) or {}).get("power_coupling", {})
dyn_off = all(not (yaml.safe_load(open(p)) or {}).get("allow_power_coupling", False) for p in ("config/dynamic_forcing.yaml", "config/dynamic_forcing_gissr48_v1.yaml"))
import cascade_joint
sha = C.engines(cascade_joint)["source_sha"]
verdict("G6", pc.get("enabled") is False and pc.get("library") == "peak_only" and dyn_off and sha == "10bb809b8201",
        f"config power_coupling.enabled={pc.get('enabled')} library={pc.get('library')}, allow_power_coupling false in both dynamic configs: {dyn_off}, engine source {sha}")

if a.quick:
    print("G4, G5 skipped (--quick)")
    print("WEEK 36 GATES:", "PASS (G4, G5 not run)" if ok_all else "FAIL"); sys.exit(0 if ok_all else 2)

# ---- G4 -------------------------------------------------------------------------------------------------
env = dict(os.environ, PYTHONUNBUFFERED="1"); S = a.storm; n = str(a.runs); scr = os.path.abspath(a.scratch)
table = next(t for t in C.DEPTH_TABLES if f"flood_{S}_depth_m" in pd.read_csv(t, nrows=0).columns)


def call(argv, extra_env=None):
    r = subprocess.run([sys.executable] + argv, cwd=REPO, env=dict(env, **(extra_env or {})), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if r.returncode != 0:
        print(r.stdout[-1500:])
    return r.returncode


def same(p, q):
    x, y = json.load(open(p)), json.load(open(q))
    return len(x) == len(y) and all(u == v for u, v in zip(x, y))          # dict order is not part of the record


for mode in ("static", "arrival"):
    o1, o2 = os.path.join(scr, "g4", mode, "new"), os.path.join(scr, "g4", mode, "old")
    rc1 = call(["scripts/week36_jesse3_label_run_v1.py", "--scenario", S, "--mode", mode, "--power", "legacy", "--n", n, "--out", o1])
    rc2 = call(["scripts/gissr48_label_run_v1.py", "--scenario", S, "--mode", mode, "--n", n, "--out", o2, "--depth-csv", table])
    f = f"cascade_results_nyc_{S}.json"
    good = rc1 == 0 and rc2 == 0 and same(os.path.join(o1, f), os.path.join(o2, f))
    verdict(f"G4 {mode}", good, f"{S}, {n} runs: legacy arm of the new wrapper equals gissr48_label_run_v1.py record for record: {good}")

# ---- G5 -------------------------------------------------------------------------------------------------
o_static = os.path.join(scr, "g5", "static"); o_peak = os.path.join(scr, "g5", "static_peak")
rc1 = call(["scripts/week36_jesse3_label_run_v1.py", "--scenario", S, "--mode", "static", "--power", "jesse3", "--n", n, "--out", o_static])
snippet = f"""
import os, sys
sys.path.insert(0, {REPO!r}); sys.path.insert(0, os.path.join({REPO!r}, 'src', 'simulation'))
import pandas as pd, geopandas as gpd
import multi_scenario_runner as msr, dynamic_forcing as dfm
from src.cascade.stochastic_buffer import load_buffer_config
msr.load_dynamic_forcing = lambda: dfm.load_dynamic_forcing('config/dynamic_forcing_gissr48_v1.yaml')
nodes = gpd.read_file(msr.NODES_IN); col = 'flood_{S}_depth_m'
d = pd.read_csv({table!r}, usecols=lambda c: c in ('node_id', col), float_precision='round_trip')
nodes[col] = nodes['node_id'].map(dict(zip(d['node_id'], d[col].fillna(0.0))))
os.makedirs({o_peak!r}, exist_ok=True); msr.SIM_DIR = __import__('pathlib').Path({o_peak!r}); msr.N_MONTE_CARLO = {a.runs}; msr.SCENARIO_DEPTH_COL['{S}'] = col
pc = msr.load_power_coupling(); assert pc is not None and pc['three_snapshot']
msr.run_scenario('{S}', nodes, load_buffer_config('config/buffer_distributions.yaml'), pc)
"""
rc2 = call(["-c", snippet], {"NODES_IN": NODES, "GRAPH_IN": "data/graph_v1_frozen/nyc_infra_graph_all_flood.graphml", "POWER_COUPLING": "1",
                             "POWER_LIBRARY": "three_snapshot", "JESSE_BATCH": "tanmay_v1", "POWER_PEAK_FLOOR_H": "6.0", "DYNAMIC_FORCING": "1",
                             "DYNAMIC_MODE": "static_peak", "DYNAMIC_ALLOW_POWER_COUPLING": "1", "DYNAMIC_OFFSETS": "0 6 24 48 96"})
f = f"cascade_results_nyc_{S}.json"
rc3 = call(["scripts/dynamic_forcing_reduction_check.py", "--ref", os.path.join(o_static, f), "--test", os.path.join(o_peak, f), "--first", n]) if rc1 == 0 and rc2 == 0 else 1
verdict("G5", rc1 == 0 and rc2 == 0 and rc3 == 0, f"{S}, {n} runs: coupled static_peak reproduces the coupled static run record for record: {rc3 == 0}")

print("WEEK 36 GATES:", "PASS" if ok_all else "FAIL")
sys.exit(0 if ok_all else 2)

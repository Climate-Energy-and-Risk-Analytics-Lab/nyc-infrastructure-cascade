"""Week 35: one arm of the time-step sensitivity study of the flood-timing / telecom-surge comparison.

Runs one storm through the production runner (src/ untouched) in arrival mode on the frozen v1 graph, with one of
the Week 25 arms and a chosen evaluation step. Same random draws in every arm (the runner's generators 42 / 43),
so arms are paired run by run.

Arms (hours):            arrival shift  peak shift  surge-clock shift
  U       baseline                   0           0           0
  W       flood 6 h earlier         -6           0           0
  V       flood 6 h later           +6           0           0
  R       whole model 6 h later     +6          +6           0     (reference for the surge arms; equals U)
  Pplus   surge 6 h later           +6          +6          +6
  Pminus  surge 6 h earlier         +6          +6          -6

Grids: "campaign" = the label-campaign looks (6-h steps before the peak; peak + 0/6/24/48/96/144/240/360 h).
       6, 3, 2, 1 = a uniform step of that many hours before the peak and after it to 96 h, then 120/144/192/240/300/360 h.

  python scripts/week35_timing_step_run_v1.py --storm syn_ts_880_9_2p6632 --grid 3 --arm Pplus --n 100
Output: <out-root>/<storm>/g<grid>/<arm>/cascade_results_nyc_<storm>.json  (default out-root data/simulation_dyn_check/w35_step_v1)
"""
import argparse, json, os, sys, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
os.chdir(REPO); sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "src" / "simulation"))

ARMS = {"U": (0, 0, 0), "W": (-6, 0, 0), "V": (6, 0, 0), "R": (6, 6, 0), "Pplus": (6, 6, 6), "Pminus": (6, 6, -6)}
TAIL = [120, 144, 192, 240, 300, 360]
CAMPAIGN = "0 6 24 48 96 144 240 360"

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--storm", required=True); ap.add_argument("--grid", required=True, choices=["campaign", "6", "3", "2", "1"])
ap.add_argument("--arm", required=True, choices=list(ARMS)); ap.add_argument("--n", type=int, default=100)
ap.add_argument("--out-root", default="data/simulation_dyn_check/w35_step_v1")
ap.add_argument("--depth-geojson", default="", help="campaign temp_nodes geojson for the storm (exact campaign depths); default: the depth table")
ap.add_argument("--depth-csv", default="data/flood/jesse22_node_depths_v1.csv")
a = ap.parse_args()

for var, frozen in (("NODES_IN", "data/graph_v1_frozen/nyc_infra_nodes_all_flood.geojson"), ("GRAPH_IN", "data/graph_v1_frozen/nyc_infra_graph_all_flood.graphml")):
    if os.environ.setdefault(var, frozen) != frozen: sys.exit(f"STOP: {var}={os.environ[var]} is not the frozen v1 graph")
for knob in ("DYNAMIC_INTRA_CLOCK", "DYNAMIC_FORCING_CONFIG"):
    if os.environ.get(knob): sys.exit(f"STOP: {knob} is set in the environment; unset it")
arr, tpk, intra = ARMS[a.arm]
os.environ.update({"POWER_COUPLING": "0", "DYNAMIC_FORCING": "1", "DYNAMIC_MODE": "arrival", "DYNAMIC_ARRIVAL_SHIFT_H": str(arr),
                   "DYNAMIC_TPEAK_SHIFT_H": str(tpk), "DYNAMIC_INTRA_ORIGIN_SHIFT_H": str(intra)})
if a.grid == "campaign":
    os.environ["DYNAMIC_PRE_PEAK_STEP_H"] = "6"; offsets = CAMPAIGN
else:
    g = int(a.grid); os.environ["DYNAMIC_PRE_PEAK_STEP_H"] = str(g); offsets = " ".join(str(x) for x in list(range(0, 97, g)) + TAIL)
os.environ["DYNAMIC_OFFSETS"] = offsets

import geopandas as gpd
import pandas as pd
import multi_scenario_runner as msr
from dynamic_forcing import load_dynamic_forcing
from src.cascade.stochastic_buffer import load_buffer_config

dyn = load_dynamic_forcing()
if dyn is None or not dyn.has_scenario(a.storm): sys.exit(f"STOP: {a.storm} has no timing rows in the dynamic-forcing config; refusing to fall back to static")
if dyn.mode != "arrival" or dyn.intra_clock != "peak" or [float(x) for x in offsets.split()] != list(dyn.post_peak_offsets_h):
    sys.exit(f"STOP: unexpected dynamic settings mode={dyn.mode} intra_clock={dyn.intra_clock} offsets={dyn.post_peak_offsets_h}")

out = Path(a.out_root) / a.storm / f"g{a.grid}" / a.arm; out.mkdir(parents=True, exist_ok=True)
res = out / f"cascade_results_nyc_{a.storm}.json"
if res.exists(): res.unlink()
nodes = gpd.read_file(msr.NODES_IN); col = f"flood_{a.storm}_depth_m"
if a.depth_geojson:
    gj = json.load(open(a.depth_geojson)); depth = {f["properties"]["node_id"]: (f["properties"].get("flood_depth_m") or 0.0) for f in gj["features"]}; src = Path(a.depth_geojson).name
else:
    d = pd.read_csv(a.depth_csv)
    if col not in d.columns: sys.exit(f"STOP: {a.depth_csv} has no column {col}")
    depth = dict(zip(d["node_id"], d[col].fillna(0.0))); src = f"{Path(a.depth_csv).name}:{col}"
missing = int(nodes["node_id"].map(depth).isna().sum())
if missing: sys.exit(f"STOP: {missing} graph nodes are missing from {src}")
nodes[col] = nodes["node_id"].map(depth).fillna(0.0); wet = set(nodes.loc[nodes[col] > 0, "node_id"])
# the timing table lists sites deeper than 0.01 m; shallower ones are placed at the peak by the runner, as in the campaigns
no_row = [n for n in set(nodes.loc[nodes[col] > 0.01, "node_id"]) if n not in dyn.timing[a.storm]]
if no_row: sys.exit(f"STOP: {len(no_row)} sites deeper than 0.01 m have no timing row (e.g. {sorted(no_row)[:3]})")
msr.SIM_DIR = out; msr.N_MONTE_CARLO = a.n; msr.SCENARIO_DEPTH_COL[a.storm] = col
pc = msr.load_power_coupling()
if pc is not None: sys.exit("STOP: power coupling is enabled")
print(f"[w35-step] storm {a.storm} grid {a.grid} arm {a.arm} (arrival {arr:+d}, peak {tpk:+d}, surge clock {intra:+d}) n {a.n} | {len(nodes)} nodes, {len(wet)} wet, depths from {src} | step {os.environ['DYNAMIC_PRE_PEAK_STEP_H']} h, offsets {offsets}", flush=True)
t0 = time.time(); _mc, runs = msr.run_scenario(a.storm, nodes, load_buffer_config("config/buffer_distributions.yaml"), pc); sec = time.time() - t0
if len(runs) != a.n or "dynamic_forcing" not in runs[0]: sys.exit(f"STOP: expected {a.n} dynamic records, got {len(runs)}")
json.dump({"storm": a.storm, "grid": a.grid, "arm": a.arm, "n": a.n, "seconds": sec, "depth_source": src, "offsets": offsets, "shifts": {"arrival": arr, "t_peak": tpk, "surge_clock": intra}}, open(out / "arm_meta_v1.json", "w"))
print(f"[w35-step] DONE {a.storm} g{a.grid} {a.arm}: {sec / 60:.1f} min ({sec / a.n:.2f} s per run); mean failed by peak+96 h {sum(r['by_timestep']['t96'] for r in runs) / a.n:.1f}, by peak+360 h {sum(r['by_timestep']['t360'] for r in runs) / a.n:.1f}", flush=True)

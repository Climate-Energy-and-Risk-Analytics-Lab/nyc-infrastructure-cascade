#!/usr/bin/env python3
"""
week36_jesse3_label_run_v1.py - Monte Carlo cascade records for one storm, with the power layer taken either from
the project's own flood rule (legacy) or from Jesse's three-snapshot power-flow batch (jesse3).

Same thin wrapper as gissr48_label_run_v1.py: it sets the production runner's module globals and calls its
run_scenario() verbatim. With --power legacy it must give the same records as gissr48_label_run_v1.py, byte for
byte (checked by scripts/week36_jesse3_gate_v1.py).

  --mode static    every flood seed at t = 0 on the frozen grid [0, 6, 24, 48, 96]
                   jesse3: covered power nodes take no flood seed; the nodes out in Jesse's run at the PEAK are
                   failed --floor hours after it (6 = the Week 19 floor, the default)
  --mode arrival   each flood seed lands when the hydrograph first wets it; looks to peak + 360 h
                   jesse3: covered power nodes take no flood seed; each node out in Jesse's run is failed at the
                   snapshot where it is first out (peak - 12 h, peak - 6 h, or the peak)

Run i of the simulator is paired with run i of Jesse's batch (both have 1,000 runs). The fragility and buffer
generators (42 / 43) are the same in both arms, so legacy and jesse3 records of a storm are paired run by run.

A storm that is not in Jesse's library, a covered node that still takes a flood seed, or a node of Jesse's state
that is not failed by its hour stops the run. Depths are read from the two tracked depth tables, or with
--depth-geojson from a frozen campaign's temp_nodes file (the 23 old storms on Torch, so the records pair with
legacy_v1_n1000; the depth table is 0.105 m higher at one site, telecom_cluster_03042).

  python scripts/week36_jesse3_label_run_v1.py --scenario geoclaw_2026 --mode static --power jesse3 --n 20 --out /tmp/w36/static/jesse3
"""
import argparse, json, os, sys, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
os.chdir(REPO)
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "src" / "simulation"))

DEPTH_TABLES = ("data/flood/jesse22_node_depths_v1.csv", "data/flood/gissr48_node_depths_v1.csv")
N_JOIN = 121          # project power nodes joined to Jesse's OSI nodes on the frozen v1 graph (gate)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--mode", required=True, choices=["static", "arrival"])
    ap.add_argument("--power", required=True, choices=["legacy", "jesse3"])
    ap.add_argument("--batch", default="tanmay_v1", choices=["tanmay_v1", "tanmay_v1_njnet"])
    ap.add_argument("--floor", type=float, default=6.0, help="static mode, jesse3: hours after the peak at which Jesse's peak state lands")
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dyn-config", default="config/dynamic_forcing_gissr48_v1.yaml")
    ap.add_argument("--offsets", default="0 6 24 48 96 144 240 360")
    ap.add_argument("--depth-geojson", default=None,
                    help="read depths from a campaign temp_nodes geojson (property flood_depth_m) instead of the depth tables, so an "
                         "old storm gets exactly the depths the frozen legacy campaign sampled (as in gissr48_label_run_v1.py)")
    a = ap.parse_args()
    coupled = a.power == "jesse3"

    for var, frozen in (("NODES_IN", "data/graph_v1_frozen/nyc_infra_nodes_all_flood.geojson"),
                        ("GRAPH_IN", "data/graph_v1_frozen/nyc_infra_graph_all_flood.graphml")):
        if os.environ.setdefault(var, frozen) != frozen:
            sys.exit(f"STOP: {var}={os.environ[var]} is not the frozen v1 graph ({frozen})")
    for knob in ("DYNAMIC_ARRIVAL_SHIFT_H", "DYNAMIC_TPEAK_SHIFT_H", "DYNAMIC_INTRA_ORIGIN_SHIFT_H", "DYNAMIC_PRE_PEAK_STEP_H",
                 "DYNAMIC_INTRA_CLOCK", "JESSE_DIR"):
        if os.environ.get(knob):
            sys.exit(f"STOP: {knob}={os.environ[knob]} is set in the environment; this wrapper owns that setting - unset it")
    os.environ["POWER_COUPLING"] = "1" if coupled else "0"
    os.environ["POWER_LIBRARY"] = "three_snapshot"
    os.environ["JESSE_BATCH"] = a.batch
    os.environ["POWER_PEAK_FLOOR_H"] = str(a.floor)
    os.environ["DYNAMIC_ALLOW_POWER_COUPLING"] = "1" if coupled else "0"
    if a.mode == "static":
        os.environ["DYNAMIC_FORCING"] = "0"
    else:
        os.environ["DYNAMIC_FORCING"] = "1"; os.environ["DYNAMIC_MODE"] = "arrival"; os.environ["DYNAMIC_OFFSETS"] = a.offsets

    import pandas as pd
    import geopandas as gpd
    import multi_scenario_runner as msr
    import dynamic_forcing as dfm
    from src.cascade.stochastic_buffer import load_buffer_config

    cfg = Path(a.dyn_config)
    if not cfg.exists():
        sys.exit(f"STOP: missing dynamic-forcing config {cfg}")
    msr.load_dynamic_forcing = lambda: dfm.load_dynamic_forcing(cfg)
    dyn = None
    if a.mode == "arrival":
        dyn = dfm.load_dynamic_forcing(cfg)
        want = [float(x) for x in a.offsets.split()]
        if dyn is None or not dyn.has_scenario(a.scenario) or a.scenario not in dyn.timing:
            sys.exit(f"STOP: mode=arrival but {a.scenario} is not in the timing tables of {cfg}; refusing to fall back to static")
        if dyn.mode != "arrival" or dyn.intra_clock != "peak" or dyn.post_peak_offsets_h != want or dyn.pre_peak_step_h != 6.0 \
                or dyn.tpeak_shift_h or dyn.intra_origin_shift_h or dyn.allow_power_coupling != coupled:
            sys.exit(f"STOP: unexpected dynamic settings mode={dyn.mode} clock={dyn.intra_clock} offsets={dyn.post_peak_offsets_h} "
                     f"step={dyn.pre_peak_step_h} allow_power_coupling={dyn.allow_power_coupling}")

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    result = out / f"cascade_results_nyc_{a.scenario}.json"
    if result.exists():
        result.unlink()

    nodes_gdf = gpd.read_file(msr.NODES_IN)
    col = f"flood_{a.scenario}_depth_m"; depth = None
    if a.depth_geojson:
        if not Path(a.depth_geojson).exists():
            sys.exit(f"STOP: missing depth geojson {a.depth_geojson}")
        feats = json.load(open(a.depth_geojson))["features"]
        depth = {f["properties"]["node_id"]: (f["properties"].get("flood_depth_m") or 0.0) for f in feats}
        src_name = Path(a.depth_geojson).name
    else:
        for table in DEPTH_TABLES:
            d = pd.read_csv(table, usecols=lambda c: c in ("node_id", col), float_precision="round_trip")
            if col in d.columns:
                depth = dict(zip(d["node_id"], d[col].fillna(0.0))); src_name = f"{Path(table).name}:{col}"
    if depth is None:
        sys.exit(f"STOP: no depth column {col} in {DEPTH_TABLES}")
    missing = int(nodes_gdf["node_id"].map(depth).isna().sum())
    if missing or len(depth) != len(nodes_gdf) or len(nodes_gdf) != 6231:
        sys.exit(f"STOP: node ids do not match the frozen graph ({missing} missing, {len(depth)} rows, {len(nodes_gdf)} nodes)")
    nodes_gdf[col] = nodes_gdf["node_id"].map(depth)
    wet = int((nodes_gdf[col] > 0.01).sum())
    if wet == 0:
        sys.exit("STOP: no wet node in this storm")
    if a.mode == "arrival":
        no_row = set(nodes_gdf.loc[nodes_gdf[col] > 0.01, "node_id"]) - set(dyn.timing[a.scenario])
        if no_row:
            sys.exit(f"STOP: {len(no_row)} wet sites of {a.scenario} have no timing row (e.g. {sorted(no_row)[:3]})")

    msr.SIM_DIR = out
    msr.N_MONTE_CARLO = a.n
    msr.SCENARIO_DEPTH_COL[a.scenario] = col
    buffer_config = load_buffer_config("config/buffer_distributions.yaml")
    pc = msr.load_power_coupling()
    if coupled:
        if pc is None or not pc.get("three_snapshot") or pc["batch"] != a.batch or pc["peak_floor_h"] != a.floor:
            sys.exit("STOP: the runner did not come back with the three-snapshot power library as asked")
        if len(pc["join"]) != N_JOIN:
            sys.exit(f"STOP: {len(pc['join'])} power nodes joined to Jesse's nodes, expected {N_JOIN} on the frozen v1 graph")
        js = pc["lib"].resolve(a.scenario)
        if js is None:
            sys.exit(f"STOP: {a.scenario} is not in Jesse's three-snapshot library; refusing to fall back to legacy power seeding")
        if len(pc["lib"].runs(js)) != 1000:
            sys.exit(f"STOP: Jesse's library has {len(pc['lib'].runs(js))} runs for {js}, expected 1000")
    elif pc is not None:
        sys.exit("STOP: power coupling came back enabled in the legacy arm")
    print(f"[w36] storm {a.scenario} mode {a.mode} power {a.power}" + (f" batch {a.batch} floor {a.floor:g} h" if coupled else "") +
          f" n {a.n} | depths {src_name}, wet {wet} | generators {msr.FRAGILITY_SEED}/{msr.BUFFER_SEED} | out {out}", flush=True)

    t1 = time.time()
    _mc, runs = msr.run_scenario(a.scenario, nodes_gdf, buffer_config, pc)
    sec = time.time() - t1
    if len(runs) != a.n or ("dynamic_forcing" in runs[0]) != (a.mode == "arrival"):
        sys.exit(f"STOP: expected {a.n} {'dynamic' if a.mode == 'arrival' else 'static'} records, got {len(runs)}")

    # the coupled records must carry Jesse's state: no flood seed on a covered node, every node of his state failed by its hour
    n_power = 0
    if coupled:
        import intra_power as ip
        covered = set(pc["join"])
        for i, r in enumerate(runs):
            st = ip.sample_power_state(pc["lib"], pc["join"], a.scenario, i)
            ft = r["fail_time_per_node"]
            seeds = set(r["initial_failures"]) if "initial_failures" in r else {n for n, t in ft.items() if t == 0}
            if a.mode == "static" and a.floor > 0 and seeds & covered:
                sys.exit(f"STOP: run {i}: covered power nodes among the flood seeds, e.g. {sorted(seeds & covered)[:3]}")
            if a.mode == "arrival" and seeds & covered:
                sys.exit(f"STOP: run {i}: covered power nodes among the flood seeds, e.g. {sorted(seeds & covered)[:3]}")
            for nid, h in st.dead_hours.items():
                limit = a.floor if a.mode == "static" else h
                if nid not in ft or ft[nid] > limit:
                    sys.exit(f"STOP: run {i}: {nid} is out in Jesse's run at {h:+g} h but not failed by {limit:+g} h in the record")
            n_power += len(st.dead_nodes)
    key = "t96"
    meta = {"script": "week36_jesse3_label_run_v1", "scenario": a.scenario, "mode": a.mode, "power": a.power,
            "batch": a.batch if coupled else None, "floor_h": a.floor if coupled and a.mode == "static" else None, "n": a.n,
            "seconds": round(sec, 1), "depth_source": src_name, "wet_sites": wet,
            "mean_failed_by_96h": sum(r["by_timestep"][key] for r in runs) / a.n,
            "mean_power_nodes_out_in_jesse_state": n_power / a.n if coupled else None}
    with open(out / f"meta_{a.scenario}.json", "w") as f:
        json.dump(meta, f, indent=1)
    print(f"LABEL RUN OK: {a.scenario} mode={a.mode} power={a.power} runs={len(runs)} | {sec / a.n:.2f} s per run | "
          f"mean failed by peak + 96 h {meta['mean_failed_by_96h']:.1f}" +
          (f" | Jesse's state: {n_power / a.n:.2f} covered power nodes out per run" if coupled else ""), flush=True)


if __name__ == "__main__":
    main()

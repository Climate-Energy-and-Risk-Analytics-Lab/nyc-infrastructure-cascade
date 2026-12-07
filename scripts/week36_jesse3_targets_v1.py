#!/usr/bin/env python3
"""
scripts/week36_jesse3_targets_v1.py - the surrogate's targets from the label campaign that uses Jesse's power layer
(hpc/campaign_jesse3_v1.sbatch), with the checks that tie them to his library and to the previous labels.

For every storm of the frozen split (50 training, 7 validation, 13 test) it builds the same target file the direct
and end-to-end models train on (src/gnn/data.py::marginal_labels_cached: per site the share of runs failed by 6, 24,
48 and 96 h, the share of runs in which the site was a flood seed, and the two half-sample estimates) and saves it
under --cache-dir. Nothing in src/gnn is changed; scripts/week31_direct_fingerprint_v1.py is not used here because
its check F3 (seed frequency = the project's flood rule at every wet site) is false by design under his layer:
the 121 power nodes joined to his nodes take no flood seed.

Checks, per storm (all must hold on every storm):
  T1  recount: the saved target equals an independent count straight from the run records (failed-by shares, seed
      shares, both halves), and the storm has --runs runs (1,000)
  T2  seeds: no joined power node is ever a seed; no external site is ever a seed; at every other site the seed
      share equals the previous labels' seed share exactly (--legacy-cache), because both campaigns draw the same
      flood seeds from the same depths with the same generator. This is the pairing check.
  T3  his state is in the labels: every joined node is failed by 6 h in at least the share of runs in which his run
      has it out at the peak (his state lands 6 h after the peak in static labels and by the peak in arrival labels)
  T4  shares lie in [0, 1] and do not fall from one horizon to the next
Then, from the two target sets alone, the comparison at 1,000 runs: mean failed sites by horizon and by system,
the per-site change, previous labels against his layer (written under "compare" in the JSON).

    python scripts/week36_jesse3_targets_v1.py --label-mode static \
        --labels-dir $SCRATCH/results/jesse3_v1/static --cache-dir $SCRATCH/results/gnn_direct_targets_jesse3_v1/static \
        --legacy-cache $SCRATCH/results/gnn_direct_targets_v1/static --out analysis/week36_jesse3/week36_jesse3_targets_static_v1.json

Environment (set here if unset): GNN_TARGET=marginal, SCENARIO_SET=w29_all, HETERODATA, GNN_TIMING_CSV.
Prints "TARGETS PASSED (70 storms)" or exits 1; the JSON is written either way.
"""
import argparse, json, os, sys, time
from pathlib import Path

os.environ.setdefault("GNN_TARGET", "marginal")
os.environ.setdefault("SCENARIO_SET", "w29_all")
os.environ.setdefault("HETERODATA", "data/graph/nyc_infra_heterodata_v1_frozen_failover_edges.pt")
os.environ.setdefault("GNN_TIMING_CSV", "data/flood/timing/node_timing_jesse22_plus_gissr48_v1.csv")
for k in ("GNN_STORM_CONTEXT", "GNN_TIMING_FEATURES"):
    os.environ.pop(k, None)

import numpy as np
import torch

REPO = Path(__file__).resolve().parents[1]
os.chdir(REPO); sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "src" / "simulation"))
from src.gnn import data as D                      # noqa: E402
import intra_power as ip                           # noqa: E402

FROZEN_NODES = "data/graph_v1_frozen/nyc_infra_nodes_all_flood.geojson"
LIB = "data/external/jesse_power_3snap"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--label-mode", required=True, choices=["static", "arrival"])
    ap.add_argument("--labels-dir", required=True, help="folder with cascade_results_nyc_<storm>.json from the jesse3 campaign")
    ap.add_argument("--cache-dir", required=True, help="where the targets are saved (one label mode per folder)")
    ap.add_argument("--legacy-cache", required=True, help="targets of the previous labels, same label mode (<storm>.pt)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--batch", default="tanmay_v1")
    ap.add_argument("--runs", type=int, default=1000, help="runs every storm must have (a smaller number is for local tests only)")
    ap.add_argument("--storms", default="all", help="comma list for a partial run; the verdict then says so")
    a = ap.parse_args()
    t0 = time.time()
    if D.TARGET != "marginal" or D.STORM_CONTEXT or D.TIMING_FEATURES:
        sys.exit(f"STOP: environment: GNN_TARGET={D.TARGET} storm context {D.STORM_CONTEXT} timing {D.TIMING_FEATURES}")

    base = D.load_base_graph(); idx = D.build_node_id_index(base); nts = list(base.node_types)
    all_ids = [nid for nt in nts for nid in base[nt].node_ids]; pos = {nid: k for k, nid in enumerate(all_ids)}
    sys_of = np.concatenate([np.full(base[nt].num_nodes, i) for i, nt in enumerate(nts)])
    split = D.load_direct_split(); storms_all = split["train50"] + split["val7"] + split["test13"]
    storms = storms_all if a.storms == "all" else [s.strip() for s in a.storms.split(",") if s.strip()]
    external = D.external_mask(base, idx); ext = torch.cat([external[nt] for nt in nts]).numpy()
    lib = ip.load_power_library(LIB, library="three_snapshot", batch=a.batch)
    join = ip.build_power_join(FROZEN_NODES, lib)
    if len(join) != 121 or not set(join) <= set(pos):
        sys.exit(f"STOP: join has {len(join)} nodes ({len(set(join) - set(pos))} not on the surrogate's graph), expected 121 on the graph")
    joined = np.zeros(len(all_ids), bool); joined[[pos[n] for n in join]] = True
    jn = [n for n in join]; jpos = np.array([pos[n] for n in jn])
    ts = list(D.DEFAULT_TIMESTEPS); ts_arr = np.array(ts, dtype=np.float64); K = len(ts)
    lab_dir, leg_dir = Path(a.labels_dir), Path(a.legacy_cache)
    cat = lambda d: torch.cat([d[nt] for nt in nts]).double().numpy()

    rows, ok_all = [], True
    for storm in storms:
        fp = lab_dir / f"cascade_results_nyc_{storm}.json"; lp = leg_dir / f"{storm}.pt"
        if not fp.exists() or not lp.exists():
            rows.append({"storm": storm, "pass": False, "error": f"missing {fp if not fp.exists() else lp}"}); ok_all = False
            print(f"[{storm}] FAIL missing {fp if not fp.exists() else lp}", flush=True); continue
        with open(fp) as fh:
            rr = json.load(fh)
        n = len(rr)
        got = D.marginal_labels_cached(storm, rr, base, idx, cache_dir=a.cache_dir)
        pi, sd = cat(got["pi"]), cat(got["seeds"]); hv = [cat(h) for h in got["halves"]]
        # ---- T1: independent recount ------------------------------------------------------------------
        cnt = np.zeros((len(all_ids), K)); seeds = np.zeros(len(all_ids)); h1 = np.zeros_like(cnt); h2 = np.zeros_like(cnt); n_key = 0
        for r_i, r in enumerate(rr):
            ft = r["fail_time_per_node"]
            js = np.fromiter((pos[nid] for nid in ft), dtype=np.int64, count=len(ft))
            tt = np.fromiter((int(t) for t in ft.values()), dtype=np.float64, count=len(ft))
            hit = (tt[:, None] <= ts_arr[None, :]).astype(np.float64)
            cnt[js] += hit; (h1 if r_i < n // 2 else h2)[js] += hit
            if "initial_failures" in r:
                sj = np.array([pos[x] for x in r["initial_failures"]], dtype=np.int64); n_key += 1
            else:
                sj = js[tt == 0]
            seeds[sj] += 1
        f32 = lambda x: x.astype(np.float32).astype(np.float64)
        t1 = (n == a.runs and got["n_runs"] == n and np.array_equal(pi, f32(cnt / n)) and np.array_equal(sd, f32(seeds / n))
              and np.array_equal(hv[0], f32(h1 / (n // 2))) and np.array_equal(hv[1], f32(h2 / (n - n // 2))))
        seed_source = "initial_failures" if n_key == n else ("hour 0" if n_key == 0 else f"MIXED {n_key}/{n}")
        want_source = "initial_failures" if a.label_mode == "arrival" else "hour 0"
        t1 = t1 and seed_source == want_source
        # ---- T2: seeds against the previous labels ---------------------------------------------------------
        leg = torch.load(lp, weights_only=False); lpi, lsd = cat(leg["pi"]), cat(leg["seeds"])
        other = ~joined
        n_diff = int((sd[other] != lsd[other]).sum()); max_diff = float(np.abs(sd[other] - lsd[other]).max())
        t2 = bool((sd[joined] == 0).all()) and bool((sd[ext] == 0).all()) and n_diff == 0 and int(leg["n_runs"]) == n
        # ---- T3: his state is in the labels -------------------------------------------------------------------
        his_runs = lib.runs(lib.resolve(storm)); his = np.zeros(len(jn))
        if len(his_runs) != 1000:
            sys.exit(f"STOP: his library has {len(his_runs)} runs for {storm}, expected 1000")
        for i in range(n):                                          # run i of the campaign pairs with his run i
            run = his_runs[i]
            for k_, node in enumerate(jn):
                his[k_] += join[node] in run
        his /= n
        short = pi[jpos, 0] - his                                   # failed by 6 h minus share out in his run; must be >= 0
        t3 = bool((short >= -1e-6).all())
        # ---- T4 -------------------------------------------------------------------------------------------------
        t4 = bool(((pi >= 0) & (pi <= 1)).all()) and bool((pi[:, 1:] >= pi[:, :-1] - 1e-7).all())
        ok = t1 and t2 and t3 and t4; ok_all &= ok
        d96 = pi[:, -1] - lpi[:, -1]
        rows.append({"storm": storm, "pass": ok, "T1": t1, "T2": t2, "T3": t3, "T4": t4, "n_runs": n, "legacy_n_runs": int(leg["n_runs"]),
                     "seed_source": seed_source, "seed_sites_differing_outside_join": n_diff, "seed_max_diff_outside_join": max_diff,
                     "seed_share_at_joined_legacy": float(lsd[joined].sum()), "his_state_mean_nodes": float(his.sum()),
                     "t3_min_margin": float(short.min()),
                     "compare": {"failed_by": {str(h): {"legacy": float(lpi[:, k].sum()), "jesse3": float(pi[:, k].sum())} for k, h in enumerate(ts)},
                                 "by_system_96": {nt: {"legacy": float(lpi[sys_of == i, -1].sum()), "jesse3": float(pi[sys_of == i, -1].sum())} for i, nt in enumerate(nts)},
                                 "flood_seeds": {"legacy": float(lsd.sum()), "jesse3": float(sd.sum())},
                                 "site_mean_abs_change_96_points": float(np.abs(d96).mean() * 100),
                                 "site_mean_abs_change_points_per_horizon": (np.abs(pi - lpi).mean(0) * 100).tolist(),
                                 "sites_up_10pts_96": int((d96 > 0.10).sum()), "sites_down_10pts_96": int((d96 < -0.10).sum()),
                                 "joined_power_mean_change_96_points": float(d96[joined].mean() * 100),
                                 "split_half_legacy_96_points": float(np.abs(cat(leg["halves"][0])[:, -1] - cat(leg["halves"][1])[:, -1]).mean() * 100),
                                 "split_half_jesse3_96_points": float(np.abs(hv[0][:, -1] - hv[1][:, -1]).mean() * 100)}})
        c = rows[-1]["compare"]["failed_by"]["96"]
        print(f"[{storm}] {'ok' if ok else 'FAIL'}  T1 {t1} T2 {t2} (seed sites differing outside the join: {n_diff}) T3 {t3} T4 {t4} | "
              f"{n} runs, seeds read from {seed_source} | failed by 96 h {c['legacy']:.1f} -> {c['jesse3']:.1f} | his state {his.sum():.2f} nodes", flush=True)

    done = [r for r in rows if "compare" in r]
    tot = {str(h): [sum(r["compare"]["failed_by"][str(h)][k] for r in done) for k in ("legacy", "jesse3")] for h in ts}
    out = {"script": "week36_jesse3_targets_v1", "label_mode": a.label_mode, "labels_dir": a.labels_dir, "cache_dir": a.cache_dir,
           "legacy_cache": a.legacy_cache, "batch": a.batch, "runs_required": a.runs, "storms_requested": len(storms),
           "storms_in_split": len(storms_all), "storms_passed": sum(bool(r["pass"]) for r in rows), "pass": bool(ok_all and len(storms) == len(storms_all)),
           "partial": len(storms) != len(storms_all), "sum_failed_by": tot, "rows": rows, "elapsed_s": round(time.time() - t0, 1)}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w") as fh:
        json.dump(out, fh, indent=1)
    print(f"sum over {len(done)} storms of mean failed sites, previous labels -> his layer: " +
          ", ".join(f"by {h} h {v[0]:,.0f} -> {v[1]:,.0f} ({(v[1] - v[0]) / v[0]:+.1%})" for h, v in tot.items() if v[0]))
    print(f"wrote {a.out}")
    if ok_all and len(storms) == len(storms_all):
        print(f"TARGETS PASSED ({len(storms)} storms, label mode {a.label_mode})")
    elif ok_all:
        print(f"TARGETS OK ON A PARTIAL RUN ({len(storms)} of {len(storms_all)} storms): not a pass for training"); sys.exit(1)
    else:
        print(f"TARGETS FAILED: {[r['storm'] for r in rows if not r['pass']][:8]}"); sys.exit(1)


if __name__ == "__main__":
    main()

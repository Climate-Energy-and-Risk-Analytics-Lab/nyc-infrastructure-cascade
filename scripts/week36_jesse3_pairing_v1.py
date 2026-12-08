"""Week 36: the paired comparison of one storm, previous power layer against Jesse's three-snapshot power state.
One definition, used by the pilot table (scripts/week36_jesse3_pilot_table_v1.py, 40 to 150 runs) and by the campaign
table (scripts/week36_jesse3_campaign_table_v1.py, 1,000 runs), so the two report the same quantities.

  failed by h           number of sites with a failure hour <= h (hours after the storm peak), mean over runs
  change                jesse3 minus legacy, same run index in both arms (same flood and buffer draws); the interval is
                        mean +- 1.96 standard errors of the paired difference
  power exposure        expected number of direct power failures under the legacy flood rule (sum of the rule's probabilities)
  Jesse's state         power nodes of the project out in his run at the peak, mean over the runs used
  Staten Island         lat < 40.65 and lon < -74.03 (the simulator's own borough rule, multi_scenario_runner.summarize)
"""
import collections, json, os, sys
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(REPO); sys.path.insert(0, os.path.join(REPO, "src", "simulation")); sys.path.insert(0, os.path.join(REPO, "scripts")); sys.path.insert(0, REPO)
import week34_audit_common_v1 as C
import intra_power as ip
from fragility import failure_probability_vectorized

SYS = C.SYSTEMS; H = (6, 24, 48, 96)
# substations reported by name: East 13th Street (the Sandy panel of the poster) and the dry ones that the monitoring link takes down
NAMED = ("power_east_13th_street", "power_mill_avenue", "power_centerville", "power_livonia_avenue", "power_unknown124209", "power_gowanus", "power_farragut")

w = C.load_nodes(); ids = w.ids; pos = {n: i for i, n in enumerate(ids)}; types = np.array(w.types); N = len(ids)
lat = np.array([p["lat"] for p in w.props], float); lon = np.array([p["lon"] for p in w.props], float)
staten = (lat < 40.65) & (lon < -74.03)
sys_idx = np.array([SYS.index(t) for t in types])
lib = ip.load_power_library("data/external/jesse_power_3snap", library="three_snapshot", batch="tanmay_v1")
join = ip.build_power_join(C.NODES, lib); covered = np.zeros(N, bool); covered[[pos[n] for n in join]] = True
is_power = types == "power"
import pandas as pd
depth = {}
for table in C.DEPTH_TABLES:
    d = pd.read_csv(table).set_index("node_id")
    for c in d.columns:
        if c.startswith("flood_") and c.endswith("_depth_m"):
            depth[c[6:-8]] = d[c].reindex(ids).fillna(0.0).to_numpy()


SEEDS = {}          # path -> bool [runs, sites]: the flood seeds of each run of the file load() read last under that path


def load(path, keep_seeds=False):
    """-> failure hour per run and site (inf = never), cause counts summed, flood-seed count per run.
    keep_seeds: also store the seed set of every run in SEEDS[path] (the record's initial_failures when it has that key,
    which arrival-mode records do; otherwise the sites failed at hour 0, which is what a static record's seeds are)."""
    R = json.load(open(path)); T = np.full((len(R), N), np.inf); causes = collections.Counter(); seeds = []
    S = np.zeros((len(R), N), bool) if keep_seeds else None
    for i, r in enumerate(R):
        ft = r["fail_time_per_node"]
        T[i, [pos[n] for n in ft]] = list(ft.values())
        if keep_seeds:
            S[i, [pos[n] for n in (r["initial_failures"] if "initial_failures" in r else [n for n, t in ft.items() if t == 0])]] = True
        causes.update(r.get("cause_counts", {}))
        seeds.append(r["direct_failures"] if "direct_failures" in r else len(r["initial_failures"]) if "initial_failures" in r else sum(1 for t in ft.values() if t == 0))
    if keep_seeds:
        SEEDS[path] = S
    return T, causes, np.array(seeds), sorted(int(k[1:]) for k in R[0]["by_timestep"]) if "by_timestep" in R[0] else []


def ci(x):
    x = np.asarray(x, float)
    return float(x.mean()), float(1.96 * x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 1 else 0.0


def pair(storm, leg_path, jes_path, horizons=None, pairing_check=False, require_runs=None):
    TL, cl, sl, hz = load(leg_path, keep_seeds=pairing_check); TJ, cj, sj, _ = load(jes_path, keep_seeds=pairing_check)
    if require_runs is not None and (len(TL) != require_runs or len(TJ) != require_runs):
        sys.exit(f"STOP: {storm}: {len(TL)} previous-version runs and {len(TJ)} jesse3 runs, expected {require_runs} in both")
    n = min(len(TL), len(TJ)); TL, TJ = TL[:n], TJ[:n]
    hs = horizons or [h for h in hz if h > 0 or "arrival" in leg_path]
    out = {"storm": storm, "runs": n, "horizons": hs}
    p = failure_probability_vectorized(depth[storm], list(types)); p[w.ext] = 0.0
    st = [ip.sample_power_state(lib, join, storm, i) for i in range(n)]
    out.update(wet_sites=int((depth[storm] > 0).sum()), expected_seeds=float(p.sum()), power_exposure=float(p[is_power].sum()),
               jesse_state=float(np.mean([len(s.dead_nodes) for s in st])),
               jesse_state_staten=float(np.mean([sum(staten[pos[x]] for x in s.dead_nodes) for s in st])),
               jesse_state_before_peak=float(np.mean([sum(h < 0 for h in s.dead_hours.values()) for s in st])),
               mean_flood_seeds={"legacy": float(sl[:n].mean()), "jesse3": float(sj[:n].mean())})
    if pairing_check:
        # same flood draws in both versions: outside the 121 joined power nodes the seed set of run i must be the same set;
        # inside the join the jesse3 arm must have no flood seed at all
        SL, SJ = SEEDS.pop(leg_path)[:n], SEEDS.pop(jes_path)[:n]
        same = (SL[:, ~covered] == SJ[:, ~covered]).all(1)
        out["pairing"] = {"runs_with_identical_seeds_outside_join": int(same.sum()), "runs": n,
                          "jesse3_flood_seeds_inside_join": int(SJ[:, covered].sum()), "legacy_flood_seeds_inside_join_per_run": float(SL[:, covered].sum(1).mean())}
    out["failed_by"] = {}
    for h in hs:
        L, J = (TL <= h).sum(1), (TJ <= h).sum(1); m, e = ci(J - L)
        out["failed_by"][str(h)] = {"legacy": float(L.mean()), "jesse3": float(J.mean()), "change": m, "ci": e,
                                    "rel": float(m / L.mean()) if L.mean() else None, "sd_legacy": float(L.std(ddof=1)), "sd_jesse3": float(J.std(ddof=1)),
                                    "runs_higher": int((J > L).sum()), "runs_lower": int((J < L).sum()), "runs_equal": int((J == L).sum())}
    FL, FJ = TL <= 96, TJ <= 96
    out["by_system_96"] = {s: {"legacy": float(FL[:, sys_idx == k].sum(1).mean()), "jesse3": float(FJ[:, sys_idx == k].sum(1).mean())} for k, s in enumerate(SYS)}
    out["power_96"] = {name: {"legacy": float(FL[:, m].sum(1).mean()), "jesse3": float(FJ[:, m].sum(1).mean())}
                       for name, m in (("all", is_power), ("joined", is_power & covered), ("staten_island", is_power & staten), ("external", is_power & w.ext))}
    out["staten_island_96"] = {"legacy": float(FL[:, staten].sum(1).mean()), "jesse3": float(FJ[:, staten].sum(1).mean()), "sites": int(staten.sum())}
    out["elsewhere_96"] = {"legacy": float(FL[:, ~staten].sum(1).mean()), "jesse3": float(FJ[:, ~staten].sum(1).mean())}
    fl, fj = FL.mean(0), FJ.mean(0); dlt = fj - fl
    half = n // 2; noise = np.abs(FL[:half].mean(0) - FL[half:2 * half].mean(0)).mean() * 100      # two halves of the legacy arm: sampling noise reference
    out["site_change_96"] = {"mean_abs_points": float(np.abs(dlt).mean() * 100), "legacy_split_half_points": float(noise),
                             "mean_abs_points_power_joined": float(np.abs(dlt[is_power & covered]).mean() * 100),
                             "mean_signed_points_power_joined": float(dlt[is_power & covered].mean() * 100),
                             "sites_up_10pts": int((dlt > 0.10).sum()), "sites_down_10pts": int((dlt < -0.10).sum()),
                             "sites_up_10pts_staten": int(((dlt > 0.10) & staten).sum()),
                             "top_up": [(ids[i], round(float(fl[i]), 3), round(float(fj[i]), 3)) for i in np.argsort(-dlt)[:8]],
                             "top_down": [(ids[i], round(float(fl[i]), 3), round(float(fj[i]), 3)) for i in np.argsort(dlt)[:8]]}
    out["cause_counts_per_run"] = {"legacy": {k: v / n for k, v in cl.items()}, "jesse3": {k: v / n for k, v in cj.items()}}
    out["totals_96"] = {"legacy": (TL <= 96).sum(1).tolist(), "jesse3": (TJ <= 96).sum(1).tolist()}
    out["totals_6"] = {"legacy": (TL <= 6).sum(1).tolist(), "jesse3": (TJ <= 6).sum(1).tolist()}
    # runs grouped by how much of the grid is out in Jesse's run at the peak (project power nodes)
    k = np.array([len(x.dead_nodes) for x in st]); d6 = (TJ <= 6).sum(1) - (TL <= 6).sum(1); d96 = FJ.sum(1) - FL.sum(1)
    out["by_jesse_state"] = {name: {"runs": int(m.sum()), "change_6": float(d6[m].mean()) if m.any() else None, "change_96": float(d96[m].mean()) if m.any() else None,
                                    "legacy_96": float(FL.sum(1)[m].mean()) if m.any() else None}
                             for name, m in (("0", k == 0), ("1-5", (k >= 1) & (k <= 5)), ("6-19", (k >= 6) & (k <= 19)), ("20+", k >= 20))}
    out["jesse_state_per_run"] = k.tolist()
    out["corr_state_change_96"] = float(np.corrcoef(k, d96)[0, 1]) if k.std() > 0 and d96.std() > 0 else None
    # named substations: how often down, and by which route
    out["nodes"] = {}
    for nid in NAMED:
        i = pos[nid]; in_state = np.array([nid in x.dead_nodes for x in st])
        out["nodes"][nid] = {"depth_m": float(depth[storm][i]), "legacy_rule_probability": float(p[i]),
                             "legacy_down_by_6": float((TL[:, i] <= 6).mean()), "legacy_down_by_96": float((TL[:, i] <= 96).mean()),
                             # share of runs with a failure hour at or before 0: a flood seed in static records; in arrival
                             # records (hours relative to the peak, negative before it) it means down at or before the peak
                             "legacy_flood_seed": float((TL[:, i] <= 0).mean()),
                             "jesse3_down_by_6": float((TJ[:, i] <= 6).mean()), "jesse3_down_by_96": float((TJ[:, i] <= 96).mean()),
                             "jesse3_in_his_state": float(in_state.mean()), "jesse3_down_by_6_not_in_his_state": float(((TJ[:, i] <= 6) & ~in_state).mean())}
    return out



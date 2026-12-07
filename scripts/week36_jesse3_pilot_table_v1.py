"""Week 36: tables for the paired pilot, legacy power layer against Jesse's three-snapshot power state.

Reads the records written by scripts/week36_jesse3_pilot_driver_v1.py (campaign-format JSON, one file per storm and arm) and
writes, under --out:
  week36_jesse3_pilot_v1.json       every number below, per storm and arm
  week36_jesse3_by_storm_v1.csv     one row per storm: failed sites by 6 / 24 / 48 / 96 h in both arms, paired change

Definitions (used the same way in the results file):
  failed by h           number of sites with a failure hour <= h (hours after the storm peak), mean over runs
  change                jesse3 minus legacy, same run index in both arms (same flood and buffer draws); the interval is
                        mean +- 1.96 standard errors of the paired difference
  power exposure        expected number of direct power failures under the legacy flood rule (sum of the rule's probabilities)
  Jesse's state         power nodes of the project out in his run at the peak, mean over the runs used
  Staten Island         lat < 40.65 and lon < -74.03 (the simulator's own borough rule, multi_scenario_runner.summarize)

  python scripts/week36_jesse3_pilot_table_v1.py --root /tmp/week36_jesse3 --out analysis/week36_jesse3
"""
import argparse, collections, glob, json, os, sys
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(REPO); sys.path.insert(0, os.path.join(REPO, "src", "simulation")); sys.path.insert(0, os.path.join(REPO, "scripts")); sys.path.insert(0, REPO)
import week34_audit_common_v1 as C
import intra_power as ip
from fragility import failure_probability_vectorized

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--root", required=True); ap.add_argument("--out", default="analysis/week36_jesse3")
a = ap.parse_args()
root = os.path.abspath(a.root); os.makedirs(a.out, exist_ok=True)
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


def load(path):
    """-> failure hour per run and site (inf = never), cause counts summed, flood-seed count per run."""
    R = json.load(open(path)); T = np.full((len(R), N), np.inf); causes = collections.Counter(); seeds = []
    for i, r in enumerate(R):
        ft = r["fail_time_per_node"]
        T[i, [pos[n] for n in ft]] = list(ft.values())
        causes.update(r["cause_counts"])
        seeds.append(r["direct_failures"])
    return T, causes, np.array(seeds), sorted(int(k[1:]) for k in R[0]["by_timestep"])


def ci(x):
    x = np.asarray(x, float)
    return float(x.mean()), float(1.96 * x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 1 else 0.0


def pair(storm, leg_path, jes_path, horizons=None):
    TL, cl, sl, hz = load(leg_path); TJ, cj, sj, _ = load(jes_path)
    n = min(len(TL), len(TJ)); TL, TJ = TL[:n], TJ[:n]
    hs = horizons or [h for h in hz if h > 0 or "arrival" in leg_path]
    out = {"storm": storm, "runs": n, "horizons": hs}
    p = failure_probability_vectorized(depth[storm], list(types)); p[w.ext] = 0.0
    js = lib.resolve(storm); st = [ip.sample_power_state(lib, join, storm, i) for i in range(n)]
    out.update(wet_sites=int((depth[storm] > 0).sum()), expected_seeds=float(p.sum()), power_exposure=float(p[is_power].sum()),
               jesse_state=float(np.mean([len(s.dead_nodes) for s in st])),
               jesse_state_staten=float(np.mean([sum(staten[pos[x]] for x in s.dead_nodes) for s in st])),
               jesse_state_before_peak=float(np.mean([sum(h < 0 for h in s.dead_hours.values()) for s in st])),
               mean_flood_seeds={"legacy": float(sl[:n].mean()), "jesse3": float(sj[:n].mean())})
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
                             "legacy_flood_seed": float((TL[:, i] <= 0).mean()),
                             "jesse3_down_by_6": float((TJ[:, i] <= 6).mean()), "jesse3_down_by_96": float((TJ[:, i] <= 96).mean()),
                             "jesse3_in_his_state": float(in_state.mean()), "jesse3_down_by_6_not_in_his_state": float(((TJ[:, i] <= 6) & ~in_state).mean())}
    return out


def find(tier, mode, arm):
    return {os.path.basename(p)[len("cascade_results_nyc_"):-5]: p for p in glob.glob(os.path.join(root, tier, mode, arm, "cascade_results_nyc_*.json"))}


res = {"static": {}, "arrival": {}, "floor0": {}, "njnet": {}}
for tier in ("focus", "all"):
    L, J = find(tier, "static", "legacy"), find(tier, "static", "jesse3")
    for s in sorted(set(L) & set(J)):
        if os.path.exists(os.path.join(root, tier, "static", "jesse3", f"meta_{s}.json")) and os.path.exists(os.path.join(root, tier, "static", "legacy", f"meta_{s}.json")):
            res["static"][s] = dict(pair(s, L[s], J[s], H), tier=tier)
L, J = find("arrival", "arrival", "legacy"), find("arrival", "arrival", "jesse3")
for s in sorted(set(L) & set(J)):
    if os.path.exists(os.path.join(root, "arrival", "arrival", "jesse3", f"meta_{s}.json")):
        res["arrival"][s] = pair(s, L[s], J[s], [0, 6, 24, 48, 96, 144, 240, 360])
# floor 0 against floor 6 (both jesse3), and the New Jersey library against the base library (both jesse3)
J6 = find("focus", "static", "jesse3")
for key, arm in (("floor0", "jesse3_floor0"), ("njnet", "jesse3_njnet")):
    X = find("extra", "static", arm)
    for s in sorted(set(X) & set(J6)):
        if not os.path.exists(os.path.join(root, "extra", "static", arm, f"meta_{s}.json")):
            continue
        TA, _, _, _ = load(J6[s]); TB, _, _, _ = load(X[s]); n = min(len(TA), len(TB)); TA, TB = TA[:n], TB[:n]
        o = {"runs": n, "failed_by": {}}
        for h in H:
            A, B = (TA <= h).sum(1), (TB <= h).sum(1); m, e = ci(B - A)
            o["failed_by"][str(h)] = {"base": float(A.mean()), "variant": float(B.mean()), "change": m, "ci": e, "rel": float(m / A.mean())}
        o["runs_with_any_site_difference_96"] = int(((TA <= 96) != (TB <= 96)).any(1).sum())
        Lf = find("focus", "static", "legacy")
        if s in Lf:                                        # the same runs of the previous version, for scale
            TL0, _, _, _ = load(Lf[s]); TL0 = TL0[:n]
            o["against_legacy"] = {str(h): {"legacy": float((TL0 <= h).sum(1).mean()), "base_rel": float(((TA <= h).sum(1) - (TL0 <= h).sum(1)).mean() / (TL0 <= h).sum(1).mean()),
                                            "variant_rel": float(((TB <= h).sum(1) - (TL0 <= h).sum(1)).mean() / (TL0 <= h).sum(1).mean())} for h in H}
        if key == "njnet":
            nj = ip.load_power_library("data/external/jesse_power_3snap", library="three_snapshot", batch="tanmay_v1_njnet")
            o["runs_with_different_power_state"] = int(sum(ip.sample_power_state(lib, join, s, i).dead_hours != ip.sample_power_state(nj, join, s, i).dead_hours for i in range(n)))
        res[key][s] = o

C.dump(os.path.join(a.out, "week36_jesse3_pilot_v1.json"), {"script": "week36_jesse3_pilot_table_v1", "git_head": C.git_head(), "results": res})
rows = []
for s, r in res["static"].items():
    row = {"storm": s, "runs": r["runs"], "wet_sites": r["wet_sites"], "expected_seeds": round(r["expected_seeds"], 1), "power_exposure": round(r["power_exposure"], 2),
           "jesse_state": round(r["jesse_state"], 2), "jesse_state_staten": round(r["jesse_state_staten"], 2)}
    for h in H:
        f = r["failed_by"][str(h)]
        row.update({f"legacy_{h}h": round(f["legacy"], 1), f"jesse3_{h}h": round(f["jesse3"], 1), f"change_{h}h": round(f["change"], 1), f"ci_{h}h": round(f["ci"], 1),
                    f"rel_{h}h": round(f["rel"], 4) if f["rel"] is not None else ""})
    row.update(sd_legacy_96h=round(r["failed_by"]["96"]["sd_legacy"], 1), sd_jesse3_96h=round(r["failed_by"]["96"]["sd_jesse3"], 1))
    rows.append(row)
T = pd.DataFrame(rows).sort_values("expected_seeds"); T.to_csv(os.path.join(a.out, "week36_jesse3_by_storm_v1.csv"), index=False)
print(f"[written] {a.out}/week36_jesse3_by_storm_v1.csv  ({len(T)} storms)")

# ---- printed summary ---------------------------------------------------------------------------------------
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
if len(T):
    print("\n== static, all storms done so far (sorted by expected flood seeds) ==")
    print(T[["storm", "runs", "expected_seeds", "power_exposure", "jesse_state", "legacy_6h", "change_6h", "ci_6h", "rel_6h", "legacy_96h", "change_96h", "ci_96h", "rel_96h", "sd_legacy_96h", "sd_jesse3_96h"]].to_string(index=False))
    tot = {h: (sum(r["failed_by"][str(h)]["legacy"] for r in res["static"].values()), sum(r["failed_by"][str(h)]["jesse3"] for r in res["static"].values())) for h in H}
    print("\nsum over storms of mean failed sites, legacy -> jesse3:", {h: f"{l:.0f} -> {j:.0f} ({(j - l) / l:+.1%})" for h, (l, j) in tot.items()})
    bs = {s: (sum(r["by_system_96"][s]["legacy"] for r in res["static"].values()), sum(r["by_system_96"][s]["jesse3"] for r in res["static"].values())) for s in SYS}
    print("by system at 96 h, summed over storms:", {s: f"{l:.0f} -> {j:.0f} ({(j - l) / l:+.1%})" for s, (l, j) in bs.items()})
    si = (sum(r["staten_island_96"]["legacy"] for r in res["static"].values()), sum(r["staten_island_96"]["jesse3"] for r in res["static"].values()))
    el = (sum(r["elsewhere_96"]["legacy"] for r in res["static"].values()), sum(r["elsewhere_96"]["jesse3"] for r in res["static"].values()))
    print(f"Staten Island sites failed by 96 h: {si[0]:.0f} -> {si[1]:.0f}; elsewhere: {el[0]:.0f} -> {el[1]:.0f} ({(el[1] - el[0]) / el[0]:+.1%})")
for key in ("arrival", "floor0", "njnet"):
    for s, r in res[key].items():
        print(f"\n== {key}: {s} ({r['runs']} runs) ==")
        for h, f in r["failed_by"].items():
            a_, b_ = (f["legacy"], f["jesse3"]) if "legacy" in f else (f["base"], f["variant"])
            print(f"   by {int(h):+4d} h: {a_:8.1f} -> {b_:8.1f}   change {f['change']:+8.1f} +- {f['ci']:.1f}  ({f['rel']:+.1%})" if f["rel"] is not None else f"   by {h} h: {a_} -> {b_}")
        for k in ("runs_with_any_site_difference_96", "runs_with_different_power_state"):
            if k in r: print(f"   {k}: {r[k]}")

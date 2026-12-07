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
import argparse, glob, os, sys
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# the paired comparison of one storm, shared with the campaign table; importing it sets the working directory to the repository
from week36_jesse3_pairing_v1 import C, H, SYS, ci, ip, join, lib, load, pair

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--root", required=True); ap.add_argument("--out", default="analysis/week36_jesse3")
a = ap.parse_args()
root = os.path.abspath(a.root); os.makedirs(a.out, exist_ok=True)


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

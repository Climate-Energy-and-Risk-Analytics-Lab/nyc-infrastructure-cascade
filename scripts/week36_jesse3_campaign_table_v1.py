"""Week 36: the 1,000-run campaign, previous power layer against Jesse's three-snapshot power state, storm by storm.

Same paired comparison as the pilot table (scripts/week36_jesse3_pairing_v1.py: one definition for both), on the
campaign's raw records. One label mode per call; every storm of --scenarios must be present in both versions with
exactly --runs runs, or the script stops (no partial table).

  python scripts/week36_jesse3_campaign_table_v1.py --mode static \
      --legacy-dirs $SCRATCH/results/legacy_v1_n1000,$SCRATCH/results/gissr48_v1/static \
      --jesse3-dir $SCRATCH/results/jesse3_v1/static --out-dir $SCRATCH/results/jesse3_v1_tables
  python scripts/week36_jesse3_campaign_table_v1.py --mode arrival \
      --legacy-dirs $SCRATCH/results/dynamic_v1/arrival_h360,$SCRATCH/results/gissr48_v1/arrival_h360 \
      --jesse3-dir $SCRATCH/results/jesse3_v1/arrival_h360 --out-dir $SCRATCH/results/jesse3_v1_tables

Writes under --out-dir:
  parts/<mode>/<storm>.json                       one storm's full comparison, per-run totals included (resumable: a part
                                                  that exists for the same two input files is not recomputed)
  week36_jesse3_campaign_<mode>_v1.json           all storms without the per-run lists, plus the sums of the summary
  week36_jesse3_campaign_<mode>_by_storm_v1.csv   one row per storm
  week36_jesse3_campaign_<mode>_runs_v1.json      per-run totals by 6 h and 96 h, both versions (for figures)

Horizons: static 6, 24, 48, 96 h; arrival 0, 6, 24, 48, 96, 144, 240, 360 h after the peak.
Pairing: for every storm the flood seeds of run i outside the 121 joined power nodes must be the same set in both
versions, in every run; the count is reported per storm and a miss stops the script.
Prints "CAMPAIGN TABLE OK (<mode>, 71 storms, 1000 runs)" or exits 1.
"""
import argparse, json, os, sys, time
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from week36_jesse3_pairing_v1 import C, H, SYS, pair      # importing it sets the working directory to the repository

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--mode", required=True, choices=["static", "arrival"])
ap.add_argument("--legacy-dirs", required=True, help="comma list; the first folder that has the storm's record file is used")
ap.add_argument("--jesse3-dir", required=True)
ap.add_argument("--out-dir", required=True)
ap.add_argument("--scenarios", default="hpc/scenarios_jesse3_71.txt")
ap.add_argument("--runs", type=int, default=1000, help="runs every storm must have in both versions (smaller only for local tests)")
ap.add_argument("--storms", default="all", help="comma list for a local test; the verdict then says partial")
a = ap.parse_args()
t0 = time.time()
HZ = list(H) if a.mode == "static" else [0, 6, 24, 48, 96, 144, 240, 360]
storms_all = [l.strip() for l in open(a.scenarios) if l.strip()]
storms = storms_all if a.storms == "all" else [s.strip() for s in a.storms.split(",") if s.strip()]
leg_dirs = [d for d in a.legacy_dirs.split(",") if d]
out_dir = os.path.abspath(a.out_dir); parts = os.path.join(out_dir, "parts", a.mode); os.makedirs(parts, exist_ok=True)


def find_legacy(storm):
    for d in leg_dirs:
        fp = os.path.join(d, f"cascade_results_nyc_{storm}.json")
        if os.path.exists(fp):
            return fp
    return None


missing = [s for s in storms if find_legacy(s) is None or not os.path.exists(os.path.join(a.jesse3_dir, f"cascade_results_nyc_{s}.json"))]
if missing:
    sys.exit(f"STOP: {len(missing)} of {len(storms)} storms lack a record file in one version, e.g. {missing[:4]}")

res = {}
for k, s in enumerate(storms):
    lp, jp = find_legacy(s), os.path.join(a.jesse3_dir, f"cascade_results_nyc_{s}.json")
    if os.path.samefile(lp, jp):
        sys.exit(f"STOP: {s}: the two versions point at the same file {lp}")
    stamp = {"legacy_path": lp, "jesse3_path": jp, "legacy_bytes": os.path.getsize(lp), "jesse3_bytes": os.path.getsize(jp),
             "legacy_mtime": int(os.path.getmtime(lp)), "jesse3_mtime": int(os.path.getmtime(jp)), "runs": a.runs, "horizons": HZ}
    pf = os.path.join(parts, f"{s}.json")
    if os.path.exists(pf):
        old = json.load(open(pf))
        if old.get("inputs") == stamp:
            res[s] = old; print(f"[{k + 1}/{len(storms)}] {s}: part reused", flush=True); continue
    r = pair(s, lp, jp, HZ, pairing_check=True, require_runs=a.runs)
    r["inputs"] = stamp
    pr = r["pairing"]
    if pr["runs_with_identical_seeds_outside_join"] != pr["runs"] or pr["jesse3_flood_seeds_inside_join"] != 0:
        sys.exit(f"STOP: {s}: pairing broken: {pr}")
    C.dump(pf, r); res[s] = r
    f6, f96 = r["failed_by"]["6"], r["failed_by"]["96"]
    print(f"[{k + 1}/{len(storms)}] {s}: {r['runs']} runs paired {pr['runs_with_identical_seeds_outside_join']}/{pr['runs']} | by 6 h {f6['legacy']:.1f} -> {f6['jesse3']:.1f} "
          f"({f6['change']:+.1f} +- {f6['ci']:.1f}) | by 96 h {f96['legacy']:.1f} -> {f96['jesse3']:.1f} ({f96['change']:+.1f} +- {f96['ci']:.1f}) | "
          f"sd 96 h {f96['sd_legacy']:.0f} -> {f96['sd_jesse3']:.0f} | his state {r['jesse_state']:.2f} | {time.time() - t0:.0f} s", flush=True)

# ---- summary over storms -------------------------------------------------------------------------------------
order = sorted(res, key=lambda s: res[s]["expected_seeds"]); n = len(order)
thirds = {"small": order[: n // 3], "middle": order[n // 3: 2 * n // 3], "large": order[2 * n // 3:]}


def sums(group, h):
    l = sum(res[s]["failed_by"][str(h)]["legacy"] for s in group); j = sum(res[s]["failed_by"][str(h)]["jesse3"] for s in group)
    return {"legacy": l, "jesse3": j, "rel": (j - l) / l if l else None}


def pooled(group, h):
    """Paired change summed over the storms of the group, run i with run i: mean and 95 % half-width of the per-run sum.
    Storms share the fragility and buffer draws of run i, so the storm sums of one run are added before the spread is taken."""
    key = "totals_96" if h == 96 else "totals_6"
    d = np.sum([np.array(res[s][key]["jesse3"]) - np.array(res[s][key]["legacy"]) for s in group], axis=0)
    l = np.sum([np.array(res[s][key]["legacy"]) for s in group], axis=0)
    return {"change": float(d.mean()), "ci": float(1.96 * d.std(ddof=1) / np.sqrt(len(d))), "legacy": float(l.mean()),
            "rel": float(d.mean() / l.mean()), "rel_ci": float(1.96 * d.std(ddof=1) / np.sqrt(len(d)) / l.mean())}


summary = {"storms": n, "runs": a.runs, "mode": a.mode, "horizons": HZ,
           "all": {str(h): sums(order, h) for h in HZ},
           "all_paired": {str(h): pooled(order, h) for h in (6, 96)},
           "thirds": {name: {"storms": len(g), "failed_by": {str(h): sums(g, h) for h in HZ}, "paired": {str(h): pooled(g, h) for h in (6, 96)},
                             "sd_96": {"legacy": float(np.mean([res[s]["failed_by"]["96"]["sd_legacy"] for s in g])),
                                       "jesse3": float(np.mean([res[s]["failed_by"]["96"]["sd_jesse3"] for s in g]))},
                             "site_change_96_points": float(np.mean([res[s]["site_change_96"]["mean_abs_points"] for s in g])),
                             "legacy_split_half_96_points": float(np.mean([res[s]["site_change_96"]["legacy_split_half_points"] for s in g]))}
                      for name, g in thirds.items()},
           "by_system_96": {k: {"legacy": sum(res[s]["by_system_96"][k]["legacy"] for s in order), "jesse3": sum(res[s]["by_system_96"][k]["jesse3"] for s in order)} for k in SYS},
           "staten_island_96": {v: sum(res[s]["staten_island_96"][v] for s in order) for v in ("legacy", "jesse3")},
           "elsewhere_96": {v: sum(res[s]["elsewhere_96"][v] for s in order) for v in ("legacy", "jesse3")},
           "power_96": {name: {v: sum(res[s]["power_96"][name][v] for s in order) for v in ("legacy", "jesse3")} for name in ("all", "joined", "staten_island", "external")},
           "runs_paired": sum(res[s]["pairing"]["runs_with_identical_seeds_outside_join"] for s in order), "runs_total": sum(res[s]["pairing"]["runs"] for s in order),
           "storms_change_96": {"up_separable": sum(1 for s in order if res[s]["failed_by"]["96"]["change"] - res[s]["failed_by"]["96"]["ci"] > 0),
                                "down_separable": sum(1 for s in order if res[s]["failed_by"]["96"]["change"] + res[s]["failed_by"]["96"]["ci"] < 0),
                                "not_separable": sum(1 for s in order if abs(res[s]["failed_by"]["96"]["change"]) <= res[s]["failed_by"]["96"]["ci"])},
           "storms_change_6": {"up_separable": sum(1 for s in order if res[s]["failed_by"]["6"]["change"] - res[s]["failed_by"]["6"]["ci"] > 0),
                               "down_separable": sum(1 for s in order if res[s]["failed_by"]["6"]["change"] + res[s]["failed_by"]["6"]["ci"] < 0),
                               "not_separable": sum(1 for s in order if abs(res[s]["failed_by"]["6"]["change"]) <= res[s]["failed_by"]["6"]["ci"])}}
by_state = {}
for name in ("0", "1-5", "6-19", "20+"):
    rs = [(res[s]["by_jesse_state"][name]["runs"], res[s]["by_jesse_state"][name]["change_6"], res[s]["by_jesse_state"][name]["change_96"]) for s in order if res[s]["by_jesse_state"][name]["runs"]]
    tot = sum(r[0] for r in rs)
    by_state[name] = {"runs": tot, "share_of_runs": tot / (n * a.runs), "change_6": sum(r[0] * r[1] for r in rs) / tot if tot else None,
                      "change_96": sum(r[0] * r[2] for r in rs) / tot if tot else None}
summary["by_jesse_state"] = by_state

LISTS = ("totals_96", "totals_6", "jesse_state_per_run")
slim = {s: {k: v for k, v in r.items() if k not in LISTS} for s, r in res.items()}
partial = len(storms) != len(storms_all)
C.dump(os.path.join(out_dir, f"week36_jesse3_campaign_{a.mode}_v1.json"),
       {"script": "week36_jesse3_campaign_table_v1", "git_head": C.git_head(), "mode": a.mode, "runs": a.runs, "partial": partial,
        "legacy_dirs": leg_dirs, "jesse3_dir": a.jesse3_dir, "summary": summary, "results": slim})
C.dump(os.path.join(out_dir, f"week36_jesse3_campaign_{a.mode}_runs_v1.json"),
       {"mode": a.mode, "runs": a.runs, "storms": {s: {k: res[s][k] for k in LISTS} for s in order}})
rows = []
for s in order:
    r = res[s]
    row = {"storm": s, "runs": r["runs"], "wet_sites": r["wet_sites"], "expected_seeds": round(r["expected_seeds"], 1), "power_exposure": round(r["power_exposure"], 2),
           "jesse_state": round(r["jesse_state"], 2), "jesse_state_staten": round(r["jesse_state_staten"], 2)}
    for h in HZ:
        f = r["failed_by"][str(h)]
        row.update({f"legacy_{h}h": round(f["legacy"], 1), f"jesse3_{h}h": round(f["jesse3"], 1), f"change_{h}h": round(f["change"], 1), f"ci_{h}h": round(f["ci"], 1),
                    f"rel_{h}h": round(f["rel"], 4) if f["rel"] is not None else ""})
    row.update(sd_legacy_96h=round(r["failed_by"]["96"]["sd_legacy"], 1), sd_jesse3_96h=round(r["failed_by"]["96"]["sd_jesse3"], 1),
               site_change_96_points=round(r["site_change_96"]["mean_abs_points"], 3), legacy_split_half_96_points=round(r["site_change_96"]["legacy_split_half_points"], 3))
    rows.append(row)
pd.DataFrame(rows).to_csv(os.path.join(out_dir, f"week36_jesse3_campaign_{a.mode}_by_storm_v1.csv"), index=False)

pct = lambda x: "n/a" if x is None else f"{x:+.1%}"
print(f"\n== {a.mode}, {n} storms, {a.runs} runs each; previous version -> Jesse's layer ==")
print("sum over storms of mean failed sites:", ", ".join(f"by {h} h {v['legacy']:,.0f} -> {v['jesse3']:,.0f} ({pct(v['rel'])})" for h, v in ((h, summary['all'][str(h)]) for h in HZ)))
print("paired, all storms:", ", ".join(f"by {h} h {v['rel']:+.1%} +- {v['rel_ci']:.1%}" for h, v in summary["all_paired"].items()))
for name, t in summary["thirds"].items():
    print(f"  {name:<6} third ({t['storms']} storms): by 6 h {pct(t['failed_by']['6']['rel'])} (+- {t['paired']['6']['rel_ci']:.1%}), by 96 h {pct(t['failed_by']['96']['rel'])} (+- {t['paired']['96']['rel_ci']:.1%}); "
          f"sd by 96 h {t['sd_96']['legacy']:.0f} -> {t['sd_96']['jesse3']:.0f}; per-site change {t['site_change_96_points']:.2f} points (two halves of the previous version {t['legacy_split_half_96_points']:.2f})")
print("by system at 96 h:", ", ".join(f"{k} {v['legacy']:,.0f} -> {v['jesse3']:,.0f} ({(v['jesse3'] - v['legacy']) / v['legacy']:+.1%})" for k, v in summary["by_system_96"].items()))
print(f"Staten Island sites failed by 96 h: {summary['staten_island_96']['legacy']:,.0f} -> {summary['staten_island_96']['jesse3']:,.0f}; elsewhere {summary['elsewhere_96']['legacy']:,.0f} -> {summary['elsewhere_96']['jesse3']:,.0f}")
print("runs by project power nodes out in his run:", ", ".join(f"{k}: {v['share_of_runs']:.1%} of runs, change by 96 h {v['change_96']:+.0f}" for k, v in by_state.items() if v["runs"]))
print(f"storms whose change by 96 h is separable from zero: up {summary['storms_change_96']['up_separable']}, down {summary['storms_change_96']['down_separable']}, not separable {summary['storms_change_96']['not_separable']}")
print(f"pairing: {summary['runs_paired']:,} of {summary['runs_total']:,} runs have identical flood seeds outside the join")
print(f"wrote {out_dir}/week36_jesse3_campaign_{a.mode}_v1.json, _by_storm_v1.csv, _runs_v1.json in {time.time() - t0:.0f} s")
if partial:
    print(f"CAMPAIGN TABLE PARTIAL ({a.mode}, {n} of {len(storms_all)} storms): not the campaign result"); sys.exit(1)
print(f"CAMPAIGN TABLE OK ({a.mode}, {n} storms, {a.runs} runs)")

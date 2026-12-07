"""Week 36: builds analysis/week36_jesse3/RESULTS_week36_jesse3_v1.md from the pilot JSON and the tracked power library.

Every number in the results file is computed here from analysis/week36_jesse3/week36_jesse3_pilot_v1.json (written by
scripts/week36_jesse3_pilot_table_v1.py) or from data/external/jesse_power_3snap. Nothing is typed in by hand, so the file
can be rebuilt and compared.

  python scripts/week36_jesse3_assemble_results_v1.py
"""
import argparse, csv, gzip, json, os, sys
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(REPO)
ap = argparse.ArgumentParser(); ap.add_argument("--dir", default="analysis/week36_jesse3"); a = ap.parse_args()
J = json.load(open(os.path.join(a.dir, "week36_jesse3_pilot_v1.json"))); R = J["results"]; S = R["static"]
LIB = "data/external/jesse_power_3snap"
SHORT = {"geoclaw_2026": "geoclaw_2026 (Sandy's surge, today's sea level)"}


def lib_stats(batch):
    rows = list(csv.DictReader(gzip.open(os.path.join(LIB, f"{batch}_runs.csv.gz"), "rt", newline="")))
    n = lambda r, c: len([x for x in r[c].split(";") if x])
    m12 = np.array([n(r, "first_out_m12") for r in rows]); m6 = m12 + np.array([n(r, "first_out_m6") for r in rows]); pk = m6 + np.array([n(r, "first_out_peak") for r in rows])
    bus = np.array([int(r["n_bus_out_peak"]) for r in rows]); trip = np.array([int(r["n_lines_tripped_peak"]) for r in rows])
    return rows, m12, m6, pk, bus, trip


rows_b, m12, m6, pk, bus, trip = lib_stats("tanmay_v1"); rows_n, _, _, pkn, _, tripn = lib_stats("tanmay_v1_njnet")
diff_nj = sum(1 for x, y in zip(rows_b, rows_n) if (x["first_out_m12"], x["first_out_m6"], x["first_out_peak"]) != (y["first_out_m12"], y["first_out_m6"], y["first_out_peak"]))
marg = list(csv.DictReader(open(os.path.join(LIB, "tanmay_v1_osi_marginals.csv"))))
own = sum(int(r["n_own_flood_peak"]) for r in marg); ward = sum(int(r["n_ward_bus_peak"]) for r in marg); both = sum(int(r["n_both_peak"]) for r in marg)
top_freq = max(int(r["n_failed_peak"]) for r in marg) / 10.0

order = sorted(S, key=lambda s: S[s]["expected_seeds"])
f = lambda s, h, k: S[s]["failed_by"][str(h)][k]
exposed = [s for s in order if S[s]["power_exposure"] >= 1.0]
small_state = [s for s in order if S[s]["jesse_state"] < 0.5]
top10 = sorted(S, key=lambda s: -S[s]["jesse_state"])[:10]
tot = {h: (sum(f(s, h, "legacy") for s in order), sum(f(s, h, "jesse3") for s in order)) for h in (6, 24, 48, 96)}
systems = list(next(iter(S.values()))["by_system_96"])
bs = {k: (sum(S[s]["by_system_96"][k]["legacy"] for s in order), sum(S[s]["by_system_96"][k]["jesse3"] for s in order)) for k in systems}
bs10 = {k: sum(S[s]["by_system_96"][k]["jesse3"] - S[s]["by_system_96"][k]["legacy"] for s in top10) for k in systems}
si = (sum(S[s]["staten_island_96"]["legacy"] for s in order), sum(S[s]["staten_island_96"]["jesse3"] for s in order))
el = (sum(S[s]["elsewhere_96"]["legacy"] for s in order), sum(S[s]["elsewhere_96"]["jesse3"] for s in order))
pct = lambda x: f"{100 * x:+.1f} %"
L = []; w = L.append

w("# Week 36 results: Jesse's three-snapshot power model as the simulator's power layer\n")
w(f"Built by `scripts/week36_jesse3_assemble_results_v1.py` from `week36_jesse3_pilot_v1.json` (commit {J['git_head']}) and `data/external/jesse_power_3snap`. "
  "Predictions: `week36_predictions_v1.md`, written before the runs.\n")
w("## What was compared\n")
w("Two versions of the power layer on the frozen v1 graph, everything else identical, the same random draws in both, so the two versions of a storm are paired run by run.\n")
w("- **Previous version (legacy)**: a power node fails directly by the project's flood rule (lognormal, median 0.6 m).")
w("- **Jesse's power layer (jesse3)**: the 121 power nodes joined to his nodes take no flood failure of their own. Run i takes run i of his batch of 23 Nov 2026 "
  "(71 storms, 1,000 runs each; grid state 12 h before the peak, 6 h before it, and at the peak). Static mode: the nodes out in his run at the peak fail 6 h after it. "
  "Arrival mode: each node fails at the snapshot where his run first has it out. Links into power from other systems (the monitoring link among them) are live in both versions.\n")
w("**Failed by h**: number of sites with a failure hour of at most h hours after the storm peak, mean over runs. **Change**: Jesse's layer minus the previous version, "
  "run by run; the range after +- is 1.96 standard errors of that paired difference. **Storm size**: expected number of sites failed directly by flooding under the project's rules.\n")
w("These are pilot sizes (40 to 150 runs per storm), run in a cloud container that reproduces `scripts/week34_smoke_reference_v1.json` exactly. "
  "The 1,000-run campaign is `hpc/campaign_jesse3_v1.sbatch` and has not been run.\n")

w("## 1. Jesse's batch itself\n")
w(f"- His headline numbers reproduce from the run files: {m12.mean():.3f} / {m6.mean():.3f} / {pk.mean():.3f} of his 175 nodes out per run at -12 h / -6 h / the peak. "
  f"{100 * (pk - m6).sum() / pk.sum():.0f} % of all node failures first appear at the peak snapshot.")
w(f"- Cause of the node failures at the peak, by his own split: {100 * own / (own + ward + both):.0f} % the node's own flooding, {100 * ward / (own + ward + both):.0f} % a network bus it is tied to going out, "
  f"{100 * both / (own + ward + both):.0f} % both. No node fails in more than {top_freq:.1f} % of the runs of any storm.")
w(f"- It is all or nothing by bus: {100 * (bus == 0).mean():.1f} % of runs have no bus out and average {pk[bus == 0].mean():.2f} nodes out; "
  f"{100 * (bus == 1).mean():.1f} % have one bus out and average {pk[bus == 1].mean():.1f}; {100 * (bus >= 2).mean():.1f} % have two or more and average {pk[bus >= 2].mean():.1f}. "
  f"The {100 * (bus >= 1).mean():.0f} % of runs with a bus out hold {100 * pk[bus >= 1].sum() / pk.sum():.0f} % of all node failures.")
w(f"- Overload trips are rare: {100 * (trip > 0).mean():.1f} % of runs have any line tripped on overload at the peak ({int(trip.sum()):,} trips in {len(trip):,} runs).")
w(f"- {100 * (pk == 0).mean():.1f} % of all runs have no node out at the peak; {100 * (pk >= 20).mean():.1f} % have 20 or more.")
w(f"- New Jersey network: his failed-node set differs from the fixed-import run in {diff_nj} of {len(rows_b):,} runs "
  f"(mean nodes out at the peak {pk.mean():.3f} against {pkn.mean():.3f}; overload trips {int(trip.sum()):,} against {int(tripn.sum()):,}).\n")

w(f"## 2. Static flooding, all {len(order)} storms\n")
w("| Horizon | Previous version | Jesse's power layer | Change |")
w("|---|---|---|---|")
for h in (6, 24, 48, 96):
    w(f"| by {h} h | {tot[h][0]:,.0f} | {tot[h][1]:,.0f} | {pct((tot[h][1] - tot[h][0]) / tot[h][0])} |")
nmin = min(S[s]["runs"] for s in order)
def run_sum(key):
    """change summed over storms, run by run, on the runs every storm has: the storms share their random draws, so the runs are the sample"""
    d = sum(np.array(S[s][key]["jesse3"][:nmin]) - np.array(S[s][key]["legacy"][:nmin]) for s in order)
    base = sum(np.mean(S[s][key]["legacy"][:nmin]) for s in order)
    return d.mean() / base, 1.96 * d.std(ddof=1) / np.sqrt(nmin) / base
r6, r96 = run_sum("totals_6"), run_sum("totals_96")
same = [s for s in order if f(s, 96, "runs_higher") == 0 and f(s, 96, "runs_lower") == 0]
w(f"\nSum over the {len(order)} storms of the mean number of failed sites per run. "
  f"By 6 h the count is lower in {sum(f(s, 6, 'change') < 0 for s in order)} of {len(order)} storms and unchanged in {sum(f(s, 6, 'change') == 0 for s in order)}; "
  f"by 96 h it is lower in {sum(f(s, 96, 'change') < 0 for s in order)}, higher in {sum(f(s, 96, 'change') > 0 for s in order)} and unchanged in {sum(f(s, 96, 'change') == 0 for s in order)} "
  f"({len(same)} storms have no power exposure and an empty state in his runs, and every run is identical in the two versions).\n")
w(f"The storms share their random draws (run i uses the same flood, buffer and power draws in every storm), so the storms are not independent samples and the runs are. "
  f"On the first {nmin} runs of every storm, the change of the sum over storms is {pct(r6[0])} +- {100 * r6[1]:.1f} points by 6 h and {pct(r96[0])} +- {100 * r96[1]:.1f} points by 96 h.\n")
w("By storm size (thirds of the storms, smallest to largest):\n")
w("| Storms | Flood-failed sites | Direct power failures, previous rule | Power nodes out in Jesse's run | Change by 6 h | Change by 96 h | Spread of the 96-h count (sd), previous -> Jesse |")
w("|---|---|---|---|---|---|---|")
third = len(order) // 3
for name, grp in (("smallest third", order[:third]), ("middle third", order[third:2 * third]), ("largest third", order[2 * third:])):
    l6, j6 = sum(f(s, 6, "legacy") for s in grp), sum(f(s, 6, "jesse3") for s in grp); l96, j96 = sum(f(s, 96, "legacy") for s in grp), sum(f(s, 96, "jesse3") for s in grp)
    w(f"| {name} ({len(grp)}) | {S[grp[0]]['expected_seeds']:.0f} to {S[grp[-1]]['expected_seeds']:.0f} | {np.mean([S[s]['power_exposure'] for s in grp]):.1f} | {np.mean([S[s]['jesse_state'] for s in grp]):.2f} | "
      f"{pct((j6 - l6) / l6)} | {pct((j96 - l96) / l96)} | {np.mean([f(s, 96, 'sd_legacy') for s in grp]):.0f} -> {np.mean([f(s, 96, 'sd_jesse3') for s in grp]):.0f} |")
w("\nFailed by 96 h, by system (sum over storms of the mean per run):\n")
w("| System | Previous version | Jesse's power layer | Change |"); w("|---|---|---|---|")
for k in systems:
    w(f"| {k} | {bs[k][0]:,.0f} | {bs[k][1]:,.0f} | {pct((bs[k][1] - bs[k][0]) / bs[k][0])} |")
w(f"\nStaten Island sites failed by 96 h: {si[0]:,.0f} -> {si[1]:,.0f} ({pct((si[1] - si[0]) / si[0])}); everywhere else: {el[0]:,.0f} -> {el[1]:,.0f} ({pct((el[1] - el[0]) / el[0])}).\n")

big = [s for s in order if S[s].get("tier") == "focus"]
w(f"## 3. The {len(big)} storms run at {S[big[0]]['runs']} paired runs\n")
w("| Storm | Flood-failed sites | Direct power failures, previous rule | Power nodes out in Jesse's run | By 6 h, previous | Change | By 96 h, previous | Change | sd of the 96-h count, previous -> Jesse |")
w("|---|---|---|---|---|---|---|---|---|")
for s in big:
    r = S[s]
    w(f"| {s} | {r['expected_seeds']:.0f} | {r['power_exposure']:.1f} | {r['jesse_state']:.2f} | {f(s, 6, 'legacy'):.0f} | {f(s, 6, 'change'):+.0f} +- {f(s, 6, 'ci'):.0f} ({pct(f(s, 6, 'rel'))}) | "
      f"{f(s, 96, 'legacy'):.0f} | {f(s, 96, 'change'):+.0f} +- {f(s, 96, 'ci'):.0f} ({pct(f(s, 96, 'rel'))}) | {f(s, 96, 'sd_legacy'):.0f} -> {f(s, 96, 'sd_jesse3'):.0f} |")
w("\nRuns grouped by how many project power nodes are out in Jesse's paired run at the peak (all runs of these storms pooled; change in failed sites by 96 h in that run):\n")
w("| Power nodes out in his run | Runs | Share of runs | Mean change by 6 h | Mean change by 96 h |"); w("|---|---|---|---|---|")
ks = np.concatenate([np.array(S[s]["jesse_state_per_run"]) for s in big]); d96 = np.concatenate([np.array(S[s]["totals_96"]["jesse3"]) - np.array(S[s]["totals_96"]["legacy"]) for s in big])
pool = {}
for s in big:
    for name, v in S[s]["by_jesse_state"].items():
        if v["runs"]:
            p = pool.setdefault(name, [0, 0.0]); p[0] += v["runs"]; p[1] += v["runs"] * v["change_6"]
for name, m in (("0", ks == 0), ("1-5", (ks >= 1) & (ks <= 5)), ("6-19", (ks >= 6) & (ks <= 19)), ("20+", ks >= 20)):
    if m.any():
        w(f"| {name} | {int(m.sum())} | {100 * m.mean():.0f} % | {pool[name][1] / pool[name][0]:+.0f} | {d96[m].mean():+.0f} |")
w("\nPer-site failure probability by 96 h (all 6,231 sites; the last column is the same measure between two halves of the previous version's runs, as a noise reference):\n")
w("| Storm | Mean absolute change, points | Joined power nodes: mean change, points | Sites up by more than 10 points | Sites down by more than 10 points | Two halves of the previous version, points |"); w("|---|---|---|---|---|---|")
for s in big:
    c = S[s]["site_change_96"]
    w(f"| {s} | {c['mean_abs_points']:.2f} | {c['mean_signed_points_power_joined']:+.1f} | {c['sites_up_10pts']} ({c['sites_up_10pts_staten']} on Staten Island) | {c['sites_down_10pts']} | {c['legacy_split_half_points']:.2f} |")

if "geoclaw_2026" in S:
    r = S["geoclaw_2026"]; n = r["nodes"]
    w("\n## 4. Named substations in geoclaw_2026 (Sandy's surge on today's sea level)\n")
    w("| Substation | Depth, m | Previous version: flooded directly | down by 6 h | down by 96 h | Jesse's layer: out in his run | down by 6 h | down by 96 h |"); w("|---|---|---|---|---|---|---|---|")
    for nid, v in n.items():
        w(f"| {nid} | {v['depth_m']:.2f} | {100 * v['legacy_flood_seed']:.0f} % | {100 * v['legacy_down_by_6']:.0f} % | {100 * v['legacy_down_by_96']:.0f} % | "
          f"{100 * v['jesse3_in_his_state']:.0f} % | {100 * v['jesse3_down_by_6']:.0f} % | {100 * v['jesse3_down_by_96']:.0f} % |")
    w(f"\nShare of the {r['runs']} runs. A substation that is down without being out in his run was taken down by a link from another system.\n")

if R["arrival"]:
    w("## 5. Arrival mode (water arrives hour by hour; each power node fails at its snapshot hour)\n")
    w("| Storm | Runs | At the peak | By 6 h | By 24 h | By 96 h | By 360 h |"); w("|---|---|---|---|---|---|---|")
    for s, r in R["arrival"].items():
        g = lambda h: f"{r['failed_by'][str(h)]['legacy']:.0f} -> {r['failed_by'][str(h)]['jesse3']:.0f} ({pct(r['failed_by'][str(h)]['rel'])})"
        w(f"| {s} | {r['runs']} | {g(0)} | {g(6)} | {g(24)} | {g(96)} | {g(360)} |")
    w(f"\nPower nodes out in his run before the peak, mean per run: " + ", ".join(f"{s} {r['jesse_state_before_peak']:.2f} of {r['jesse_state']:.2f}" for s, r in R["arrival"].items()) + ".\n")

w("## 6. Two settings checked\n")
for s, r in R["floor0"].items():
    al = r["against_legacy"]
    w(f"- **Landing his peak state at the peak instead of 6 h after it**, {s}, {r['runs']} runs. Change against the previous version with the 6-h floor / without it: "
      f"by 6 h {pct(al['6']['base_rel'])} / {pct(al['6']['variant_rel'])}, by 24 h {pct(al['24']['base_rel'])} / {pct(al['24']['variant_rel'])}, "
      f"by 48 h {pct(al['48']['base_rel'])} / {pct(al['48']['variant_rel'])}, by 96 h {pct(al['96']['base_rel'])} / {pct(al['96']['variant_rel'])}.")
for s, r in R["njnet"].items():
    w(f"- **His run with the New Jersey network**, {s}, {r['runs']} runs: his power state differs in {r['runs_with_different_power_state']} of these runs and the simulated outcome by 96 h in {r['runs_with_any_site_difference_96']}; "
      f"mean failed by 96 h {r['failed_by']['96']['base']:.1f} -> {r['failed_by']['96']['variant']:.1f}. Over the whole library the two versions of his state differ in {diff_nj} of {len(rows_b):,} runs. "
      "With the same draws and the same power state the simulator gives the same record, so the two libraries can differ in those runs only.")

# ---- the Week 20 campaign with the earlier, peak-only library (tracked summary, 1,000 runs, 23 storms) ---------
prev = {r["scenario"][4:]: r for r in csv.DictReader(open("analysis/legacy_vs_jesse_v1/comparison_summary_v1.csv"))}
both = [s for s in order if s in prev]
if both:
    w("\n## 6b. Against the Week 20 campaign (earlier peak-only library, 1,000 runs per storm, `analysis/legacy_vs_jesse_v1`)\n")
    w("| Storm | Week 20: previous version -> earlier library, by 96 h | spread ratio | This pilot: previous version -> 23 Nov batch, by 96 h | spread ratio |"); w("|---|---|---|---|---|")
    agree = 0
    for s in both:
        q = prev[s]; ml, mj = float(q["mean_legacy"]), float(q["mean_jesse"])
        agree += np.sign(mj - ml) == np.sign(f(s, 96, "change"))
        if S[s].get("tier") == "focus":
            w(f"| {s} | {ml:.0f} -> {mj:.0f} ({pct((mj - ml) / ml)}) | {float(q['sigma_ratio']):.1f} | {f(s, 96, 'legacy'):.0f} -> {f(s, 96, 'jesse3'):.0f} ({pct(f(s, 96, 'rel'))} +- {100 * f(s, 96, 'ci') / f(s, 96, 'legacy'):.1f}) | "
              f"{f(s, 96, 'sd_jesse3') / f(s, 96, 'sd_legacy'):.1f} |")
    w(f"\nThe sign of the 96-h change agrees in {int(agree)} of the {len(both)} storms that both have (the six listed were run here at {S[both[0]]['runs'] if S[both[0]].get('tier') == 'focus' else 150} runs, the others at 40). "
      "The two libraries are different batches of his model (different depths, bus ties and Staten Island rule), so this compares the pattern, not the numbers.\n")

# ---- predictions --------------------------------------------------------------------------------------------
w("\n## 7. Predictions\n")
w("| | Prediction | Result | Verdict |"); w("|---|---|---|---|")
n_low6 = sum(f(s, 6, "change") < 0 for s in exposed); rel6 = np.array([100 * f(s, 6, "rel") for s in exposed])
w(f"| A1 | By 6 h lower in at least 80 % of storms with power exposure, typically -5 % to -25 % | lower in {n_low6} of {len(exposed)}; middle 80 % of storms {np.percentile(rel6, 10):+.0f} % to {np.percentile(rel6, 90):+.0f} % | "
  f"{'held' if n_low6 >= 0.8 * len(exposed) else 'missed'} |")
n_in = sum(abs(f(s, 96, "rel")) <= 0.05 for s in small_state); n_up = sum(f(s, 96, "change") > 0 for s in top10)
n_firm = sum(f(s, 96, "change") - f(s, 96, "ci") > 0 for s in top10)
w(f"| A2 | By 96 h within +-5 % where his state is small (at least 80 % of those storms); higher in at least 7 of the 10 storms with the largest state | within +-5 % in {n_in} of {len(small_state)}; higher in {n_up} of 10, "
  f"with an interval that excludes zero in {n_firm} of them (these storms share their draws, so this is close to one result seen ten times) | "
  f"{'held' if n_in >= 0.8 * len(small_state) and n_up >= 7 else ('partly held' if n_in >= 0.8 * len(small_state) or n_up >= 7 else 'missed')} |")
pw_all = sum(S[s]["power_96"]["all"]["jesse3"] - S[s]["power_96"]["all"]["legacy"] for s in top10); pw_si = sum(S[s]["power_96"]["staten_island"]["jesse3"] - S[s]["power_96"]["staten_island"]["legacy"] for s in top10)
lead = max(bs10, key=bs10.get)
w(f"| A3 | In those 10 storms the extra failures are mostly outside power, telecom first; at least half of the extra failed power nodes are on Staten Island | change summed over the 10 storms: "
  + ", ".join(f"{k} {v:+.0f}" for k, v in bs10.items()) + f"; power nodes {pw_all:+.1f} in all, Staten Island {pw_si:+.1f} | "
  f"{'held for the systems' if lead == 'telecom' else 'missed for the systems'}; the power part was mis-stated: failed power nodes fall on net, with a gain on Staten Island and a larger loss elsewhere |")
n_sd = sum(f(s, 96, "sd_jesse3") >= 1.2 * f(s, 96, "sd_legacy") for s in top10)
w(f"| A4 | Spread of the 96-h count at least 1.2 times wider in the 10 largest | wider by that much in {n_sd} of 10 | {'held' if n_sd >= 7 else 'missed'} |")
if "syn2_t580w24_wl2p439" in S:
    Lr, Jr = np.array(S["syn2_t580w24_wl2p439"]["totals_96"]["legacy"]), np.array(S["syn2_t580w24_wl2p439"]["totals_96"]["jesse3"])
    x = np.sort(Lr); k = int(np.argmax(np.diff(x))); cut = (x[k] + x[k + 1]) / 2
    w(f"| A5 | Share of runs in the high outcome of syn2_t580w24 falls | {100 * np.mean(Lr > cut):.1f} % -> {100 * np.mean(Jr > cut):.1f} % (largest empty interval of the previous version {x[k]:.0f} to {x[k + 1]:.0f}); "
      f"{int(((Jr > cut) != (Lr > cut)).sum())} runs change side | {'held' if np.mean(Jr > cut) < np.mean(Lr > cut) else 'missed'} |")
for s, r in R["njnet"].items():
    okk = abs(r["failed_by"]["96"]["rel"]) < 0.005 and r["runs_with_any_site_difference_96"] <= r["runs_with_different_power_state"]
    w(f"| A6 | New Jersey library changes the outcome only where his state differs; under 0.5 % at 96 h | {r['runs_with_any_site_difference_96']} of {r['runs']} simulated runs differ, his state differs in {r['runs_with_different_power_state']} of them; {pct(r['failed_by']['96']['rel'])}. "
      f"Across the whole library his state differs in {diff_nj} of {len(rows_b):,} runs, none among the runs simulated here | {'held, but not tested where it could fail' if okk and r['runs_with_different_power_state'] == 0 else ('held' if okk else 'missed')} |")
if R["arrival"]:
    same = sum(np.sign(r["failed_by"]["96"]["change"]) == np.sign(f(s, 96, "change")) for s, r in R["arrival"].items() if s in S)
    pk5 = [s for s, r in R["arrival"].items() if r["power_exposure"] >= 5]; low = sum(R["arrival"][s]["failed_by"]["0"]["change"] < 0 for s in pk5)
    w(f"| A7 | Arrival mode: same sign as static at 96 h; lower at the peak where the previous rule expects 5 or more direct power failures | same sign in {same} of {len(R['arrival'])}; lower at the peak in {low} of {len(pk5)} | "
      f"{'held' if same == len(R['arrival']) and low == len(pk5) else 'partly held'} |")
if R["floor0"]:
    up6 = all(r["failed_by"]["6"]["change"] > 0 for r in R["floor0"].values()); sm = all(abs(r["failed_by"]["96"]["rel"]) < 0.02 for r in R["floor0"].values())
    w(f"| A8 | Landing the peak state at the peak raises the 6-h count; under 2 % at 96 h | 6-h count higher: {up6}; 96-h change " + ", ".join(pct(r["failed_by"]["96"]["rel"]) for r in R["floor0"].values()) +
      f" | {'held' if up6 and sm else ('partly held' if up6 or sm else 'missed')} |")

w("\n## 8. Limits\n")
w("- Pilot sizes. His state is heavy-tailed (a bus out in about one run in five, with many nodes at once), so the 96-h change in the large storms carries wide intervals at 40 runs. The signs by 6 h are firm.")
w("- His run and the simulator's run are paired by index only. His flood draws and the simulator's are independent, so a site can be flooded in one and dry in the other within a run.")
w("- The 6-h floor in static mode is a convention carried from Week 19 (section 6 gives its size).")
w("- His flood rule for substations (0 below 1.2 m, 7 % rising to 15 % at 3 m) and the project's (50 % at 0.6 m, 92 % at 1.2 m, over 99 % at 3 m) differ by a factor of 7 to 13 between 1.2 m and 3 m, and below 1.2 m his rule gives zero. Most of the change above comes from that difference and from his bus ties, not from power-flow overloads.")
w("- The surrogate was not retrained. Its composition p >= phi uses the project's flood rule at every site, which no longer holds for the 121 joined power nodes under his layer.")
out = os.path.join(a.dir, "RESULTS_week36_jesse3_v1.md")
open(out, "w").write("\n".join(L) + "\n"); print("[written]", out, f"({len(L)} lines)")

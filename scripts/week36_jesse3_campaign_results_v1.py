"""Week 36: builds analysis/week36_jesse3/RESULTS_week36_campaign_v1.md from the files the Torch chains wrote
(hpc/week36_collect_v1.sh brings them to analysis/week36_jesse3/campaign and analysis/week36_jesse3/surrogate).

Every number in the results file is computed here from those JSON files, the pilot JSON, and the poster surrogate's
tracked scores (data/hpc_results_aug2026/gnn_fragility_numbers_v1). Nothing is typed in by hand. The predictions of
analysis/week36_jesse3/week36_predictions_campaign_v1.md (C1-C8, S1-S7) are scored here by rule, held or missed.

  python scripts/week36_jesse3_campaign_results_v1.py [--dir analysis/week36_jesse3] [--allow-partial]
"""
import argparse, json, os, sys
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(REPO)
ap = argparse.ArgumentParser()
ap.add_argument("--dir", default="analysis/week36_jesse3")
ap.add_argument("--allow-partial", action="store_true", help="write what exists (local tests); the file then says it is partial")
ap.add_argument("--out", default=None)
a = ap.parse_args()
CD, SD = os.path.join(a.dir, "campaign"), os.path.join(a.dir, "surrogate", "numbers")
POSTER = "data/hpc_results_aug2026/gnn_fragility_numbers_v1"
ARM = "a1a_lognormal_l1"
CELLS = {"static": "static_plain", "arrival": "arrival_timing"}
SYS_NAMES = ("power", "telecom", "hospital", "subway", "water", "fuel")
missing = []


def jload(path, need=True):
    if os.path.exists(path):
        return json.load(open(path))
    if need:
        missing.append(path)
    return None


camp = {m: jload(os.path.join(CD, f"week36_jesse3_campaign_{m}_v1.json")) for m in CELLS}
targ = {m: jload(os.path.join(CD, f"week36_jesse3_targets_{m}_v1.json")) for m in CELLS}
meta = jload(os.path.join(CD, "week36_jesse3_label_run_meta_v1.json"))
pilot = jload(os.path.join(a.dir, "week36_jesse3_pilot_v1.json"))
num = {}
for m, cell in CELLS.items():
    for kind, root in (("poster", POSTER), ("asis", SD), ("retrained", SD)):
        for seed in (1, 2):
            name = f"e2e_{ARM}_{cell}_s{seed}.json" if kind == "poster" else f"{kind}_e2e_{ARM}_{cell}_s{seed}.json"
            num[(m, kind, seed)] = jload(os.path.join(root, name))
if missing and not a.allow_partial:
    sys.exit("STOP: missing result files (use --allow-partial only for a local test):\n  " + "\n  ".join(missing))

L = []
w = L.append
pct = lambda x, d=1: "n/a" if x is None else f"{100 * x:+.{d}f} %"
rel = lambda l, j: (j - l) / l if l else None
verdicts = {}


def verdict(key, held, text):
    verdicts[key] = (held, text)


w("# Week 36: the 1,000-run campaign with Jesse's power layer, and the surrogate against it")
w("")
w(f"Built by `scripts/week36_jesse3_campaign_results_v1.py` from `{CD}/`, `{os.path.dirname(SD)}/` and the poster surrogate's tracked scores in `{POSTER}/`. "
  "Predictions were committed before any of these runs (`week36_predictions_campaign_v1.md`); they are scored at the end.")
if missing:
    w("")
    w(f"**PARTIAL: {len(missing)} input files are missing; this file is a test build, not the result.**")
w("")

# ---------------------------------------------------------------- 1. what ran
w("## 1. What ran")
w("")
for m in CELLS:
    c = camp[m]
    if not c:
        continue
    s = c["summary"]
    w(f"- **{m}**: {s['storms']} storms, {s['runs']:,} runs each, previous power layer against Jesse's, same run index in both. "
      f"Flood seeds outside the 121 joined power nodes are the same set in {s['runs_paired']:,} of {s['runs_total']:,} runs; inside the join Jesse's arm has none.")
for m in CELLS:
    t = targ[m]
    if t:
        ok = sum(1 for r in t["rows"] if r.get("pass"))
        w(f"- Surrogate targets, {m}: {ok} of {t['storms_in_split']} storms pass the four checks (recount, seed shares equal to the previous targets outside the join, his state present, shares valid).")
if meta:
    for d, label in (("static", "static"), ("arrival_h360", "arrival")):
        src = {}
        for s_, mm in meta.get(d, {}).items():
            k = "frozen campaign's depth file" if str(mm.get("depth_source", "")).startswith("temp_nodes") else "tracked depth table"
            src[k] = src.get(k, 0) + 1
        secs = [mm.get("seconds", 0) for mm in meta.get(d, {}).values()]
        if secs:
            w(f"- Label runs, {label}: {len(secs)} storms; depths from " + ", ".join(f"the {k} for {v}" for k, v in sorted(src.items())) + f"; {np.median(secs) / 60:.0f} min per storm (median), {max(secs) / 60:.0f} min at most.")
w("")

# ---------------------------------------------------------------- 2. the campaign
w("## 2. What changes in the simulator at 1,000 runs")
w("")
for m in CELLS:
    c = camp[m]
    if not c:
        continue
    s = c["summary"]; hz = s["horizons"]
    w(f"### {m.capitalize()} labels")
    w("")
    w("Mean failed sites, summed over the storms:")
    w("")
    w("| by (h after the peak) | previous version | Jesse's layer | change |"); w("|---|---|---|---|")
    for h in hz:
        v = s["all"][str(h)]
        extra = f" (+- {100 * s['all_paired'][str(h)]['rel_ci']:.1f} points, run-paired)" if str(h) in s["all_paired"] else ""
        w(f"| {h} | {v['legacy']:,.0f} | {v['jesse3']:,.0f} | {pct(v['rel'])}{extra} |")
    w("")
    w("By storm size (thirds by expected flood seeds):")
    w("")
    w("| third | storms | by 6 h | by 96 h | spread of failed-by-96 h across runs (sd), previous -> Jesse's | per-site change at 96 h (points) | two halves of the previous version (points) |"); w("|---|---|---|---|---|---|---|")
    for name in ("small", "middle", "large"):
        t = s["thirds"][name]
        w(f"| {name} | {t['storms']} | {pct(t['failed_by']['6']['rel'])} (+- {100 * t['paired']['6']['rel_ci']:.1f}) | {pct(t['failed_by']['96']['rel'])} (+- {100 * t['paired']['96']['rel_ci']:.1f}) | "
          f"{t['sd_96']['legacy']:.0f} -> {t['sd_96']['jesse3']:.0f} | {t['site_change_96_points']:.2f} | {t['legacy_split_half_96_points']:.2f} |")
    w("")
    w("By system at 96 h: " + ", ".join(f"{k} {pct(rel(v['legacy'], v['jesse3']))}" for k, v in s["by_system_96"].items()) + ".")
    si, el = s["staten_island_96"], s["elsewhere_96"]
    w(f"Staten Island sites failed by 96 h: {si['legacy']:,.0f} -> {si['jesse3']:,.0f}; everywhere else {el['legacy']:,.0f} -> {el['jesse3']:,.0f} ({pct(rel(el['legacy'], el['jesse3']))}).")
    bs = s["by_jesse_state"]
    w("Runs grouped by how many project power nodes are out in his run at the peak: " +
      "; ".join(f"{k} nodes, {100 * v['share_of_runs']:.1f} % of runs, {v['change_96']:+.0f} sites by 96 h" for k, v in bs.items() if v["runs"]) + ".")
    sc = s["storms_change_96"]; s6 = s["storms_change_6"]
    w(f"Storm by storm, the change is separable from zero (95 %) in: by 6 h, {s6['down_separable']} down, {s6['up_separable']} up, {s6['not_separable']} neither; "
      f"by 96 h, {sc['down_separable']} down, {sc['up_separable']} up, {sc['not_separable']} neither.")
    w("")

# predictions C
cs = camp["static"]["summary"] if camp["static"] else None
if cs:
    v6 = cs["all"]["6"]["rel"]; v96 = cs["all"]["96"]["rel"]
    verdict("C1", -0.22 <= v6 <= -0.15, f"by 6 h {pct(v6)} (predicted -15 to -22 %)")
    verdict("C2", -0.01 <= v96 <= 0.07, f"by 96 h {pct(v96)} (predicted -1 to +7 %)")
    sm, lg = cs["thirds"]["small"]["failed_by"]["96"]["rel"], cs["thirds"]["large"]["failed_by"]["96"]["rel"]
    verdict("C3", abs(sm) <= 0.02 and 0.03 <= lg <= 0.12, f"smallest third {pct(sm)} (predicted within +-2 %), largest third {pct(lg)} (predicted +3 to +12 %)")
    r = cs["thirds"]["large"]["sd_96"]["jesse3"] / cs["thirds"]["large"]["sd_96"]["legacy"]
    verdict("C4", r >= 3, f"largest third: spread {cs['thirds']['large']['sd_96']['legacy']:.0f} -> {cs['thirds']['large']['sd_96']['jesse3']:.0f}, ratio {r:.1f} (predicted at least 3)")
    b = {k: rel(v["legacy"], v["jesse3"]) for k, v in cs["by_system_96"].items()}
    ok5 = -0.20 <= b["power"] <= -0.10 and -0.20 <= b["subway"] <= -0.10 and 0.02 <= b["telecom"] <= 0.09 and 0.06 <= b["fuel"] <= 0.17
    verdict("C5", ok5, f"power {pct(b['power'])} (-10 to -20), subway {pct(b['subway'])} (-10 to -20), telecom {pct(b['telecom'])} (+2 to +9), fuel {pct(b['fuel'])} (+6 to +17)")
    if camp["arrival"]:
        ar = camp["arrival"]["summary"]["all"]; a6, a96 = ar["6"]["rel"], ar["96"]["rel"]
        verdict("C6", np.sign(a6) == np.sign(v6) and np.sign(a96) == np.sign(v96), f"arrival by 6 h {pct(a6)}, by 96 h {pct(a96)}; static {pct(v6)}, {pct(v96)}")
    if pilot:
        ps = pilot["results"]["static"]; inside, rows = 0, []
        for s_, r_ in ps.items():
            if r_["runs"] == 150 and s_ in camp["static"]["results"]:
                f = r_["failed_by"]["96"]; now = camp["static"]["results"][s_]["failed_by"]["96"]["change"]
                hit = f["change"] - f["ci"] <= now <= f["change"] + f["ci"]; inside += hit
                rows.append((s_, f["change"], f["ci"], now, camp["static"]["results"][s_]["failed_by"]["96"]["ci"], hit))
        verdict("C7", inside >= 6, f"{inside} of {len(rows)} storms inside the pilot's interval (predicted at least 6 of 8)")
        w("### The pilot against the campaign, the eight storms run at 150 runs (change in failed sites by 96 h)")
        w("")
        w("| storm | pilot, 150 runs | campaign, 1,000 runs | inside the pilot's interval |"); w("|---|---|---|---|")
        for s_, pc, pe, nc, ne, hit in sorted(rows, key=lambda r: r[3]):
            w(f"| {s_} | {pc:+.0f} +- {pe:.0f} | {nc:+.0f} +- {ne:.0f} | {'yes' if hit else 'no'} |")
        w("")
ok8 = all(targ[m] and targ[m]["pass"] and all(r.get("seed_sites_differing_outside_join") == 0 for r in targ[m]["rows"]) for m in CELLS)
if all(targ.values()):
    verdict("C8", ok8, "seed shares outside the join identical to the previous targets in " + ", ".join(f"{sum(1 for r in targ[m]['rows'] if r.get('T2'))} of {len(targ[m]['rows'])} storms ({m})" for m in CELLS))

# ---------------------------------------------------------------- 3. the surrogate
w("## 3. The surrogate against the new labels")
w("")
w("Arm `a1a_lognormal_l1`, 50 training / 7 validation / 13 test storms, two seeds; all numbers are means over the 13 test storms and the two seeds. "
  "Error = mean |p - simulator share| in points. \"As it is\" = the poster checkpoints, not retrained. \"Retrained\" = same code and command line, new targets.")
w("")


def agg(m, kind, fn):
    vals = [fn(num[(m, kind, s)]) for s in (1, 2) if num[(m, kind, s)]]
    return (float(np.mean(vals)), [float(v) for v in vals]) if vals else (None, [])


def per_test(r, block, key, k=-1):
    t = r["test_per_scenario"]
    return float(np.mean([t[s][block][key][k] for s in t if key in t[s][block]])) if all(key in t[s][block] for s in t) else float("nan")


S = {}
for m in CELLS:
    if not any(num[(m, k, 1)] for k in ("asis", "retrained")):
        continue
    w(f"### {m.capitalize()} labels")
    w("")
    w("| | error at 96 h, all sites | at the 121 joined power nodes | at the other sites | two halves of the simulator | flood rule alone | rank correlation at 96 h | count error at 96 h |"); w("|---|---|---|---|---|---|---|---|")
    for kind, label in (("poster", "poster surrogate against the previous labels"), ("asis", "as it is, against the new labels"), ("retrained", "retrained, against the new labels")):
        mae, per = agg(m, kind, lambda r: 100 * per_test(r, "model", "mae_all_per_t"))
        if mae is None:
            continue
        jn = agg(m, kind, lambda r: 100 * per_test(r, "model", "mae_joined_power_per_t"))[0] if kind != "poster" else None
        ot = agg(m, kind, lambda r: 100 * per_test(r, "model", "mae_not_joined_per_t"))[0] if kind != "poster" else None
        fl = agg(m, kind, lambda r: 100 * per_test(r, "floor_split_half", "mae_all_per_t"))[0]
        b0 = agg(m, kind, lambda r: 100 * per_test(r, "b0_fragility", "mae_all_per_t"))[0]
        sp = agg(m, kind, lambda r: per_test(r, "model", "spearman_per_t"))[0]
        ce = agg(m, kind, lambda r: 100 * per_test(r, "model", "count_err_per_t"))[0]
        S[(m, kind)] = {"mae": mae, "per_seed": per, "joined": jn, "other": ot, "floor": fl, "b0": b0, "spearman": sp, "count": ce}
        f = lambda x, d=2: "n/a" if x is None or x != x else f"{x:.{d}f}"
        w(f"| {label} | {f(mae)} ({', '.join(f(p) for p in per)}) | {f(jn)} | {f(ot)} | {f(fl)} | {f(b0, 1)} | {f(sp, 3)} | {f(ce, 1)} % |")
    w("")
    for kind, label in (("asis", "as it is"), ("retrained", "retrained")):
        if not num[(m, kind, 1)]:
            continue
        by_t = {nt: agg(m, kind, lambda r, nt=nt: 100 * per_test(r, "model", f"mae_type_{nt}_per_t"))[0] for nt in SYS_NAMES}
        w(f"Error at 96 h by system, {label}: " + ", ".join(f"{nt} {v:.2f}" for nt, v in by_t.items()) + ".")
    heads = [num[(m, "retrained", s)]["fragility_params"] for s in (1, 2) if num[(m, "retrained", s)]]
    ph = [num[(m, "poster", s)]["fragility_params"] for s in (1, 2) if num[(m, "poster", s)]]
    if heads:
        med = lambda hh, nt: " / ".join("%.2f" % h[nt]["median"] for h in hh)
        w("Learned flood curves (median in m, seed 1 / seed 2; poster values in brackets): " +
          ", ".join("%s %s (%s)" % (nt, med(heads, nt), med(ph, nt)) for nt in SYS_NAMES) + ".")
        S[(m, "heads")] = heads; S[(m, "poster_heads")] = ph
    if num[(m, "retrained", 1)]:
        t = num[(m, "retrained", 1)]["test_per_scenario"]; t2 = num[(m, "retrained", 2)]["test_per_scenario"] if num[(m, "retrained", 2)] else t
        ta = num[(m, "asis", 1)]["test_per_scenario"] if num[(m, "asis", 1)] else None
        w("")
        w("| test storm | level (m) | as it is | retrained | at joined power nodes, retrained | two halves of the simulator |"); w("|---|---|---|---|---|---|")
        for s_ in sorted(t, key=lambda s: t[s]["level_m"] or 0):
            g = lambda tt, blk, key: 100 * tt[s_][blk][key][-1]
            asis = "n/a" if ta is None else f"{(g(ta, 'model', 'mae_all_per_t') + g(num[(m, 'asis', 2)]['test_per_scenario'], 'model', 'mae_all_per_t')) / 2:.2f}" if num[(m, "asis", 2)] else f"{g(ta, 'model', 'mae_all_per_t'):.2f}"
            w(f"| {s_} | {t[s_]['level_m']:.2f} | {asis} | {(g(t, 'model', 'mae_all_per_t') + g(t2, 'model', 'mae_all_per_t')) / 2:.2f} | "
              f"{(g(t, 'model', 'mae_joined_power_per_t') + g(t2, 'model', 'mae_joined_power_per_t')) / 2:.2f} | {g(t, 'floor_split_half', 'mae_all_per_t'):.2f} |")
    w("")

# predictions S
if ("static", "asis") in S and ("arrival", "asis") in S:
    verdict("S1", 2.5 <= S[("static", "asis")]["mae"] <= 5 and 3.5 <= S[("arrival", "asis")]["mae"] <= 6.5,
            f"as it is: static {S[('static', 'asis')]['mae']:.2f} points (predicted 2.5 to 5), arrival {S[('arrival', 'asis')]['mae']:.2f} (predicted 3.5 to 6.5)")
if ("static", "retrained") in S and ("arrival", "retrained") in S:
    verdict("S2", 1.0 <= S[("static", "retrained")]["mae"] <= 2.0 and 2.8 <= S[("arrival", "retrained")]["mae"] <= 4.5,
            f"retrained: static {S[('static', 'retrained')]['mae']:.2f} points (predicted 1.0 to 2.0), arrival {S[('arrival', 'retrained')]['mae']:.2f} (predicted 2.8 to 4.5)")
if ("static", "retrained") in S and ("static", "asis") in S:
    r = S[("static", "retrained")]["mae"] / S[("static", "asis")]["mae"]
    verdict("S3", r < 0.6, f"retrained error is {100 * r:.0f} % of the as-it-is error, static (predicted under 60 %)")
    fl = S[("static", "retrained")]["floor"]
    verdict("S4", 0.4 <= fl <= 0.9, f"two halves of the simulator's runs, static: {fl:.2f} points (predicted 0.4 to 0.9; 0.32 under the previous labels)")
    j, al = S[("static", "retrained")]["joined"], S[("static", "retrained")]["mae"]
    verdict("S5", 2 <= j <= 8 and j >= 2 * al, f"retrained, static: {j:.2f} points at the joined power nodes against {al:.2f} at all sites (predicted 2 to 8 and at least twice)")
    verdict("S7", S[("static", "retrained")]["spearman"] > 0.9, f"rank correlation at 96 h, retrained, static: {S[('static', 'retrained')]['spearman']:.3f} (predicted above 0.9)")
hs = [(m, h, p) for m in CELLS for h, p in zip(S.get((m, "heads"), []), S.get((m, "poster_heads"), []))]
if len(hs) == 4:
    pw = [h["power"]["median"] for _, h, _ in hs]
    drift = max(abs(h[nt]["median"] - p[nt]["median"]) for _, h, p in hs for nt in SYS_NAMES if nt != "power")
    verdict("S6", min(pw) > 2 and drift <= 0.02, "power median in the four retrained runs: " + ", ".join("%.2f" % x for x in pw) +
            f" m (predicted above 2 m); largest move of another median {drift:.3f} m (predicted at most 0.02)")

# ---------------------------------------------------------------- 4. predictions
w("## 4. The predictions, scored")
w("")
w("| | held | what happened |"); w("|---|---|---|")
for k in ("C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "S1", "S2", "S3", "S4", "S5", "S6", "S7"):
    if k in verdicts:
        w(f"| {k} | {'yes' if verdicts[k][0] else '**no**'} | {verdicts[k][1]} |")
    else:
        w(f"| {k} | not scored | inputs missing |")
w("")
held = sum(1 for v in verdicts.values() if v[0])
w(f"{held} of {len(verdicts)} scored predictions held.")
w("")
out = a.out or os.path.join(a.dir, "RESULTS_week36_campaign_v1.md")
open(out, "w").write("\n".join(L) + "\n")
json.dump({"verdicts": {k: {"held": bool(v[0]), "text": v[1]} for k, v in verdicts.items()},
           "surrogate": {f"{m}_{k}": v for (m, k), v in S.items() if k in ("poster", "asis", "retrained")}, "partial": bool(missing)},
          open(os.path.splitext(out)[0] + "_numbers.json", "w"), indent=1)
print(f"wrote {out} ({len(L)} lines); {held} of {len(verdicts)} scored predictions held" + (f"; PARTIAL, {len(missing)} inputs missing" if missing else ""))

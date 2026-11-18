"""Week 34 audit: assemble one Markdown results file from the JSON outputs of the week34_* scripts.

Reads every JSON in --dir and writes RESULTS_week34_audit_v1.md there. Sections whose JSON is missing are marked
"not run". The reference numbers are the pilot values of the 16-17 Nov review (20-60 runs); they are printed next
to the new values, never used to change them.

Usage: python scripts/week34_assemble_results_v1.py --dir analysis/audit_week34
"""
import argparse, glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("--dir", default="analysis/audit_week34"); ap.add_argument("--note", default=""); ap.add_argument("--commit-message", default="", help="also write a commit message built from the same numbers")
a = ap.parse_args(); D = a.dir; L = []
def J(name):
    p = os.path.join(D, name); return json.load(open(p)) if os.path.exists(p) else None
def pct(x): return f"{100 * x:+.1f} %"

REF_96 = {  # review pilots: change in failed sites at 96 h against the committed engine
    "syn_ts_880_9_2p6632": {"EXACT": 0.084, "FUEL_OFF": -0.408, "EXT_ON": 0.165},
    "syn_ts_914_6_1p2955": {"EXACT": 0.067, "FUEL_OFF": -0.070, "EXT_ON": 0.845},
    "syn_ts_605_5_3p7563": {"EXACT": 0.038, "FUEL_OFF": -0.219, "EXT_ON": 0.141},
}
L.append("# Week 34 audit: confirmation runs\n")
if a.note: L.append(a.note + "\n")
pil = sorted(glob.glob(os.path.join(D, "pilot_*_n*.json")))
heads = sorted({h for h in (json.load(open(p)).get("git_head") for p in glob.glob(os.path.join(D, "*.json"))) if h})
L.append(f"Repository HEAD recorded by the runs: {', '.join(heads) or 'n/a'}. Static forcing, looks at 0/6/24/48/96 h, production draws (generators 42 / 43) unless stated.\n")

t = J("toy_checks_v1.json"); L.append("## 1. Toy checks\n")
if t:
    g = t["T1"]["[0, 6, 24, 48, 96]"]
    L.append(f"- Chain A->B->C->D with 2-h buffers on the production looks: committed engine {g['grid']}, earliest-time rule {g['exact']} (continuous time B=2, C=4, D=6).")
    for label, rows in t["T2"].items():
        L.append(f"- Converging paths, {label}: " + "; ".join(f"order {o}: first-patch {r['naive']}, earliest-time {r['exact']}" for o, r in rows.items()))
    for name, r in t["T3"].items():
        L.append(f"- Split-half vs perfect model, {name}: perfect {r['perfect_above_entropy']:.5f} above target entropy, split-half {r['split_half_above_entropy']:.5f} (ratio {r['ratio']:.1f}).")
else: L.append("not run")

g = J("graph_facts_v1.json"); L.append("\n## 2. Graph facts\n")
if g:
    L.append(f"- Hospital water links: {g['G2']['links']}; from wastewater / pollution-control / sludge sites: {g['G2']['from_wastewater_pollution_sludge']}; by subtype {g['G2']['by_subtype']}.")
    v = np.array(list(g["G3"]["wet_external_per_storm"].values()))
    L.append(f"- External sites by system: {g['G3']['external_by_system']}; wet external sites per storm over {len(v)} depth columns: min {v.min()}, median {np.median(v):.0f}, max {v.max()}.")
    L.append("\n| Terminal | Stations | Feeding substation | External | Substation depth m | SCADA source (id, depth m, P(seed)) |\n|---|---|---|---|---|---|")
    for r in g["G4"]:
        L.append(f"| {r['terminal']} | {r['stations']} | {r['substation']} | {r['substation_external']} | {r['substation_depth_m']:.2f} | " + (", ".join(f"{x['node_id']}, {x['depth_m']:.2f}, {x['p_seed']:.2f}" for x in r["scada_sources"]) or "none") + " |")
else: L.append("not run")

f = J("file_checks_v1.json"); L.append("\n## 3. Checks from tracked result files\n")
if f:
    L.append(f"- Run-index correlation of per-run 96-h counts between held-out storms: median {f['F1']['median_r']:.3f}, max {f['F1']['max_r']:.3f}; shuffled 99th percentile of |r| {f['F1']['shuffled_abs_r_p99']:.3f}. Top pairs: " + "; ".join(f"{r:.3f} ({a1} vs {b1})" for r, a1, b1 in f["F1"]["top_pairs"][:3]) + ".")
    L.append("\n| Cell | Mean test loss, start 1 / 2 | Lookup at or below split-half (of 12 GISSR storms) | Model at or below split-half (of 13) |\n|---|---|---|---|")
    for cell, r in f["F2"].items(): L.append(f"| {cell} | {r['mean_loss_start1']:.4f} / {r['mean_loss_start2']:.4f} | {len(r['lookup_at_or_below_split_half'])} | {len(r['model_at_or_below_split_half'])} |")
    for label, rows in f["F3"].items():
        L.append(f"\nTwo-group check, {label} labels (1,000 simulator runs per storm, non-seed failures at 96 h):\n\n| Storm | Mean | Separated | Empty interval | Low group (mean, share) | High group (mean, share) | Dip p |\n|---|---|---|---|---|---|---|")
        for n, r in sorted(rows.items(), key=lambda kv: kv[1]["mean"]):
            if r.get("gap_share", 0) > 0:
                L.append(f"| {n} | {r['mean']:.0f} | {r['separated']} | {r['gap_from']:.0f}-{r['gap_to']:.0f} | {r['low_mean']:.0f}, {r['low_share']:.0%} | {r['high_mean']:.0f}, {r['high_share']:.0%} | " + (f"{r['dip_p']:.3f}" if r.get("dip_p") is not None else "n/a") + " |")
else: L.append("not run")

L.append("\n## 4. Paired pilot of single simulator changes\n")
if pil:
    V = ("EXACT", "FUEL_OFF", "WATER_OFF", "SCADA_OFF", "EXT_ON")
    L.append("Change in mean failed sites against the committed engine (REF), same draws and buffers in every variant.\n")
    L.append("| Storm | Runs | Mean seeds | REF failed by 6 / 24 / 48 / 96 h | " + " | ".join(f"{v} at 96 h" for v in V) + " |\n|---|---|---|---|" + "---|" * len(V))
    for p in pil:
        d = json.load(open(p)); m = d["mean_failed_by"]; c = d["change_vs_ref"]
        L.append(f"| {d['storm']} | {d['runs']} | {np.mean(d['seeds_per_run']):.1f} | " + " / ".join(f"{x:.0f}" for x in m["REF"]) + " | " + " | ".join(pct(c[v][3]) for v in V) + " |")
    L.append("\nAll horizons (change against REF at 6 / 24 / 48 / 96 h):\n\n| Storm | Runs | Variant | 6 h | 24 h | 48 h | 96 h |\n|---|---|---|---|---|---|---|")
    for p in pil:
        d = json.load(open(p))
        for v in V: L.append(f"| {d['storm']} | {d['runs']} | {v} | " + " | ".join(pct(x) for x in d["change_vs_ref"][v]) + " |")
    L.append("\nAgainst the review's pilot values (20-30 runs) at 96 h:\n\n| Storm | Runs now | Variant | Review pilot | Now | Difference (points) |\n|---|---|---|---|---|---|")
    for p in pil:
        d = json.load(open(p))
        for v, ref in REF_96.get(d["storm"], {}).items():
            now = d["change_vs_ref"][v][3]; L.append(f"| {d['storm']} | {d['runs']} | {v} | {pct(ref)} | {pct(now)} | {100 * (now - ref):+.1f} |")
    L.append("\nFailed by 96 h by system (mean per run):\n\n| Storm | Runs | Variant | " + " | ".join(json.load(open(pil[0]))["systems"]) + " |\n|---|---|---|" + "---|" * 6)
    for p in pil:
        d = json.load(open(p))
        for v in ("REF",) + V: L.append(f"| {d['storm']} | {d['runs']} | {v} | " + " | ".join(f"{x:.1f}" for x in d["mean_failed_96_by_system"][v]) + " |")
    L.append("\nREF: cause of failure by 96 h (mean sites per run, share of all 96-h failures):\n\n| Storm | Runs | Cause | Mean sites | Share |\n|---|---|---|---|---|")
    for p in pil:
        d = json.load(open(p)); c96 = d["ref_cause_mean_by_h"]["96"]; tot = sum(c96.values())
        for k, x in sorted(c96.items(), key=lambda kv: -kv[1]): L.append(f"| {d['storm']} | {d['runs']} | {k} | {x:.1f} | {x / tot:.1%} |")
    L.append("\nTwo-group check on non-seed failures at 96 h, per variant:\n\n| Storm | Runs | Variant | Separated | Empty interval (share of range) | Low group (mean, share) | High group (mean, share) | Dip p |\n|---|---|---|---|---|---|---|---|")
    for p in pil:
        d = json.load(open(p))
        for v in ("REF",) + V:
            r = d["two_groups"][v]
            if r.get("gap_share", 0) > 0:
                L.append(f"| {d['storm']} | {d['runs']} | {v} | {r['separated']} | {r['gap_from']:.0f}-{r['gap_to']:.0f} ({r['gap_share']:.0%}) | {r['low_mean']:.0f}, {r['low_share']:.0%} | {r['high_mean']:.0f}, {r['high_share']:.0%} | " + (f"{r['dip_p']:.3f}" if r.get("dip_p") is not None else "n/a") + " |")
else: L.append("not run")

L.append("\n## 5. Regime anatomy\n"); an = sorted(glob.glob(os.path.join(D, "anatomy_*_n*.json")))
for p in an:
    d = json.load(open(p)); L.append(f"**{d['storm']}**, {d['runs']} runs: split at {d['split']:.0f}; low regime {d['n_low']} runs, high regime {d['n_high']} runs.\n")
    if "cause_by_regime" in d:
        L.append("| Cause of failure by 96 h | Low regime | High regime |\n|---|---|---|")
        for k, r in d["cause_by_regime"].items(): L.append(f"| {k} | {r['low']:.1f} | {r['high']:.1f} |")
        L.append("\n| Seed site | Name | System | Depth m | P(seed) | Runs flooded | P(high given flooded) | P(high given not flooded) |\n|---|---|---|---|---|---|---|---|")
        for s in d.get("separators", [])[:6]: L.append(f"| {s['node_id']} | {s['name']} | {s['system']} | {s['depth_m']:.2f} | {s['p_seed']:.2f} | {s['runs_flooded']} | {s['p_high_if_flooded']:.2f} | {s['p_high_if_not']:.2f} |")
        L.append("\nChain from the best separator: " + " -> ".join(f"{c['name']} [{c['system']}] feeds {c['feeds']}" for c in d.get("chain", [])[:4]) + "\n")
if not an: L.append("not run")

L.append("\n## 6. Telecom rule: visiting order\n"); te = sorted(glob.glob(os.path.join(D, "telecom_order_*.json")))
for p in te:
    d = json.load(open(p)); L.append(f"- {d['storm']}: {d['dead_sets']} dead sets x {d['orders']} orders; differs in {d['differs']}; largest spread {d['largest_spread']}; settings {d['settings']}.")
if not te: L.append("not run")

L.append("\n## 7. Shared seeds and the lookup\n"); sn = sorted(glob.glob(os.path.join(D, "shared_noise_*.json")))
for p in sn:
    d = json.load(open(p)); L.append(f"Target {d['target']} ({d['runs']} runs), neighbour {d['neighbour']}; target entropy {d['target_entropy']:.5f}.\n\n| Predictor | Loss | Above target entropy |\n|---|---|---|")
    for k, v in sorted(d["loss"].items(), key=lambda kv: kv[1]): L.append(f"| {k} | {v:.5f} | {d['above_entropy'][k]:.5f} |")
    b = d["boot_diff_minus_same"]; L.append(f"\nBootstrap, different-seed neighbour minus same-seed neighbour: mean {b['mean']:+.5f}, 5-95 % [{b['p05']:+.5f}, {b['p95']:+.5f}], positive in {b['share_positive']:.0%} of resamples.\n")
if not sn: L.append("not run")

out = os.path.join(D, "RESULTS_week34_audit_v1.md"); open(out, "w").write("\n".join(L) + "\n"); print(f"[written] {out} ({len(L)} lines)")

if a.commit_message:
    ORDER = ["syn_ts_914_6_1p2955", "syn_ts_880_9_2p6632", "syn_ts_605_5_3p7563", "syn2_t580w24_wl2p439", "geoclaw_2050"]
    SHORT = {"syn_ts_914_6_1p2955": "914_6", "syn_ts_880_9_2p6632": "880_9", "syn_ts_605_5_3p7563": "605_5", "syn2_t580w24_wl2p439": "t580w24", "geoclaw_2050": "geoclaw_2050", "syn2_t934c34_wl2p777": "t934c34"}
    best = {}
    for p in pil:
        d = json.load(open(p))
        if d["storm"] not in best or d["runs"] > best[d["storm"]]["runs"]: best[d["storm"]] = d
    st = [x for x in ORDER if x in best] + sorted(x for x in best if x not in ORDER); M = []
    if st:
        runs = sorted({best[x]["runs"] for x in st}); V = (("EXACT", "earliest-time stamping"), ("FUEL_OFF", "fuel-supply links off"), ("WATER_OFF", "hospital water links off"), ("SCADA_OFF", "SCADA links off"), ("EXT_ON", "external sites may flood"))
        rng = lambda v: f"{pct(min(best[x]['change_vs_ref'][v][3] for x in st))} to {pct(max(best[x]['change_vs_ref'][v][3] for x in st))}"
        M.append(f"Week 34 audit, {'/'.join(map(str, runs))} paired runs x {len(st)} storms: at 96 h SCADA links off {rng('SCADA_OFF')}, fuel links off {rng('FUEL_OFF')}\n")
        M.append("Static forcing, looks at 0/6/24/48/96 h, production draws (generators 42 / 43). Each variant is one change against the")
        M.append("committed engine, with the same uniforms and the same buffers in every variant of a run. Engine variants are built in")
        M.append("memory; no file under src/ or config/ changed.\n")
        M.append("Change in mean failed sites at 96 h (" + " / ".join(SHORT.get(x, x) for x in st) + "):")
        for v, name in V: M.append(f"  {name:26s}" + " / ".join(pct(best[x]["change_vs_ref"][v][3]) for x in st))
        M.append(f"  {'earliest-time, at 6 h':26s}" + " / ".join(pct(best[x]["change_vs_ref"]["EXACT"][0]) for x in st))
        sep = [f"{SHORT.get(x, x)}: " + ", ".join(v for v in ("REF", "EXACT", "FUEL_OFF", "WATER_OFF", "SCADA_OFF", "EXT_ON") if best[x]["two_groups"][v].get("separated")) for x in st if any(best[x]["two_groups"][v].get("separated") for v in best[x]["two_groups"])]
        M.append("\nTwo separated groups of runs at 96 h (non-seed failures) appear in: " + ("; ".join(sep) if sep else "no storm and variant") + ".")
    else:
        M.append("Week 34 audit: checks without the paired pilot\n")
    for p in an:
        d = json.load(open(p)); g = d["two_groups"]; s0 = (d.get("separators") or [None])[0]
        if g.get("gap_share", 0) > 0:
            M.append(f"Regime anatomy, {SHORT.get(d['storm'], d['storm'])} ({d['runs']} runs): low regime mean {g['low_mean']:.0f} ({g['low_share']:.0%} of runs), high regime mean {g['high_mean']:.0f} ({g['high_share']:.0%})"
                     + (f"; best separating seed site {s0['node_id']}: P(high | flooded) {s0['p_high_if_flooded']:.2f}, P(high | not flooded) {s0['p_high_if_not']:.2f}." if s0 else "."))
    if te: M.append("Telecom rule: " + "; ".join(f"{SHORT.get(json.load(open(p))['storm'], json.load(open(p))['storm'])} {json.load(open(p))['dead_sets']} dead sets x {json.load(open(p))['orders']} visiting orders, differs in {json.load(open(p))['differs']}" for p in te) + ".")
    for p in sn:
        d = json.load(open(p)); lo = d["loss"]
        M.append(f"Lookup with shared seeds, target {SHORT.get(d['target'], d['target'])} ({d['runs']} runs): neighbour with the same generators {lo['lookup neighbour, same seeds']:.5f}, with different generators {lo['lookup neighbour, different seeds']:.5f}, split-half {lo['split-half of the target']:.5f}, independent replicate {lo['target storm, independent replicate']:.5f}.")
    M.append("\nResults: analysis/audit_week34/RESULTS_week34_audit_v1.md")
    os.makedirs(os.path.dirname(os.path.abspath(a.commit_message)), exist_ok=True); open(a.commit_message, "w").write("\n".join(M) + "\n"); print(f"[written] commit message ({len(M)} lines)")

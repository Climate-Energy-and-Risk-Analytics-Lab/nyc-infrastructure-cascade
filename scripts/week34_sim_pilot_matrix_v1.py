"""Week 34 audit, paired pilot of single simulator changes on one storm (static mode, looks 0/6/24/48/96 h).

Every run uses the production draws (fragility generator 42, buffer generator 43). The SAME uniforms and the SAME
sampled buffers go through each variant, so differences between variants are paired:

  REF        as committed (with the firing link type recorded for the cause table)
  EXACT      dependency failures stamped at their earliest expiry hour (relaxation to convergence)
  FUEL_OFF   fuel_supplies links (gas station -> telecom / water / hospital) removed after buffers are drawn
  WATER_OFF  water_supplies links (water-layer facility -> hospital) removed after buffers are drawn
  SCADA_OFF  scada_monitoring links (telecom cluster -> substation) removed after buffers are drawn
  EXT_ON     sites flagged external may seed like any other wet site (same uniforms)

Each variant is ONE change against REF. Nothing is written to the simulator source.

Usage: python scripts/week34_sim_pilot_matrix_v1.py --repo . --storm syn_ts_880_9_2p6632 --runs 200 --out <json>
"""
import argparse, os, sys, time, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import week34_audit_common_v1 as C

ap = argparse.ArgumentParser()
ap.add_argument("--repo", default="."); ap.add_argument("--storm", required=True)
ap.add_argument("--runs", type=int, default=200); ap.add_argument("--out", default="")
a = ap.parse_args(); C.setup(a.repo)
w = C.load_world(a.storm); E = C.engines(w.cj)
VARIANTS = ("REF", "EXACT", "FUEL_OFF", "WATER_OFF", "SCADA_OFF", "EXT_ON")
H = C.HORIZONS
tot = {v: [] for v in VARIANTS}; by_sys = {v: [] for v in VARIANTS}; nonseed96 = {v: [] for v in VARIANTS}
cause_h = {h: collections.Counter() for h in H}; seeds_n = []; t0 = time.time()
print(f"[pilot] {a.storm}: wet sites {(w.depth > 0).sum()}, expected seeds {w.p_ref.sum():.1f}, wet external sites {int((w.ext & (w.depth > 0)).sum())}, "
      f"git {C.git_head()}, engine source {E['source_sha']}", flush=True)
for r, u, Gs in C.draws(w, a.runs):
    s_ref, s_ext = C.seeds_from(w, u, w.p_ref), C.seeds_from(w, u, w.p_all)
    seeds_n.append(len(s_ref))
    out = {}
    _, ft, cause = E["cause"](Gs, s_ref, w.ctx, time_steps=C.GRID); out["REF"] = (ft, s_ref)
    for h in H:
        for n, t in ft.items():
            if t <= h: cause_h[h][cause[n]] += 1
    out["EXACT"] = (E["exact"](Gs, s_ref, w.ctx, time_steps=C.GRID)[1], s_ref)
    for name, et in (("FUEL_OFF", "fuel_supplies"), ("WATER_OFF", "water_supplies"), ("SCADA_OFF", "scada_monitoring")):
        out[name] = (E["grid"](C.without_links(Gs, et), s_ref, w.ctx, time_steps=C.GRID)[1], s_ref)
    out["EXT_ON"] = (E["grid"](Gs, s_ext, w.ctx, time_steps=C.GRID)[1], s_ext)
    for v, (f, s) in out.items():
        tot[v].append(C.failed_by(f)); nonseed96[v].append(sum(1 for t in f.values() if t <= 96) - len(s))
        c = collections.Counter(w.type_of[n] for n, t in f.items() if t <= 96); by_sys[v].append([c.get(k, 0) for k in C.SYSTEMS])
    if (r + 1) % 25 == 0 or r + 1 == a.runs: print(f"[pilot] {a.storm} run {r + 1}/{a.runs}  {time.time() - t0:.0f}s", flush=True)

T = {v: np.array(tot[v], float) for v in VARIANTS}; S = {v: np.array(by_sys[v], float) for v in VARIANTS}
ref = T["REF"].mean(0)
print(f"\n== {a.storm}: {a.runs} runs, mean seeds {np.mean(seeds_n):.1f}; seeds in runs 0-4: {seeds_n[:5]}")
print(f"{'mean failed sites':12s}" + "".join(f"{'by %d h' % h:>10s}" for h in H) + "   | change vs REF at 6/24/48/96 h")
for v in VARIANTS:
    m = T[v].mean(0)
    print(f"{v:12s}" + "".join(f"{x:10.1f}" for x in m) + ("" if v == "REF" else "   | " + "  ".join(f"{(x - y) / y:+6.1%}" for x, y in zip(m, ref))))
print(f"\nfailed by 96 h, by system (mean per run)\n{'':12s}" + "".join(f"{k:>10s}" for k in C.SYSTEMS))
for v in VARIANTS: print(f"{v:12s}" + "".join(f"{x:10.1f}" for x in S[v].mean(0)))
print("\nREF: what killed the failed sites (mean per run)")
causes = sorted({c for h in H for c in cause_h[h]}, key=lambda c: -cause_h[96][c])
for c in causes: print(f"  {c:28s}" + "".join(f"{cause_h[h][c] / a.runs:10.1f}" for h in H) + f"   {cause_h[96][c] / (ref[3] * a.runs):6.1%} of 96-h failures")
print("\ntwo-group check on non-seed failures at 96 h (largest empty interval as a share of the range)")
groups = {}
for v in VARIANTS:
    g = C.two_groups(nonseed96[v]); groups[v] = g
    if g.get("gap_share", 0) > 0:
        print(f"  {v:10s} separated={str(g['separated']):5s} gap {g['gap_from']:.0f}..{g['gap_to']:.0f} ({g['gap_share']:.0%} of range) | "
              f"low {g['low_mean']:.0f} ({g['low_share']:.0%}) | high {g['high_mean']:.0f} ({g['high_share']:.0%})" + (f" | dip p {g['dip_p']:.3f}" if g.get("dip_p") is not None else ""))
C.dump(a.out, {"script": "week34_sim_pilot_matrix_v1", "storm": a.storm, "runs": a.runs, "git_head": C.git_head(), "engine_source_sha": E["source_sha"],
               "wet_sites": int((w.depth > 0).sum()), "expected_seeds": float(w.p_ref.sum()), "seeds_per_run": seeds_n, "horizons": list(H), "systems": list(C.SYSTEMS),
               "mean_failed_by": {v: T[v].mean(0) for v in VARIANTS}, "mean_failed_96_by_system": {v: S[v].mean(0) for v in VARIANTS},
               "change_vs_ref": {v: (T[v].mean(0) - ref) / ref for v in VARIANTS if v != "REF"},
               "ref_cause_mean_by_h": {str(h): {c: cause_h[h][c] / a.runs for c in causes} for h in H},
               "nonseed96_per_run": nonseed96, "two_groups": groups, "seconds": time.time() - t0})

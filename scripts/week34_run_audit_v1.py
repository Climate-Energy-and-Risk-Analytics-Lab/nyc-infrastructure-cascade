"""Week 34 audit driver: runs the audit stages, in parallel where the jobs are independent, and checks two gates.

  instant   toy checks, graph facts, checks read from tracked result files; compared with fixed expected values
  smoke     5 runs of the paired pilot on five storms; compared with week34_smoke_reference_v1.json
  pilot     paired pilot of single simulator changes at --runs (default 200) on the five storms
  anatomy   regime anatomy of the two threshold storms
  telecom   visiting-order test of the telecom rule on two storms
  shared    nearest-storm lookup with shared versus independent seeds, two target storms
  assemble  builds RESULTS_week34_audit_v1.md from the JSON outputs
  main      pilot, anatomy, telecom, shared, assemble, in that order, stopping at the first failure
  status    last line of every log (for polling a background run)

Outputs go to <repo>/analysis/audit_week34/ (JSON) and its logs/ folder (git-ignored in this repository). Smoke outputs and per-run arrays go to
--scratch, outside the repository. Child processes use the interpreter that runs this driver. A job whose output
already exists at the requested size is skipped unless --force is given. Nothing is written to the simulator source.

  python scripts/week34_run_audit_v1.py --stage instant
  python scripts/week34_run_audit_v1.py --stage smoke
  python scripts/week34_run_audit_v1.py --stage main --runs 200
"""
import argparse, glob, json, os, statistics, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
STORMS = ["syn_ts_914_6_1p2955", "syn_ts_880_9_2p6632", "syn_ts_605_5_3p7563", "syn2_t580w24_wl2p439", "geoclaw_2050"]
ANATOMY_STORMS = ["syn2_t580w24_wl2p439", "syn2_t934c34_wl2p777"]
TELECOM_STORMS = ["syn_ts_880_9_2p6632", "syn_ts_605_5_3p7563"]
SHARED_PAIRS = [("syn_ts_914_6_1p2955", "syn_ts_708_13_1p1567"), ("syn2_t580w24_wl2p439", "syn2_t25w17_wl2p408")]
ENGINE_SHA = "10bb809b8201"

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--stage", required=True, choices=["instant", "smoke", "pilot", "anatomy", "telecom", "shared", "assemble", "main", "status"])
ap.add_argument("--repo", default="."); ap.add_argument("--runs", type=int, default=200)
ap.add_argument("--anatomy-runs", type=int, default=200); ap.add_argument("--telecom-runs", type=int, default=8)
ap.add_argument("--shared-runs", type=int, default=600)
ap.add_argument("--jobs", type=int, default=max(2, min(5, (os.cpu_count() or 4) - 2)))
ap.add_argument("--scratch", default=os.path.join("/tmp" if os.path.isdir("/tmp") else tempfile.gettempdir(), "week34_audit"))
ap.add_argument("--force", action="store_true")
a = ap.parse_args()
SCR = os.path.abspath(a.scratch); os.chdir(os.path.abspath(a.repo))
REPO = "."; OUT = os.path.join("analysis", "audit_week34"); LOG = os.path.join(OUT, "logs")  # relative, so logs carry no machine paths
for d in (OUT, LOG, os.path.join(SCR, "smoke"), os.path.join(SCR, "npz")): os.makedirs(d, exist_ok=True)
ENV = dict(os.environ, PYTHONUNBUFFERED="1")


def say(*x): print(*x, flush=True)
def script(name): return os.path.join(HERE, name)
def load(p):
    try: return json.load(open(p))
    except Exception: return None


def run_one(job):
    """job = (label, argv after the interpreter, log path, output path or None, required {key: value} or None)."""
    label, argv, log, out, need = job
    if out and not a.force and os.path.exists(out):
        if out.endswith(".npz") and os.path.getsize(out) > 0: return label, 0, 0.0, "kept"
        d = load(out)
        if d is not None and all(d.get(k) == v for k, v in (need or {}).items()): return label, 0, 0.0, "kept"
    t0 = time.time()
    with open(log, "w") as f: rc = subprocess.call([sys.executable] + argv, cwd=REPO, env=ENV, stdout=f, stderr=subprocess.STDOUT)
    return label, rc, time.time() - t0, "ran"


def tail(log, n=6):
    try: return [x.rstrip() for x in open(log, errors="replace").read().splitlines()[-n:]]
    except Exception: return []


def run_jobs(stage, jobs, workers):
    say(f"[{stage}] {len(jobs)} job(s), up to {workers} at a time"); t0 = time.time(); ok = True
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        for (label, rc, sec, how), job in zip(ex.map(run_one, jobs), jobs):
            stop = [x for x in tail(job[2], 40) if x.startswith("STOP:")]
            say(f"[{stage}] {label}: {'ok' if rc == 0 else 'FAILED rc=' + str(rc)} ({how}, {sec:.0f}s)")
            if rc != 0:
                ok = False
                for x in (stop or tail(job[2])): say(f"    {x}")
    timing = load(os.path.join(OUT, "driver_timing_v1.json")) or {}
    timing[stage] = {"seconds": round(time.time() - t0, 1), "jobs": len(jobs), "workers": workers, "at": time.strftime("%Y-%m-%d %H:%M:%S")}
    json.dump(timing, open(os.path.join(OUT, "driver_timing_v1.json"), "w"), indent=1)
    return ok


def verdict(stage, checks):
    """checks = [(name, passed or None for skipped, detail)]"""
    bad = [c for c in checks if c[1] is False]; skipped = [c for c in checks if c[1] is None]
    for name, ok, detail in checks: say(f"  {'PASS' if ok else 'SKIP' if ok is None else 'FAIL'}  {name}: {detail}")
    say(f"GATE {stage}: {'FAIL' if bad else 'PASS'}" + (f" ({len(skipped)} check(s) skipped)" if skipped else ""))
    return not bad


def near(x, y, tol): return x is not None and abs(x - y) <= tol


def stage_instant():
    jobs = [("toy checks", [script("week34_toy_checks_v1.py"), "--repo", REPO, "--out", os.path.join(OUT, "toy_checks_v1.json")], os.path.join(LOG, "toy_checks_v1.log"), None, None),
            ("graph facts", [script("week34_graph_facts_v1.py"), "--repo", REPO, "--storm", "syn2_t580w24_wl2p439", "--out", os.path.join(OUT, "graph_facts_v1.json")], os.path.join(LOG, "graph_facts_v1.log"), None, None),
            ("file checks", [script("week34_file_checks_v1.py"), "--repo", REPO, "--out", os.path.join(OUT, "file_checks_v1.json")], os.path.join(LOG, "file_checks_v1.log"), None, None)]
    for j in jobs:
        if os.path.exists(j[1][-1]): os.remove(j[1][-1])
    run_jobs("instant", jobs, 1); C = []
    t = load(os.path.join(OUT, "toy_checks_v1.json"))
    if t is None: C.append(("toy checks", False, "no output; see logs/toy_checks_v1.log"))
    else:
        g = t["T1"]["[0, 6, 24, 48, 96]"]
        C.append(("T1 chain, committed engine", g["grid"] == {"B": 6.0, "C": 24.0, "D": 48.0}, str(g["grid"])))
        C.append(("T1 chain, earliest-time rule", g["exact"] == {"B": 2.0, "C": 4.0, "D": 6.0}, str(g["exact"])))
        r = t["T2"]["20/13/1/1 on the production grid"]["ABCD"]
        C.append(("T2 converging paths, order ABCD", (r["naive"]["B"], r["naive"]["D"], r["exact"]["B"], r["exact"]["D"]) == (20.0, 21.0, 14.0, 15.0), f"first patch B={r['naive']['B']} D={r['naive']['D']}; earliest-time B={r['exact']['B']} D={r['exact']['D']}"))
        ra = [v["ratio"] for v in t["T3"].values()]
        C.append(("T3 split-half / perfect ratios", near(ra[0], 3.02, 0.1) and near(ra[1], 6.25, 0.2), ", ".join(f"{x:.2f}" for x in ra) + " (expected 3.02, 6.25)"))
        C.append(("engine source", t.get("engine_source_sha") == ENGINE_SHA, f"{t.get('engine_source_sha')} (expected {ENGINE_SHA})"))
    g = load(os.path.join(OUT, "graph_facts_v1.json"))
    if g is None: C.append(("graph facts", False, "no output; see logs/graph_facts_v1.log"))
    else:
        C.append(("G2 water links", (g["G2"]["links"], g["G2"]["from_wastewater_pollution_sludge"]) == (60, 53), f"{g['G2']['links']} links, {g['G2']['from_wastewater_pollution_sludge']} from wastewater-type sites (expected 60, 53)"))
        w = list(g["G3"]["wet_external_per_storm"].values())
        C.append(("G3 external sites", g["G3"]["external_by_system"] == {"power": 91, "water": 2, "fuel": 6} and (len(w), min(w), statistics.median(w), max(w)) == (71, 1, 6, 9),
                  f"{g['G3']['external_by_system']}; wet per storm min {min(w)} median {statistics.median(w)} max {max(w)} over {len(w)} (expected 91/2/6; 1, 6, 9 over 71)"))
        bk = [r for r in g["G4"] if "Gowanus" in r["terminal"]]; s = bk[0]["scada_sources"][0] if bk and bk[0]["scada_sources"] else {}
        C.append(("G4 Brooklyn terminal chain", bool(bk) and bk[0]["stations"] == 362 and s.get("node_id") == "telecom_cluster_02128" and near(s.get("depth_m"), 0.334, 0.005) and near(s.get("p_seed"), 0.571, 0.005),
                  f"{bk[0]['stations'] if bk else '?'} stations, SCADA source {s.get('node_id')}, depth {s.get('depth_m', float('nan')):.3f} m, P(seed) {s.get('p_seed', float('nan')):.3f} (expected 362, telecom_cluster_02128, 0.334, 0.571)"))
    f = load(os.path.join(OUT, "file_checks_v1.json"))
    if f is None:
        stop = [x for x in tail(os.path.join(LOG, "file_checks_v1.log"), 40) if x.startswith("STOP:")]
        C.append(("checks from tracked result files", None if stop else False, stop[0] if stop else "no output; see logs/file_checks_v1.log"))
    else:
        C.append(("F1 run-index coupling", near(f["F1"]["max_r"], 0.885, 0.002) and near(f["F1"]["shuffled_abs_r_p99"], 0.085, 0.01), f"max r {f['F1']['max_r']:.3f}, shuffled p99 {f['F1']['shuffled_abs_r_p99']:.3f} (expected 0.885, about 0.085)"))
        n = [len(f["F2"][c]["lookup_at_or_below_split_half"]) for c in ("static_plain", "static_timing", "arrival_plain", "arrival_timing")]
        m = [len(f["F2"][c]["model_at_or_below_split_half"]) for c in ("static_plain", "static_timing", "arrival_plain", "arrival_timing")]
        C.append(("F2 lookup vs split-half", n == [6, 6, 0, 0] and m == [0, 0, 0, 0], f"lookup {n} of 12, model {m} of 13 (expected [6, 6, 0, 0] and [0, 0, 0, 0])"))
        ch = f["F2"]["static_plain"].get("lookup_chosen", {})
        C.append(("F2 lookup neighbours", all(ch.get(t_) == n_ for t_, n_ in SHARED_PAIRS), "; ".join(f"{t_} -> {ch.get(t_)}" for t_, _ in SHARED_PAIRS)))
        r = f["F3"]["static"]["syn2_t580w24_wl2p439"]
        C.append(("F3 two groups, t580w24", r["separated"] and near(r["low_mean"], 325.8, 1) and near(r["low_share"], 0.42, 0.005) and near(r["high_mean"], 1533.9, 1),
                  f"separated {r['separated']}, low {r['low_mean']:.0f} ({r['low_share']:.0%}), high {r['high_mean']:.0f} ({r['high_share']:.0%}) (expected 326 (42%), 1534 (58%))"))
    return verdict("instant", C)


def pilot_jobs(runs, outdir, logdir):
    return [(f"pilot {s} n={runs}", [script("week34_sim_pilot_matrix_v1.py"), "--repo", REPO, "--storm", s, "--runs", str(runs), "--out", os.path.join(outdir, f"pilot_{s}_n{runs}.json")],
             os.path.join(logdir, f"pilot_{s}_n{runs}.log"), os.path.join(outdir, f"pilot_{s}_n{runs}.json"), {"runs": runs, "storm": s}) for s in STORMS]


def stage_smoke():
    sm = os.path.join(SCR, "smoke"); ref = json.load(open(script("week34_smoke_reference_v1.json")))["storms"]
    for p in glob.glob(os.path.join(sm, "pilot_*_n5.json")): os.remove(p)
    run_jobs("smoke", pilot_jobs(5, sm, sm), a.jobs); C = []
    for s in STORMS:
        d = load(os.path.join(sm, f"pilot_{s}_n5.json")); r = ref[s]
        if d is None: C.append((s, False, f"no output; see {os.path.join(sm, 'pilot_' + s + '_n5.log')}")); continue
        C.append((f"{s} draws", d["wet_sites"] == r["wet_sites"] and near(d["expected_seeds"], r["expected_seeds"], 1e-3) and d["seeds_per_run"] == r["seeds_per_run"],
                  f"wet {d['wet_sites']}, expected seeds {d['expected_seeds']:.1f}, seeds {d['seeds_per_run']} (reference {r['wet_sites']}, {r['expected_seeds']:.1f}, {r['seeds_per_run']})"))
        dev = max(abs(d["mean_failed_by"][v][i] - r["mean_failed_by"][v][i]) / max(r["mean_failed_by"][v][i], 1.0) for v in r["mean_failed_by"] for i in range(4))
        C.append((f"{s} failed-site means", dev <= 0.005, f"largest relative difference from the reference {dev:.4%} over 6 variants x 4 horizons (limit 0.5%); REF now {d['mean_failed_by']['REF']}, reference {r['mean_failed_by']['REF']}"))
        say(f"  {s}: {d.get('seconds', 0):.0f}s for 5 runs -> about {d.get('seconds', 0) * 40 / 60:.0f} min per storm at 200 runs, {d.get('seconds', 0) * 200 / 60:.0f} min at 1,000")
    return verdict("smoke", C)


def stage_pilot(): return run_jobs(f"pilot_n{a.runs}", pilot_jobs(a.runs, OUT, LOG), a.jobs)


def stage_anatomy():
    n = a.anatomy_runs
    return run_jobs("anatomy", [(f"anatomy {s} n={n}", [script("week34_sim_regime_anatomy_v1.py"), "--repo", REPO, "--storm", s, "--runs", str(n), "--out", os.path.join(OUT, f"anatomy_{s}_n{n}.json")],
                                 os.path.join(LOG, f"anatomy_{s}_n{n}.log"), os.path.join(OUT, f"anatomy_{s}_n{n}.json"), {"runs": n, "storm": s}) for s in ANATOMY_STORMS], a.jobs)


def stage_telecom():
    n = a.telecom_runs
    return run_jobs("telecom", [(f"telecom order {s}", [script("week34_sim_telecom_order_v1.py"), "--repo", REPO, "--storm", s, "--runs", str(n), "--out", os.path.join(OUT, f"telecom_order_{s}.json")],
                                 os.path.join(LOG, f"telecom_order_{s}.log"), os.path.join(OUT, f"telecom_order_{s}.json"), {"runs": n, "storm": s}) for s in TELECOM_STORMS], a.jobs)


def stage_shared():
    n = a.shared_runs; npz = os.path.join(SCR, "npz"); sims = []; ok = True
    for i, (tgt, nb) in enumerate(SHARED_PAIRS, 1):
        for role, storm, fs, bs in (("target", tgt, 42, 43), ("same", nb, 42, 43), ("diff", nb, 1042, 1043), ("self", tgt, 2042, 2043)):
            f = os.path.join(npz, f"p{i}_{role}_n{n}.npz")
            sims.append((f"shared-seed sim pair {i} {role} ({storm}, generators {fs}/{bs})", [script("week34_sim_shared_noise_v1.py"), "simulate", "--repo", REPO, "--storm", storm, "--runs", str(n), "--fseed", str(fs), "--bseed", str(bs), "--npz", f],
                         os.path.join(LOG, f"shared_noise_sim_p{i}_{role}.log"), f, None))
    if not run_jobs("shared_sim", sims, a.jobs): return False
    for i, (tgt, nb) in enumerate(SHARED_PAIRS, 1):
        argv = [script("week34_sim_shared_noise_v1.py"), "score"]
        for role in ("target", "same", "diff", "self"): argv += ["--" + role, os.path.join(npz, f"p{i}_{role}_n{n}.npz")]
        out = os.path.join(OUT, f"shared_noise_{tgt}.json")
        ok &= run_jobs("shared_score", [(f"shared-seed score, target {tgt}", argv + ["--out", out], os.path.join(LOG, f"shared_noise_score_p{i}.log"), out, {"runs": n, "target": tgt})], 1)
    return ok


def stage_assemble():
    ok = run_jobs("assemble", [("results file", [script("week34_assemble_results_v1.py"), "--dir", OUT, "--commit-message", os.path.join(SCR, "commit_message_results_v1.txt")], os.path.join(LOG, "assemble_v1.log"), None, None)], 1)
    p = os.path.join(OUT, "RESULTS_week34_audit_v1.md")
    if os.path.exists(p):
        txt = open(p).read(); say(f"[assemble] {p}: {len(txt.splitlines())} lines, sections marked 'not run': {sum(1 for x in txt.splitlines() if x.strip() == 'not run')}")
    say(f"[assemble] commit message draft: {os.path.join(SCR, 'commit_message_results_v1.txt')}")
    return ok and os.path.exists(p)


def stage_status():
    for p in sorted(glob.glob(os.path.join(LOG, "*.log"))):
        t = tail(p, 1); say(f"{os.path.basename(p):55s} {t[0][:110] if t else ''}")
    say("outputs: " + ", ".join(sorted(os.path.basename(p) for p in glob.glob(os.path.join(OUT, '*.json')))))
    return True


STAGES = {"instant": stage_instant, "smoke": stage_smoke, "pilot": stage_pilot, "anatomy": stage_anatomy, "telecom": stage_telecom, "shared": stage_shared, "assemble": stage_assemble, "status": stage_status}
order = ["pilot", "anatomy", "telecom", "shared", "assemble"] if a.stage == "main" else [a.stage]
t00 = time.time()
for st in order:
    if not STAGES[st]():
        say(f"STAGE {st}: FAILED after {time.time() - t00:.0f}s; later stages not started"); sys.exit(1)
    if st != "status": say(f"STAGE {st}: DONE ({time.time() - t00:.0f}s since start)")

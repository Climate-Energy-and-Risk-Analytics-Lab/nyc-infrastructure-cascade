"""Week 35 driver: the run-count study (how many simulator runs are enough) and the time-step study (flood timing
against surge timing at 6-, 3-, 2- and 1-hour evaluation steps). Jobs run in parallel; a finished job is kept.

  gate    two quick checks before anything long: 20 runs of chunk 0 must reproduce the tracked production counts
          run for run, and four 3-run arms of storm 880_9 must give the reference means below
  conv    run-count study: 10 independent chunks of 1,000 static runs per storm (chunk 0 = production draws)
  step    time-step study: arms U, W, Pplus, V, Pminus on 880_9 at five steps (R at two, as a check); arms U, W,
          Pplus on two more storms at three steps; 100 paired runs each
  tables  both result tables and plots from whatever has finished
  main    conv (first storm), step (880_9), conv (other storms), step (other storms), tables after each part
  status  what has finished

Outputs: analysis/week35_run_count/ and analysis/week35_timing_step/ (tables, JSON, PNG; small, meant to be committed).
Chunk files go to --scratch (outside the repository); arm records to data/simulation_dyn_check/w35_step_v1/.
"""
import argparse, glob, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
CONV_STORMS = ["syn2_t580w24_wl2p439", "geoclaw_2050", "syn_ts_258_9_3p0022"]   # two outcomes; other surge model; ordinary large storm
STEP_MAIN = "syn_ts_880_9_2p6632"; STEP_MORE = ["syn_ts_258_9_3p0022", "geoclaw_2050"]
GATE_REF = {("campaign", "U"): (2251.0, 2407.3), ("campaign", "W"): (2806.3, 3371.0), ("campaign", "Pplus"): (2515.3, 2897.0), ("3", "U"): (3377.3, 3439.7)}

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--stage", required=True, choices=["gate", "conv", "step", "tables", "main", "status"])
ap.add_argument("--repo", default="."); ap.add_argument("--jobs", type=int, default=max(2, min(8, (os.cpu_count() or 4) - 2)))
ap.add_argument("--chunk-runs", type=int, default=1000); ap.add_argument("--chunks", type=int, default=10); ap.add_argument("--step-runs", type=int, default=100)
ap.add_argument("--scratch", default="/tmp/week35"); ap.add_argument("--step-root", default="data/simulation_dyn_check/w35_step_v1")
ap.add_argument("--conv-storms", nargs="*", default=CONV_STORMS); ap.add_argument("--step-storms", nargs="*", default=[STEP_MAIN] + STEP_MORE)
a = ap.parse_args()
os.chdir(os.path.abspath(a.repo)); SCR = os.path.abspath(a.scratch); CONV = os.path.join(SCR, "conv"); LOGS = os.path.join(SCR, "logs")
for d in (CONV, LOGS, os.path.join(SCR, "gate")): os.makedirs(d, exist_ok=True)
ENV = dict(os.environ, PYTHONUNBUFFERED="1")
for k in ("DYNAMIC_ARRIVAL_SHIFT_H", "DYNAMIC_TPEAK_SHIFT_H", "DYNAMIC_INTRA_ORIGIN_SHIFT_H", "DYNAMIC_PRE_PEAK_STEP_H", "DYNAMIC_OFFSETS", "DYNAMIC_FORCING", "DYNAMIC_MODE"): ENV.pop(k, None)


def say(*x): print(*x, flush=True)
def sc(name): return os.path.join(HERE, name)


def run_one(job):
    label, argv, log, done = job
    if done(): return label, 0, 0.0, "kept"
    t0 = time.time()
    with open(log, "w") as f: rc = subprocess.call([sys.executable] + argv, env=ENV, stdout=f, stderr=subprocess.STDOUT)
    return label, rc, time.time() - t0, "ran"


def run_jobs(stage, jobs, workers):
    say(f"[{stage}] {len(jobs)} job(s), up to {workers} at a time"); t0 = time.time(); ok = True
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        for (label, rc, sec, how), job in zip(ex.map(run_one, jobs), jobs):
            say(f"[{stage}] {label}: {'ok' if rc == 0 else 'FAILED rc=' + str(rc)} ({how}, {sec / 60:.1f} min)")
            if rc != 0:
                ok = False
                for x in open(job[2], errors="replace").read().splitlines()[-6:]: say("    " + x)
    say(f"[{stage}] finished in {(time.time() - t0) / 60:.1f} min"); return ok


def npz_done(p, runs):
    def f():
        if not os.path.exists(p): return False
        try:
            import numpy as np
            return int(np.load(p)["shape"][0]) == runs
        except Exception: return False
    return f


def conv_jobs(storms, runs, chunks, outdir):
    return [(f"chunk {s} c{k}", [sc("week35_sim_chunks_v1.py"), "--repo", ".", "--storm", s, "--chunk", str(k), "--runs", str(runs), "--npz", os.path.join(outdir, f"{s}_c{k}.npz")],
             os.path.join(LOGS, f"chunk_{s}_c{k}.log"), npz_done(os.path.join(outdir, f"{s}_c{k}.npz"), runs)) for s in storms for k in range(chunks)]


def arm_done(root, s, g, arm, n):
    def f():
        m = os.path.join(root, s, f"g{g}", arm, "arm_meta_v1.json")
        try: return json.load(open(m))["n"] == n and os.path.exists(os.path.join(os.path.dirname(m), f"cascade_results_nyc_{s}.json"))
        except Exception: return False
    return f


def step_jobs(storm, grids, arms, n, root):
    return [(f"step {storm} g{g} {arm}", [sc("week35_timing_step_run_v1.py"), "--storm", storm, "--grid", g, "--arm", arm, "--n", str(n), "--out-root", root],
             os.path.join(LOGS, f"step_{storm}_g{g}_{arm}_n{n}.log"), arm_done(root, storm, g, arm, n)) for g in grids for arm in arms]


def stage_gate():
    ok = True; g = os.path.join(SCR, "gate")
    for p in glob.glob(os.path.join(g, "*.npz")): os.remove(p)
    ok &= run_jobs("gate", [(f"chunk {CONV_STORMS[0]} c{k}, 20 runs", [sc("week35_sim_chunks_v1.py"), "--repo", ".", "--storm", CONV_STORMS[0], "--chunk", str(k), "--runs", "20", "--npz", os.path.join(g, f"{CONV_STORMS[0]}_c{k}.npz")],
                             os.path.join(LOGS, f"gate_chunk{k}.log"), lambda: False) for k in (0, 1)], 2)
    r = subprocess.run([sys.executable, sc("week35_mc_convergence_v1.py"), "--chunks", g, "--out-dir", os.path.join(g, "out"), "--test", "0-0", "--ref", "1-1", "--sizes", "10", "20", "--no-plot"], env=ENV, capture_output=True, text=True)
    ident = None
    try: ident = json.load(open(os.path.join(g, "out", "week35_run_count_v1.json")))["storms"][CONV_STORMS[0]]["identity_chunk0_vs_tracked"]
    except Exception: say(r.stdout[-600:], r.stderr[-600:])
    c1 = ident is not None and ident["runs_compared"] == 20 and ident["runs_identical"] == 20
    say(f"  {'PASS' if c1 else ('SKIP' if ident is None and 'tracked counts: no' in r.stdout else 'FAIL')}  chunk 0 against the tracked production counts: {ident} (expected 20 of 20 identical)")
    root = os.path.join(g, "step"); jobs = []
    for (grid, arm) in GATE_REF: jobs += step_jobs(STEP_MAIN, [grid], [arm], 3, root)
    jobs = [(l, argv, log, lambda: False) for (l, argv, log, _) in jobs]; ok &= run_jobs("gate", jobs, min(a.jobs, 4)); c2 = True
    for (grid, arm), (e96, e360) in GATE_REF.items():
        try:
            runs = json.load(open(os.path.join(root, STEP_MAIN, f"g{grid}", arm, f"cascade_results_nyc_{STEP_MAIN}.json"))); m96 = sum(x["by_timestep"]["t96"] for x in runs) / 3; m360 = sum(x["by_timestep"]["t360"] for x in runs) / 3
            good = abs(m96 - e96) <= 0.06 and abs(m360 - e360) <= 0.06; meta = json.load(open(os.path.join(root, STEP_MAIN, f"g{grid}", arm, "arm_meta_v1.json")))
            say(f"  {'PASS' if good else 'FAIL'}  880_9 step {grid} arm {arm}, 3 runs: {m96:.1f} / {m360:.1f} (expected {e96} / {e360}); {meta['seconds'] / 3:.1f} s per run")
        except Exception as e: good = False; say(f"  FAIL  880_9 step {grid} arm {arm}: {e}")
        c2 &= good
    passed = ok and c2 and (c1 or (ident is None and "tracked counts: no" in r.stdout)); say(f"GATE week35: {'PASS' if passed else 'FAIL'}"); return passed


def stage_tables():
    ok = True
    if glob.glob(os.path.join(CONV, "*_c0.npz")):
        full = [s for s in a.conv_storms if all(os.path.exists(os.path.join(CONV, f"{s}_c{k}.npz")) for k in range(a.chunks))]
        if full:
            tmp = os.path.join(SCR, "conv_complete"); os.makedirs(tmp, exist_ok=True)
            for p in glob.glob(os.path.join(tmp, "*.npz")): os.remove(p)
            for s in full:
                for k in range(a.chunks): os.symlink(os.path.join(CONV, f"{s}_c{k}.npz"), os.path.join(tmp, f"{s}_c{k}.npz"))
            h = a.chunks // 2; sizes = [str(x) for x in (50, 100, 200, 500, 1000, 2000, 5000) if x <= h * a.chunk_runs] or [str(h * a.chunk_runs)]
            ok &= subprocess.call([sys.executable, sc("week35_mc_convergence_v1.py"), "--chunks", tmp, "--out-dir", "analysis/week35_run_count", "--test", f"0-{h - 1}", "--ref", f"{h}-{a.chunks - 1}", "--sizes"] + sizes, env=ENV) == 0
    if os.path.isdir(a.step_root) and glob.glob(os.path.join(a.step_root, "*", "g*", "U", "arm_meta_v1.json")):
        ok &= subprocess.call([sys.executable, sc("week35_timing_step_table_v1.py"), "--root", a.step_root, "--out-dir", "analysis/week35_timing_step"], env=ENV, stdout=open(os.path.join(LOGS, "timing_table.log"), "w")) == 0
        say("[tables] timing-step table written (analysis/week35_timing_step/)")
    return ok


def stage_status():
    for s in a.conv_storms: say(f"conv {s}: {len(glob.glob(os.path.join(CONV, s + '_c*.npz')))} of {a.chunks} chunks")
    for s in a.step_storms: say(f"step {s}: {len(glob.glob(os.path.join(a.step_root, s, 'g*', '*', 'arm_meta_v1.json')))} arms finished")
    for p in sorted(glob.glob(os.path.join(LOGS, "*.log")), key=os.path.getmtime)[-8:]:
        t = open(p, errors="replace").read().splitlines(); say(f"  {os.path.basename(p):52s} {t[-1][:100] if t else ''}")
    return True


GR5 = ["campaign", "6", "3", "2", "1"]; GR3 = ["campaign", "3", "1"]
def conv(storms): return run_jobs("conv", conv_jobs(storms, a.chunk_runs, a.chunks, CONV), a.jobs)
def step_main(): return run_jobs("step", step_jobs(STEP_MAIN, GR5, ["U", "W", "Pplus", "V", "Pminus"], a.step_runs, a.step_root) + step_jobs(STEP_MAIN, ["campaign", "3"], ["R"], a.step_runs, a.step_root), a.jobs)
def step_more(): return run_jobs("step", [j for s in a.step_storms if s != STEP_MAIN for j in step_jobs(s, GR3, ["U", "W", "Pplus"], a.step_runs, a.step_root)], a.jobs)

t00 = time.time()
if a.stage == "gate": ok = stage_gate()
elif a.stage == "conv": ok = conv(a.conv_storms) and stage_tables()
elif a.stage == "step": ok = (step_main() if STEP_MAIN in a.step_storms else True) and step_more() and stage_tables()
elif a.stage == "tables": ok = stage_tables()
elif a.stage == "status": ok = stage_status()
else:
    ok = True
    for name, fn in (("conv, first storm", lambda: conv(a.conv_storms[:1])), ("step, 880_9", step_main), ("conv, other storms", lambda: conv(a.conv_storms[1:])), ("step, other storms", step_more)):
        good = fn(); stage_tables(); say(f"PART {name}: {'DONE' if good else 'FAILED'} ({(time.time() - t00) / 60:.0f} min since start)"); ok &= good
say(f"STAGE {a.stage}: {'DONE' if ok else 'FAILED'} ({(time.time() - t00) / 60:.1f} min)"); sys.exit(0 if ok else 1)

"""Week 36 pilot driver: runs the paired legacy / jesse3 arms through scripts/week36_jesse3_label_run_v1.py, a few at a time.

Tiers (run in this order, so the most informative results exist first):
  focus    eight storms, static, both arms, --focus-runs (default 150)
  arrival  four storms, arrival mode, both arms, --arrival-runs (default 40)
  extra    floor 0 h (two storms) and the New Jersey library (one storm), jesse3 arm only
  all      every storm of Jesse's library not in the focus set, static, both arms, --all-runs (default 40)

Outputs go to --root (outside the repository): <root>/<tier>/<mode>/<arm>/cascade_results_nyc_<storm>.json with a
meta_<storm>.json beside it and one log per job under <root>/logs. A job whose meta file exists at the requested size
is skipped, so the driver can be stopped and started again.

  python scripts/week36_jesse3_pilot_driver_v1.py --root /tmp/week36_jesse3 --jobs 2 --tiers focus arrival extra all
"""
import argparse, csv, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
FOCUS = ["geoclaw_2026", "syn_ts_605_5_3p7563", "syn2_t198w16_wl4p722", "syn_ts_880_9_2p6632", "geoclaw_2050", "syn_ts_258_9_3p0022",
         "syn2_t580w24_wl2p439", "syn_ts_914_6_1p2955"]
ARRIVAL = ["geoclaw_2026", "syn_ts_605_5_3p7563", "syn2_t198w16_wl4p722", "syn_ts_880_9_2p6632"]
FLOOR0 = ["geoclaw_2026", "syn_ts_605_5_3p7563"]; NJ = ["syn2_t198w16_wl4p722"]

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--root", required=True); ap.add_argument("--jobs", type=int, default=2)
ap.add_argument("--tiers", nargs="+", default=["focus", "arrival", "extra", "all"], choices=["focus", "arrival", "extra", "all"])
ap.add_argument("--focus-runs", type=int, default=150); ap.add_argument("--arrival-runs", type=int, default=40)
ap.add_argument("--all-runs", type=int, default=40); ap.add_argument("--extra-runs", type=int, default=100)
a = ap.parse_args()
root = os.path.abspath(a.root); os.makedirs(os.path.join(root, "logs"), exist_ok=True)
with open(os.path.join(REPO, "data", "external", "jesse_power_3snap", "storm_map_v1.csv"), newline="") as f:
    ALL = [r["storm_tanmay"] for r in csv.DictReader(f)]


def job(tier, storm, mode, power, n, batch="tanmay_v1", floor=6.0, arm=None):
    arm = arm or power
    out = os.path.join(root, tier, mode, arm)
    argv = [sys.executable, os.path.join(HERE, "week36_jesse3_label_run_v1.py"), "--scenario", storm, "--mode", mode, "--power", power,
            "--batch", batch, "--floor", str(floor), "--n", str(n), "--out", out]
    return (f"{tier}/{mode}/{arm}/{storm}", argv, os.path.join(out, f"meta_{storm}.json"), n)


jobs = []
if "focus" in a.tiers:
    for s in FOCUS:
        for p in ("legacy", "jesse3"):
            jobs.append(job("focus", s, "static", p, a.focus_runs))
if "arrival" in a.tiers:
    for s in ARRIVAL:
        for p in ("legacy", "jesse3"):
            jobs.append(job("arrival", s, "arrival", p, a.arrival_runs))
if "extra" in a.tiers:
    for s in FLOOR0:
        jobs.append(job("extra", s, "static", "jesse3", a.extra_runs, floor=0.0, arm="jesse3_floor0"))
    for s in NJ:
        jobs.append(job("extra", s, "static", "jesse3", a.focus_runs, batch="tanmay_v1_njnet", arm="jesse3_njnet"))
if "all" in a.tiers:
    for s in ALL:
        if s not in FOCUS:
            for p in ("legacy", "jesse3"):
                jobs.append(job("all", s, "static", p, a.all_runs))


def run(j):
    label, argv, meta, n = j
    try:
        if json.load(open(meta)).get("n") == n:
            return label, 0, 0.0, "kept"
    except Exception:
        pass
    log = os.path.join(root, "logs", label.replace("/", "__") + ".log"); t0 = time.time()
    with open(log, "w") as f:
        rc = subprocess.call(argv, cwd=REPO, env=dict(os.environ, PYTHONUNBUFFERED="1"), stdout=f, stderr=subprocess.STDOUT)
    return label, rc, time.time() - t0, "ran"


print(f"[driver] {len(jobs)} jobs, {a.jobs} at a time, root {root}", flush=True); t0 = time.time(); bad = 0
with ThreadPoolExecutor(max_workers=a.jobs) as ex:
    for k, (label, rc, sec, how) in enumerate(ex.map(run, jobs)):
        bad += rc != 0
        print(f"[driver] {k + 1}/{len(jobs)} {label}: {'ok' if rc == 0 else 'FAILED rc=' + str(rc)} ({how}, {sec:.0f}s) | elapsed {(time.time() - t0) / 60:.1f} min", flush=True)
print(f"[driver] DONE: {len(jobs) - bad} ok, {bad} failed, {(time.time() - t0) / 60:.1f} min", flush=True)
sys.exit(1 if bad else 0)

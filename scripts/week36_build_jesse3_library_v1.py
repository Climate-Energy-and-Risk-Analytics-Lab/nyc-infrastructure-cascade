"""Week 36: build the compact three-snapshot power library from one of Jesse's handoff packages.

Jesse's package (handoff_tanmay_v1, or handoff_tanmay_v1_njnet for the run with the New Jersey network) holds, for each
of the 71 storms, 1,000 Monte Carlo runs of his power-flow cascade evaluated at three times: 12 h before the peak,
6 h before the peak, and at the peak. This script copies out only what the cascade simulator needs, so the
repository carries his results and not his code or network model:

  <batch>_runs.csv.gz        one row per storm and run: the substations (his OSI ids) first out of service at each
                             snapshot. A failed node stays failed in his model, so the three lists are disjoint and
                             their running union is the state at each snapshot. The build stops if that is not so.
  <batch>_osi_marginals.csv  his own per-node failure counts per storm and snapshot (mc3_osi_node_failure_pct_*),
                             kept so the loader can be checked against a second, independent output of his.
  batch_summary_<batch>.csv  his one-row-per-storm-and-snapshot summary, as delivered.
  JESSE_README_<batch>.md    his README, as delivered.
  osi_node_ward_assignment_v2.csv, storm_map_v1.csv   node crosswalk and storm-name map, as delivered.
  MANIFEST_<batch>.json      what was read (file counts, sha256 of every output, sha256 of the zip if given).

  python scripts/week36_build_jesse3_library_v1.py --handoff <unzipped handoff_tanmay_v1> --batch tanmay_v1 [--zip <the .zip>]
"""
import argparse, csv, glob, gzip, hashlib, json, os, re, shutil, sys

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--handoff", required=True, help="unzipped package folder (the one holding README.md and Injection_Model/)")
ap.add_argument("--batch", required=True, choices=["tanmay_v1", "tanmay_v1_njnet"])
ap.add_argument("--zip", default="", help="the delivered .zip, for its sha256 in the manifest")
ap.add_argument("--out", default="data/external/jesse_power_3snap")
a = ap.parse_args()

SNAPS = (-12, -6, 0)
suffix = "_njnet" if a.batch.endswith("_njnet") else ""
res = os.path.join(a.handoff, "Injection_Model", "HAZUS_Modeling", "Monte_Carlo", "three_snapshot", a.batch)
im = os.path.join(a.handoff, "Injection_Model")
for p in (res, os.path.join(im, "Grid_modeling", "osi_node_ward_assignment.csv"),
          os.path.join(im, "Floodmaps", "Tanmay", "Tanmay_Nodes", "tanmay_3times_storm_map_v1.csv")):
    if not os.path.exists(p):
        sys.exit(f"STOP: missing {p}")
os.makedirs(a.out, exist_ok=True)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


pat = re.compile(r"^mc3_run_summary_(.+)_line0pct_3snap" + suffix + r"\.csv$")
storms = sorted(m.group(1) for m in (pat.match(os.path.basename(p)) for p in glob.glob(os.path.join(res, "mc3_run_summary_*.csv"))) if m)
if len(storms) != 71:
    sys.exit(f"STOP: expected 71 storms in {res}, found {len(storms)}")

with open(os.path.join(im, "Grid_modeling", "osi_node_ward_assignment.csv"), newline="", encoding="utf-8-sig") as f:
    osi_ids = {r["osi_node_id"] for r in csv.DictReader(f)}
if len(osi_ids) != 175:
    sys.exit(f"STOP: crosswalk has {len(osi_ids)} OSI nodes, expected 175")

runs_path = os.path.join(a.out, f"{a.batch}_runs.csv.gz")
marg_path = os.path.join(a.out, f"{a.batch}_osi_marginals.csv")
n_rows = n_fail = 0
# mtime=0 and a fixed name keep the gzip bytes identical from one build to the next
with open(runs_path, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
    out = csv.writer(_w := __import__("io").TextIOWrapper(gz, encoding="utf-8", newline=""))
    out.writerow(["storm", "run_id", "first_out_m12", "first_out_m6", "first_out_peak", "n_bus_out_peak", "n_lines_tripped_peak", "goethals_rescued_peak"])
    for st in storms:
        per_run = {}
        with open(os.path.join(res, f"mc3_run_summary_{st}_line0pct_3snap{suffix}.csv"), newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                rid, t = int(r["run_id"]), int(r["t_rel_h"])
                if int(r["seed"]) != 42 + rid or t not in SNAPS:
                    sys.exit(f"STOP: {st} run {rid}: unexpected seed {r['seed']} or snapshot hour {t}")
                dead = {x.strip() for x in (r["osi_node_failed_final"] or "").split(";") if x.strip()}
                if len(dead) != int(r["n_osi_node_failed_final"]) or not dead <= osi_ids:
                    sys.exit(f"STOP: {st} run {rid} t {t}: failed-node list does not match its count or the crosswalk")
                per_run.setdefault(rid, {})[t] = (dead, r)
        if sorted(per_run) != list(range(1000)) or any(sorted(v) != list(SNAPS) for v in per_run.values()):
            sys.exit(f"STOP: {st}: expected runs 0..999 with three snapshots each")
        for rid in range(1000):
            d12, d6, d0 = (per_run[rid][t][0] for t in SNAPS)
            if not (d12 <= d6 <= d0):
                sys.exit(f"STOP: {st} run {rid}: a node failed at an earlier snapshot is alive at a later one")
            r0 = per_run[rid][0][1]
            out.writerow([st, rid, ";".join(sorted(d12)), ";".join(sorted(d6 - d12)), ";".join(sorted(d0 - d6)),
                          r0["n_bus_oos_final"], r0["n_lines_overload_tripped"], int(r0["goethals_rescued"] == "True")])
            n_rows += 1; n_fail += len(d0)
    _w.flush()

with open(marg_path, "w", newline="") as f:
    out = csv.writer(f)
    out.writerow(["storm", "osi_node_id", "n_failed_m12", "n_failed_m6", "n_failed_peak", "n_own_flood_peak", "n_ward_bus_peak", "n_both_peak"])
    for st in storms:
        with open(os.path.join(res, f"mc3_osi_node_failure_pct_{st}_line0pct_3snap{suffix}.csv"), newline="", encoding="utf-8-sig") as g:
            rows = list(csv.DictReader(g))
        if {r["osi_node_id"] for r in rows} != osi_ids:
            sys.exit(f"STOP: {st}: marginals file does not list the 175 crosswalk nodes")
        for r in sorted(rows, key=lambda r: r["osi_node_id"]):
            out.writerow([st, r["osi_node_id"], r["n_failed_t-12"], r["n_failed_t-6"], r["n_failed_t+0"], r["n_own_flood_t+0"], r["n_ward_bus_t+0"], r["n_both_t+0"]])

copies = {
    os.path.join(res, f"batch_summary_{a.batch}.csv"): f"batch_summary_{a.batch}.csv",
    os.path.join(a.handoff, "README.md"): f"JESSE_README_{a.batch}.md",
    os.path.join(im, "Grid_modeling", "osi_node_ward_assignment.csv"): "osi_node_ward_assignment_v2.csv",
    os.path.join(im, "Floodmaps", "Tanmay", "Tanmay_Nodes", "tanmay_3times_storm_map_v1.csv"): "storm_map_v1.csv",
}
for src, name in copies.items():
    dst = os.path.join(a.out, name)
    if os.path.exists(dst) and sha(dst) != sha(src):
        sys.exit(f"STOP: {dst} exists with different content; the two packages disagree on {name}")
    shutil.copyfile(src, dst)

manifest = {"batch": a.batch, "storms": len(storms), "runs_per_storm": 1000, "snapshots_h": list(SNAPS), "rows": n_rows,
            "node_failures_at_peak": n_fail, "source_zip": os.path.basename(a.zip) if a.zip else None,
            "source_zip_sha256": sha(a.zip) if a.zip else None,
            "files": {n: sha(os.path.join(a.out, n)) for n in [os.path.basename(runs_path), os.path.basename(marg_path)] + sorted(copies.values())}}
with open(os.path.join(a.out, f"MANIFEST_{a.batch}.json"), "w") as f:
    json.dump(manifest, f, indent=1)
print(f"[written] {a.out}: {a.batch}, {len(storms)} storms x 1000 runs, {n_fail:,} node failures at the peak "
      f"({n_fail / n_rows:.3f} per run), runs file {os.path.getsize(runs_path) / 1e6:.2f} MB")

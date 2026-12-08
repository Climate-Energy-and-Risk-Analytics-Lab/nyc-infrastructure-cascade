"""Week 35: one independent chunk of static simulator runs for the run-count (convergence) study.

Chunk k uses fragility generator 42 + 1000k and buffer generator 43 + 1000k, so chunk 0 repeats the production
draws (generators 42 / 43) and every other chunk is independent of it and of each other. The committed engine is
used unchanged (looks at 0/6/24/48/96 h). Saved per chunk, outside the repository: for every run and site, failed
by 6/24/48/96 h (bit-packed), the number of flood seeds per run, and the wall time.

  python scripts/week35_sim_chunks_v1.py --repo . --storm syn2_t580w24_wl2p439 --chunk 0 --runs 1000 --npz /tmp/week35/conv/<storm>_c0.npz
"""
import argparse, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import week34_audit_common_v1 as C

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--repo", default="."); ap.add_argument("--storm", required=True); ap.add_argument("--chunk", type=int, required=True)
ap.add_argument("--runs", type=int, default=1000); ap.add_argument("--npz", required=True)
a = ap.parse_args()

npz = os.path.abspath(a.npz); fseed, bseed = 42 + 1000 * a.chunk, 43 + 1000 * a.chunk
C.setup(a.repo); w = C.load_world(a.storm); E = C.engines(w.cj)
pos = {i: k for k, i in enumerate(w.ids)}; Hh = np.array(C.HORIZONS)
Y = np.zeros((a.runs, len(w.ids), 4), dtype=np.uint8); seeds = np.zeros(a.runs, dtype=np.int32); t0 = time.time()
for r, u, Gs in C.draws(w, a.runs, fseed, bseed):
    s = C.seeds_from(w, u, w.p_ref); seeds[r] = len(s)
    _, ft, _ = E["grid"](Gs, s, w.ctx, time_steps=C.GRID)
    for nid, t in ft.items(): Y[r, pos[nid]] = (t <= Hh)
    if (r + 1) % 100 == 0 or r + 1 == a.runs: print(f"[chunk] {a.storm} chunk {a.chunk} (generators {fseed}/{bseed}) run {r + 1}/{a.runs}  {time.time() - t0:.0f}s", flush=True)
sec = time.time() - t0
os.makedirs(os.path.dirname(npz), exist_ok=True)
np.savez_compressed(npz, bits=np.packbits(Y, axis=None), shape=np.array(Y.shape), storm=a.storm, chunk=a.chunk, fseed=fseed, bseed=bseed,
                    seeds_per_run=seeds, seconds=sec, node_ids=np.array(w.ids), node_types=np.array(w.types), git_head=C.git_head(), engine=E["source_sha"])
print(f"[written] {os.path.basename(npz)}  runs {a.runs}  {sec:.0f}s  ({sec / a.runs:.3f} s per run)  mean failed by 96 h {Y[:, :, 3].sum(1).mean():.1f}  mean seeds {seeds.mean():.1f}")

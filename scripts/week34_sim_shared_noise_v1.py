"""Week 34 audit: does a nearest-storm lookup gain from sharing the test storm's random draws?

simulate   n static runs of one storm with given fragility / buffer seeds (as committed engine); saves, per run and
           site, the failed-by indicators at 6/24/48/96 h (bit-packed .npz, outside the repository).
score      scores four predictors against the target storm's frequencies (audit scoring, clip 1e-7):
             the lookup neighbour simulated with the SAME seeds as the target,
             the lookup neighbour simulated with DIFFERENT seeds,
             an independent replicate of the target storm itself,
             and the split-half benchmark of the target;
           plus a bootstrap over runs (target and same-seed neighbour resampled with the same run indices).

Usage:
  python scripts/week34_sim_shared_noise_v1.py simulate --repo . --storm <storm> --runs 600 --fseed 42 --bseed 43 --npz <file>
  python scripts/week34_sim_shared_noise_v1.py score --target <npz> --same <npz> --diff <npz> --self <npz> --out <json>
"""
import argparse, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import week34_audit_common_v1 as C

ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
s = sub.add_parser("simulate"); s.add_argument("--repo", default="."); s.add_argument("--storm", required=True); s.add_argument("--runs", type=int, default=600)
s.add_argument("--fseed", type=int, default=42); s.add_argument("--bseed", type=int, default=43); s.add_argument("--npz", required=True)
c = sub.add_parser("score")
for k in ("target", "same", "diff", "self"): c.add_argument("--" + k, required=True)
c.add_argument("--boot", type=int, default=300); c.add_argument("--out", default="")
a = ap.parse_args()

def load(path):
    z = np.load(path); shp = tuple(z["shape"]); return np.unpackbits(z["bits"])[: int(np.prod(shp))].reshape(shp), str(z["storm"]), int(z["fseed"]), int(z["bseed"])

if a.cmd == "simulate":
    npz = os.path.abspath(a.npz); C.setup(a.repo); w = C.load_world(a.storm); E = C.engines(w.cj)
    pos = {i: k for k, i in enumerate(w.ids)}; Hh = np.array(C.HORIZONS); Y = np.zeros((a.runs, len(w.ids), 4), dtype=np.uint8); t0 = time.time()
    for r, u, Gs in C.draws(w, a.runs, a.fseed, a.bseed):
        _, ft, _ = E["grid"](Gs, C.seeds_from(w, u, w.p_ref), w.ctx, time_steps=C.GRID)
        for nid, t in ft.items(): Y[r, pos[nid]] = (t <= Hh)
        if (r + 1) % 100 == 0 or r + 1 == a.runs: print(f"[shared-noise] {a.storm} seeds {a.fseed}/{a.bseed} run {r + 1}/{a.runs}  {time.time() - t0:.0f}s", flush=True)
    os.makedirs(os.path.dirname(npz), exist_ok=True)
    np.savez_compressed(npz, bits=np.packbits(Y, axis=None), shape=np.array(Y.shape), storm=a.storm, fseed=a.fseed, bseed=a.bseed)
    print(f"[written] {npz}  mean failed by 96 h {Y[:, :, 3].sum(1).mean():.1f}")
else:
    def sb(p, t, eps=1e-7):
        p = np.clip(p, eps, 1 - eps); return float(-(t * np.log(p) + (1 - t) * np.log(1 - p)).mean())
    def ent(t):
        m = (t > 0) & (t < 1); o = np.zeros_like(t); o[m] = -(t[m] * np.log(t[m]) + (1 - t[m]) * np.log(1 - t[m])); return float(o.mean())
    (T, ts, tf, tb), (S, ss, sf, sbd), (D, ds, df_, dbd), (R, rs, rf, rb) = (load(p) for p in (a.target, a.same, a.diff, a.self))
    assert (tf, tb) == (sf, sbd) and ts != ss and ds == ss and (df_, dbd) != (tf, tb) and rs == ts and (rf, rb) != (tf, tb), "STOP: the four files are not target / same-seed neighbour / different-seed neighbour / replicate"
    n = T.shape[0]; Tm = T.reshape(n, -1).astype(np.float64); pi = Tm.mean(0); e = ent(pi)
    rows = {"split-half of the target": 0.5 * (sb(Tm[: n // 2].mean(0), Tm[n // 2:].mean(0)) + sb(Tm[n // 2:].mean(0), Tm[: n // 2].mean(0))),
            "lookup neighbour, same seeds": sb(S.reshape(S.shape[0], -1).mean(0), pi), "lookup neighbour, different seeds": sb(D.reshape(D.shape[0], -1).mean(0), pi),
            "target storm, independent replicate": sb(R.reshape(R.shape[0], -1).mean(0), pi)}
    print(f"\n== target {ts} ({n} runs, seeds {tf}/{tb}); neighbour {ss}; entropy of target {e:.5f}; uncertain cells {((pi > 0) & (pi < 1)).mean():.1%}")
    for k, v in rows.items(): print(f"  {k:38s} loss {v:.5f}   above target entropy {v - e:.5f}")
    keep = (T.reshape(n, -1).any(0) | S.reshape(S.shape[0], -1).any(0) | D.reshape(D.shape[0], -1).any(0) | R.reshape(R.shape[0], -1).any(0)); scale = float(keep.mean())
    t_, s_, d_, r_ = (x.reshape(x.shape[0], -1)[:, keep].astype(np.float32) for x in (T, S, D, R)); rng = np.random.default_rng(0); o = []
    for b in range(a.boot):
        i = rng.integers(0, n, n); tt = t_[i].mean(0)
        o.append((sb(s_[i].mean(0), tt), sb(d_[rng.integers(0, d_.shape[0], d_.shape[0])].mean(0), tt), sb(r_[rng.integers(0, r_.shape[0], r_.shape[0])].mean(0), tt)))
    o = np.array(o) * scale; d1, d2 = o[:, 1] - o[:, 0], o[:, 2] - o[:, 0]
    q = lambda x: {"mean": float(x.mean()), "p05": float(np.quantile(x, .05)), "p95": float(np.quantile(x, .95)), "share_positive": float((x > 0).mean())}
    print(f"  bootstrap ({a.boot} resamples): different-seed neighbour minus same-seed neighbour {q(d1)}")
    print(f"  bootstrap ({a.boot} resamples): independent replicate minus same-seed neighbour {q(d2)}")
    C.dump(a.out, {"script": "week34_sim_shared_noise_v1", "target": ts, "neighbour": ss, "runs": n, "target_entropy": e, "loss": rows,
                   "above_entropy": {k: v - e for k, v in rows.items()}, "boot_diff_minus_same": q(d1), "boot_replicate_minus_same": q(d2)})

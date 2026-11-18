"""Week 34 audit: shared loaders and in-memory engine variants.

Nothing here edits the repository. Variants of the cascade engine are built by patching a COPY of
simulate_cascade_joint's source in memory; if that source differs from the audited commit the build stops.

Seeding follows the production runner: fragility generator 42, buffer generator 43, one uniform per site per run
in node-file order, buffers drawn per run in edge order (src/simulation/multi_scenario_runner.py).
"""
import os, sys, json, inspect, hashlib, subprocess
import numpy as np

NODES = "data/graph_v1_frozen/nyc_infra_nodes_all_flood.geojson"
GRAPH = "data/graph_v1_frozen/nyc_infra_graph_all_flood.graphml"
DEPTH_TABLES = ("data/flood/jesse22_node_depths_v1.csv", "data/flood/gissr48_node_depths_v1.csv")
BUFFER_CFG = "config/buffer_distributions.yaml"
GRID = [0, 6, 24, 48, 96]
HORIZONS = (6, 24, 48, 96)
SYSTEMS = ("power", "telecom", "hospital", "subway", "water", "fuel")


def setup(repo):
    repo = os.path.abspath(repo)
    os.chdir(repo)
    for p in (os.path.join(repo, "src", "simulation"), repo):
        if p not in sys.path:
            sys.path.insert(0, p)
    return repo


def git_head():
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


class World:
    pass


def load_nodes():
    feats = json.load(open(NODES))["features"]
    P = [f["properties"] for f in feats]
    w = World()
    w.props = P
    w.ids = [p["node_id"] for p in P]
    w.types = [p["infra_type"] for p in P]
    w.type_of = dict(zip(w.ids, w.types))
    w.name_of = {p["node_id"]: (p.get("name") or p["node_id"]) for p in P}
    w.ext = np.array([str(p.get("external")).lower() in ("true", "1", "yes") for p in P])
    return w


def depth_columns():
    import pandas as pd
    cols = {}
    for csv in DEPTH_TABLES:
        for c in pd.read_csv(csv, nrows=0).columns:
            if c.startswith("flood_") and c.endswith("_depth_m"):
                cols[c[len("flood_"):-len("_depth_m")]] = csv
    return cols


def load_world(storm, need_graph=True):
    import pandas as pd
    from fragility import failure_probability_vectorized
    w = load_nodes()
    w.storm = storm
    col = f"flood_{storm}_depth_m"
    tab = None
    for csv in DEPTH_TABLES:
        df = pd.read_csv(csv, usecols=lambda c: c in ("node_id", col))
        if col in df.columns:
            tab = dict(zip(df["node_id"], df[col].fillna(0.0)))
    if tab is None:
        raise SystemExit(f"STOP: storm '{storm}' has no depth column in {DEPTH_TABLES}")
    w.depth = np.array([tab.get(i, 0.0) for i in w.ids], dtype=float)
    w.p_all = failure_probability_vectorized(w.depth, w.types)      # every wet site may seed
    w.p_ref = w.p_all.copy()
    w.p_ref[w.ext] = 0.0                                            # production: external sites never seed
    if need_graph:
        import cascade_joint as cj
        from cascade_sim import load_graph
        from src.cascade.stochastic_buffer import load_buffer_config, sample_stochastic_graph
        w.cj = cj
        w.G = load_graph(GRAPH)
        w.ctx = cj.build_intra_context(w.G)
        w.cfg = load_buffer_config(BUFFER_CFG)
        w._sample = sample_stochastic_graph
    return w


def draws(w, n, fseed=42, bseed=43):
    """Yield (run index, per-site uniforms, graph with sampled buffers), exactly as the production runner draws."""
    frng, brng = np.random.default_rng(fseed), np.random.default_rng(bseed)
    for r in range(n):
        u = frng.random(len(w.ids))
        Gs = w._sample(w.G, rng=brng, config=w.cfg)
        yield r, u, Gs


def seeds_from(w, u, probs):
    return {w.ids[i] for i in np.nonzero(u < probs)[0]}


def without_links(Gs, edge_type):
    Gb = Gs.copy()
    Gb.remove_edges_from([(a, b) for a, b, d in Gs.edges(data=True) if d.get("edge_type") == edge_type])
    return Gb


_STAMP = 'fail_time[node] = float(t)\n                            cause[node] = "inter"'
_CAUSE = 'cause[node] = "inter"'
_EXACT_BLOCK = '''            changed = True
            while changed:
                changed = False
                for node in G.nodes():
                    if node in fail_time and cause.get(node) != "inter":
                        continue
                    best = min((fail_time[s] + b for s, b in incoming.get(node, ()) if s in fail_time), default=float("inf"))
                    if best <= t + _eps and best < fail_time.get(node, float("inf")) - 1e-12:
                        fail_time[node] = best
                        cause[node] = "inter"
                        changed = True
'''


def engines(cj):
    """grid  = as committed (a dependency failure is stamped at the grid look)
       cause = as committed, with the firing link type recorded in `cause` ('link:<edge_type>')
       naive = stamp min(source + buffer) over the sources failed so far; failed nodes never revisited
       exact = earliest-time relaxation to convergence at each look (dependency-killed nodes may be lowered);
               the within-system rules are still evaluated at grid looks"""
    src = inspect.getsource(cj.simulate_cascade_joint)
    if src.count(_STAMP) != 1 or src.count(_CAUSE) != 1 or "            # (b) intra closure" not in src:
        raise SystemExit("STOP: simulate_cascade_joint differs from the audited source; do not edit this script, report it")

    def build(s):
        ns = dict(vars(cj))
        exec(s, ns)
        return ns["simulate_cascade_joint"]

    a = src.index("            changed = True\n            while changed:")
    b = src.index("            # (b) intra closure")
    return {
        "grid": cj.simulate_cascade_joint,
        "cause": build(src.replace(_CAUSE, "cause[node] = 'link:' + G.edges[src, node].get('edge_type', '?')")),
        "naive": build(src.replace(_STAMP, 'fail_time[node] = min(fail_time[s] + b for s, b in incoming.get(node, ()) '
                                           'if s in fail_time and fail_time[s] + b <= t + _eps)\n'
                                           '                            cause[node] = "inter"')),
        "exact": build(src[:a] + _EXACT_BLOCK + src[b:]),
        "source_sha": hashlib.sha256(src.encode()).hexdigest()[:12],
    }


def failed_by(ft, horizons=HORIZONS):
    t = np.fromiter(ft.values(), dtype=float, count=len(ft))
    return [int((t <= h).sum()) for h in horizons]


def two_groups(x):
    """Largest empty interval between sorted values, as a share of the range; groups on either side of it.
    No distributional assumption. Returns a dict; 'separated' is True when the gap exceeds a quarter of the range
    and each side holds at least 2 % of the runs."""
    x = np.sort(np.asarray(x, dtype=float))
    n = len(x)
    if n < 10 or x[-1] == x[0]:
        return {"separated": False, "gap_share": 0.0}
    lo, hi = max(1, int(0.02 * n)), min(n - 1, n - int(0.02 * n))
    gaps = np.diff(x)
    k = lo - 1 + int(np.argmax(gaps[lo - 1:hi]))
    out = {"gap_from": float(x[k]), "gap_to": float(x[k + 1]), "gap_share": float((x[k + 1] - x[k]) / (x[-1] - x[0])),
           "low_mean": float(x[:k + 1].mean()), "low_share": float((k + 1) / n),
           "high_mean": float(x[k + 1:].mean()), "high_share": float((n - k - 1) / n)}
    out["separated"] = bool(out["gap_share"] > 0.25)
    try:
        import diptest
        out["dip_p"] = float(diptest.diptest(x)[1])
    except Exception:
        out["dip_p"] = None
    return out


def dump(path, obj):
    if path:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w") as f:
            json.dump(obj, f, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
        print(f"[written] {path}")

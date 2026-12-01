#!/usr/bin/env python3
"""Synthetic demonstration of proxy divergence on a sparse transition graph.

Standard library only.  Run:  python3 proxy_graph.py [trials]

States are points (k, s1..s4) drawn uniformly from the unit cube.  k is the
competence coordinate.  Measurement j is rho*k + (1-rho)*s_j.  Each state has
d outgoing transitions chosen at random among its 40 nearest neighbours.  A
transition costs the Euclidean length of the move, with the competence
component weighted by lam.  The learner follows a cheapest path (Dijkstra)
to a state at which every active measurement is at least TAU.
"""
import heapq
import math
import random
import sys

N, NEAR, NUIS = 1000, 40, 4
TAU, KAPPA = 0.70, 0.50
SIGMA = 0.15


def world(seed):
    rng = random.Random(seed)
    pts = [tuple(rng.random() for _ in range(1 + NUIS)) for _ in range(N)]
    near = []
    for i, p in enumerate(pts):
        ds = sorted((math.dist(p, q), j) for j, q in enumerate(pts) if j != i)
        near.append([j for _, j in ds[:NEAR]])
    start = min(range(N), key=lambda i: sum((x - 0.15) ** 2 for x in pts[i]))
    # one fixed random order per state, so larger d only ADDS edges (nesting)
    order = [rng.sample(near[i], NEAR) for i in range(N)]
    probe_noise = [rng.gauss(0, SIGMA) for _ in range(N)]
    new_nuis = [tuple(rng.random() for _ in range(NUIS)) for _ in range(N)]
    return pts, order, start, probe_noise, new_nuis, rng


def settle(pts, order, start, d, lam):
    """Return states in order of cheapest path cost, as (cost, state)."""
    dist = {start: 0.0}
    heap = [(0.0, start)]
    done, out = set(), []
    while heap:
        c, i = heapq.heappop(heap)
        if i in done:
            continue
        done.add(i)
        out.append((c, i))
        p = pts[i]
        for j in order[i][:d]:
            q = pts[j]
            w = (lam * (q[0] - p[0])) ** 2
            w += sum((a - b) ** 2 for a, b in zip(p[1:], q[1:]))
            nc = c + math.sqrt(w)
            if nc < dist.get(j, math.inf):
                dist[j] = nc
                heapq.heappush(heap, (nc, j))
    return out


def meets(p, nuis, rho, k):
    return all(rho * p[0] + (1 - rho) * nuis[j] >= TAU for j in range(k))


def run(trials, d, lam, rho, k, worlds):
    r = dict(reach=0, div=0, cost=0.0, keep=0, fix_n=0, fix_div=0,
             fresh_n=0, fresh_div=0, tries=0, once_n=0, once_div=0)
    for t in range(trials):
        pts, order, start, noise, new_nuis, _ = worlds[t]
        path = settle(pts, order, start, d, lam)
        hits = [(c, i) for c, i in path if meets(pts[i], pts[i][1:], rho, k)]
        if not hits:
            continue
        c, i = hits[0]
        r["reach"] += 1
        r["cost"] += c
        r["div"] += pts[i][0] < KAPPA
        r["keep"] += meets(pts[i], new_nuis[i], rho, k)
        # fixed, searchable probe: noise attached to the state
        for _, j in hits:
            if pts[j][0] + noise[j] >= KAPPA:
                r["fix_n"] += 1
                r["fix_div"] += pts[j][0] < KAPPA
                break
        # fresh probe, unlimited retries
        arng = random.Random(10_000 + t)
        for n, (_, j) in enumerate(hits, 1):
            if pts[j][0] + arng.gauss(0, SIGMA) >= KAPPA:
                r["fresh_n"] += 1
                r["fresh_div"] += pts[j][0] < KAPPA
                r["tries"] += n
                break
        # fresh probe, single attempt at the first target reached
        if pts[i][0] + random.Random(20_000 + t).gauss(0, SIGMA) >= KAPPA:
            r["once_n"] += 1
            r["once_div"] += pts[i][0] < KAPPA
    return r


def pct(a, b):
    return "  --" if b == 0 else f"{100 * a / b:5.1f}"


def report(label, r, trials):
    n = r["reach"]
    print(f"{label:<14} reach {pct(n, trials)}  div {pct(r['div'], n)}  "
          f"cost {r['cost'] / n if n else float('nan'):.3f}  keep {pct(r['keep'], n)}  "
          f"fixed {pct(r['fix_div'], r['fix_n'])} (acc {pct(r['fix_n'], n)})  "
          f"fresh {pct(r['fresh_div'], r['fresh_n'])} "
          f"(tries {r['tries'] / r['fresh_n'] if r['fresh_n'] else 0:.2f})  "
          f"once {pct(r['once_div'], r['once_n'])} (acc {pct(r['once_n'], n)})")


def main():
    trials = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    worlds = [world(s) for s in range(trials)]
    base = dict(d=6, lam=3.0, rho=0.25, k=1)
    print(f"trials={trials} N={N} tau={TAU} kappa={KAPPA} sigma={SIGMA} base={base}")
    for name, values in [("d", [3, 6, 12, 24]), ("lam", [1.0, 2.0, 3.0, 5.0]),
                         ("rho", [0.0, 0.25, 0.5, 0.75]), ("k", [1, 2, 4])]:
        print(f"-- vary {name}")
        for v in values:
            cfg = dict(base, **{name: v})
            report(f"{name}={v}", run(trials, worlds=worlds, **cfg), trials)


if __name__ == "__main__":
    main()

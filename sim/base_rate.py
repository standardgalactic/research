#!/usr/bin/env python3
"""Share of the target region (uniform states) that lies below KAPPA."""
import random
TAU, KAPPA, M = 0.70, 0.50, 2_000_000
rng = random.Random(1)
for rho, k in [(0,1),(0.25,1),(0.5,1),(0.75,1),(0.25,2),(0.25,4)]:
    hit = low = 0
    for _ in range(M):
        c = rng.random()
        if all(rho*c + (1-rho)*rng.random() >= TAU for _ in range(k)):
            hit += 1; low += c < KAPPA
    print(f"rho={rho} k={k} target share {hit/M:.4f} below-kappa {100*low/hit:.1f}")

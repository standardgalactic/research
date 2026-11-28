"""Randomized checks of properties claimed in draft 0.8. Seeds are fixed."""
import json
import random
import unittest

import authority as A
import resolver as V
from make_fixtures import occ, rev


def history(rng):
    """Three revisions that cut, reorder, and drop pieces of one recording."""
    revs = {"r1": rev({"k0": occ("a", 0, 60, 0)}, {"P0": ["k0"]})}
    n = 0
    for here, before in (("r2", "r1"), ("r3", "r2")):
        occs, passages, edges, occ_edges, at = {}, {}, [], [], 0
        old = list(revs[before]["passages"].items())
        rng.shuffle(old)
        for passage, ks in old:
            src = revs[before]["occurrences"][ks[0]]
            lo, hi = src["source"]
            if len(old) == 1 and rng.random() < 0.5:
                # keep the identifier while trimming or widening the interval
                a = rng.randrange(0, 59)
                b = rng.randrange(a + 1, 61)
                if max(a, lo) < min(b, hi):
                    occs = {ks[0]: occ("a", a, b, 0)}
                    passages = {passage: [ks[0]]}
                    edges = [[passage, passage, "replaced"]]
                    continue
            cut = rng.randrange(lo, hi + 1)
            for a, b in ((lo, cut), (cut, hi)):
                if a == b or rng.random() < 0.25:
                    continue
                n += 1
                k, p = "k%d" % n, "P%d" % n
                occs[k], passages[p] = occ("a", a, b, at), [k]
                at += rng.choice([1, 2])
                if rng.random() < 0.8:
                    edges.append([passage, p, "split"])
                    occ_edges.append([ks[0], k])
        revs[here] = rev(occs, passages, [before], {before: edges}, {before: occ_edges})
    return {"assets": {"a": 100}, "revisions": revs, "derivations": {}}


def reorder(x, rng):
    if isinstance(x, dict):
        keys = list(x)
        rng.shuffle(keys)
        return {k: reorder(x[k], rng) for k in keys}
    if isinstance(x, list):
        return [reorder(v, rng) for v in x]
    return x


class Resolution(unittest.TestCase):
    def test_interval_parts_agree_with_every_point(self):
        for seed in range(300):
            world = history(random.Random(seed))
            part = {"passage": "P0", "occurrence": "k0", "asset": "a",
                    "position": 0, "end": 60}
            got = V.resolve_interval(world, {"revision": "r1", "parts": [part]}, "r3")
            for p in got["parts"]:
                lo, hi = int(V.Q(*map(int, p["from"]))), int(V.Q(*map(int, p["to"])))
                sets = set()
                for j in range(lo, hi):
                    point = V.resolve(world, dict(part, revision="r1", position=j), "r3")
                    sets.add(tuple((c["occurrence"], tuple(c["attributes"]))
                                   for c in point["candidates"]))
                    self.assertEqual(p["candidates"],
                                     [c["occurrence"] for c in point["candidates"]], seed)
                self.assertEqual(len(sets), 1, (seed, p))
                alone = V.resolve_interval(
                    world, {"revision": "r1", "parts": [dict(part, position=lo, end=hi)]}, "r3")
                self.assertEqual(alone["summary"], V.resolve(
                    world, dict(part, revision="r1", position=lo), "r3")["summary"], (seed, p))

    def test_determinacy_under_record_order(self):
        for seed in range(300):
            rng = random.Random(seed)
            world = history(rng)
            ref = {"revision": "r1", "passage": "P0", "occurrence": "k0",
                   "asset": "a", "position": rng.randrange(60)}
            first = V.resolve(world, ref, "r3")
            # object key order carries no meaning; list order is left alone
            shuffled = {k: ({kk: reorder(vv, rng) for kk, vv in
                             sorted(v.items(), key=lambda _: rng.random())})
                        for k, v in world.items()}
            self.assertEqual(json.dumps(first), json.dumps(V.resolve(shuffled, ref, "r3")), seed)


class Authority(unittest.TestCase):
    def test_removing_a_grant_never_permits_more(self):
        rng = random.Random(1)
        resources = "wxyz"
        for _ in range(2000):
            grants = [{"resource": r, "capabilities": [["n", "play", "main"]]}
                      for r in resources if rng.random() < 0.7]
            limits = [{"kind": "exclude-paid"}] if rng.random() < 0.5 else []
            events = [{"resource": r, "role": "n", "operation": "play",
                       "region": "main", "paid": p} for r in resources for p in (0, 1)]
            before = [A.permitted(grants, limits, e) for e in events]
            after = [A.permitted(grants[1:], limits, e) for e in events]
            self.assertTrue(all(b or not a for a, b in zip(after, before)))


if __name__ == "__main__":
    unittest.main()

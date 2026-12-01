#!/usr/bin/env python3
"""A learner that searches for its own procedures and keeps what it adopts.

Standard library only.  Run:  python3 repertoire.py [runs]

An item shows two operands a, b at sheet position n; the correct answer is
a + b.  A procedure is an expression over a, b, n, 1, 2 with at most three
operators.  Its cost is OP per operator, 1 per constant, r per distinct
operand read from the question, and 1 for reading the position.  After each
item the learner adopts a cheapest procedure matching every answer seen.
The last adopted procedure is then stored as a chunk: its internal work
costs 1, while the quantities it reads must still be read.
"""
import itertools
import random
import sys

OP, ITEMS = 3, 12
OPS = [("+", lambda x, y: x + y), ("-", lambda x, y: x - y),
       ("*", lambda x, y: x * y)]


def items(env, rng):
    ordered = [(n, n + 1) for n in range(1, ITEMS + 1)]
    if env == "shuffled":
        rng.shuffle(ordered)
    out = []
    for n, (a, b) in enumerate(ordered, 1):
        if env == "varied" or (env == "mixed" and n % 4 == 0):
            a, b = rng.randint(1, 20), rng.randint(1, 20)
        out.append((a, b, n))
    return out


def expressions(probe, chunk=None):
    """Yield (text, values on probe, reads, fixed cost), at most 3 operators."""
    leaves = [("a", tuple(p[0] for p in probe), frozenset("a"), 0),
              ("b", tuple(p[1] for p in probe), frozenset("b"), 0),
              ("n", tuple(p[2] for p in probe), frozenset("n"), 0),
              ("1", (1,) * len(probe), frozenset(), 1),
              ("2", (2,) * len(probe), frozenset(), 1)]
    if chunk:
        text, fn, reads = chunk
        leaves.append(("C", tuple(fn(*p) for p in probe), reads, 1))
    level = {0: leaves}
    yield from leaves
    for size in (1, 2, 3):
        made = []
        for left in range(size):
            for x, y in itertools.product(level[left], level[size - 1 - left]):
                for sym, f in OPS:
                    e = (f"({x[0]}{sym}{y[0]})",
                         tuple(map(f, x[1], y[1])),
                         x[2] | y[2], x[3] + y[3] + OP)
                    if size < 3:
                        made.append(e)
                    yield e
        level[size] = made


def cost(reads, fixed, r):
    return fixed + r * len(reads - {"n"}) + ("n" in reads)


def compile_expr(text):
    return eval("lambda a, b, n: " + text)  # text is generated above only


def practise(pool, sheet, r, rng):
    """pool entries: (cost, text, fn).  Returns the procedure after each item."""
    alive, history = pool, []
    for a, b, n in sheet:
        alive = [e for e in alive if e[2](a, b, n) == a + b]
        low = min(e[0] for e in alive)
        history.append(rng.choice([e for e in alive if e[0] == low]))
    return history


HELD_OUT = {
    "(a+b)+1": lambda a, b, n: a + b + 1,
    "(a+b)*2": lambda a, b, n: (a + b) * 2,
    "(a+b)+a": lambda a, b, n: a + b + a,
    "(a+b)*b": lambda a, b, n: (a + b) * b,
    "(a+b)*a+b": lambda a, b, n: (a + b) * a + b,
    "(a+b)*(a+b)": lambda a, b, n: (a + b) ** 2,
}


def main():
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    prng = random.Random(99)
    probe = [(prng.randint(1, 50), prng.randint(1, 50), prng.randint(1, 50))
             for _ in range(24)]
    base = list(expressions(probe))
    goal = {k: tuple(f(*p) for p in probe) for k, f in HELD_OUT.items()}
    memo = {}

    def future(chunk_text, r):
        """Mean cheapest cost of the held-out tasks with an optional chunk."""
        key = (chunk_text, r)
        if key not in memo:
            chunk = None
            if chunk_text:
                fn = compile_expr(chunk_text)
                reads = frozenset(v for v in "abn" if v in chunk_text)
                chunk = (chunk_text, fn, reads)
            best = {}
            wanted = {v: k for k, v in goal.items()}
            for _, vals, reads, fixed in expressions(probe, chunk):
                k = wanted.get(vals)
                if k is not None:
                    c = cost(reads, fixed, r)
                    best[k] = min(c, best.get(k, c))
            assert len(best) == len(goal)
            memo[key] = sum(best.values()) / len(best)
        return memo[key]

    print(f"runs={runs} items={ITEMS} operator_cost={OP} expressions={len(base)}")
    print("r  env       sound  uses_n  skips  cost_last  held_out  empty  top")
    for r in (1, 2, 4, 6, 8):
        # cheapest tree for each distinct behaviour on a wide set of inputs
        cheapest = {}
        for text, vals, reads, fixed in base:
            c = cost(reads, fixed, r)
            have = cheapest.get(vals)
            if have is None or c < have[0]:
                cheapest[vals] = (c, [text])
            elif c == have[0]:
                have[1].append(text)
        pool = sorted(((c, t[0], compile_expr(t[0]))
                       for c, t in cheapest.values()), key=lambda e: (e[0], e[1]))
        for env in ("ordered", "shuffled", "mixed", "varied"):
            sound = uses_n = skips = last = held = 0.0
            tally = {}
            for run in range(runs):
                rng = random.Random(1000 * r + run)
                sheet = items(env, rng)
                hist = practise(pool, sheet, r, rng)
                c, text, fn = hist[-1]
                ok = all(fn(*p) == p[0] + p[1] for p in probe)
                sound += ok
                uses_n += "n" in text
                skips += not ("a" in text and "b" in text)
                last += c
                held += future(text if any(s in text for s in "+-*") else None, r)
                tally[text] = tally.get(text, 0) + 1
            top = max(tally, key=tally.get)
            print(f"{r:<2} {env:<9} {100*sound/runs:5.1f}  {100*uses_n/runs:6.1f}  "
                  f"{100*skips/runs:5.1f}  {last/runs:9.2f}  {held/runs:8.2f}  "
                  f"{future(None, r):5.2f}  {top} ({tally[top]})", flush=True)


if __name__ == "__main__":
    main()

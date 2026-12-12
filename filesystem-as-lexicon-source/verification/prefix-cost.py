"""Distinguishing length of names under an explicit termination symbol.
For a vocabulary V and name x, d_V(x) = 1 + max over y != x of LCP(x+T, y+T), where T is a
terminator that occurs in no name. A name that is a proper prefix of another therefore
costs len(x)+1 (the full name plus the terminator, i.e. an exact-match selection).
The cost of selecting by Tab completion adds one key and is not included in the means.
Name lists are read from fixtures/ so that results can be reproduced on any machine."""
import random, statistics
def lcp(a, b):
    k = 0
    while k < min(len(a), len(b)) and a[k] == b[k]: k += 1
    return k
def dist_len(names):
    names = sorted(set(names)); out = []
    for i, n in enumerate(names):
        best = 0
        for j in (i - 1, i + 1):
            if 0 <= j < len(names): best = max(best, lcp(n + '\0', names[j] + '\0'))
        out.append((n, len(n), best + 1))
    return out
def prefix_free(names):
    s = sorted(set(names)); keep = []
    for i, n in enumerate(s):
        if i + 1 < len(s) and s[i + 1].startswith(n): continue
        keep.append(n)
    return keep
def report(label, names):
    r = dist_len(names); L = [x[1] for x in r]; P = [x[2] for x in r]
    print(f"{label}: N={len(r)} mean length={statistics.mean(L):.2f} mean distinguishing length={statistics.mean(P):.2f}")
    return r
def load(p): return open(p).read().split()
bins = load('fixtures/usr-bin-names.txt'); pk = load('fixtures/package-names.txt')
SUF = '-long-descriptive-title-words'
report('usr-bin', bins); report('installed-package-names', pk)
pf = prefix_free(bins)
report('usr-bin-prefix-free', pf)
report('usr-bin-prefix-free-lengthened', [b + SUF for b in pf])
a = [x[2] for x in dist_len(pf)]; b = [x[2] for x in dist_len([n + SUF for n in pf])]
print('prefix-free suffix invariance exact:', a == b)
report('usr-bin-lengthened (all names)', [b + SUF for b in bins])
random.seed(7)
sb = sorted(set(bins))
for n in (50, 200, 800):
    means = [statistics.mean(x[2] for x in dist_len(random.sample(sb, n))) for _ in range(200)]
    q = sorted(means)
    print(f"subset {n}: 200 draws, mean of means={statistics.mean(means):.2f} sd={statistics.pstdev(means):.2f} 5%={q[10]:.2f} 95%={q[189]:.2f}")

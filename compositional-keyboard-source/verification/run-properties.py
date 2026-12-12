#!/usr/bin/env python3
"""Property tests: random documents, headless Vim, no configuration.
Checks involution of reversal, idempotence of whitespace trimming and of sort -u,
and exhibits a noncommuting pair of substitutions. Seeded for repeatability."""
import random, subprocess, tempfile, os, sys
random.seed(20261211)
def vim(doc, cmds):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d,'b.txt'); o = os.path.join(d,'o.txt')
        open(p,'w').write(doc)
        a = ['vim','-es','-u','NONE','-i','NONE','-N']
        for c in cmds: a += ['-c', c]
        a += ['-c','w! '+o,'-c','qa!',p]
        subprocess.run(a, cwd=d, capture_output=True, timeout=20)
        return open(o).read()
def rand_doc():
    n = random.randint(1,12)
    return ''.join(''.join(random.choice('ab c') for _ in range(random.randint(0,6)))+'\n' for _ in range(n))
N = 150; res = {}
res['reversal matches Python reversed'] = sum(vim(d,['g/^/m0']).splitlines()==d.splitlines()[::-1] for d in (rand_doc() for _ in range(N)))
res['reversal twice is identity'] = sum(vim(d,['g/^/m0','g/^/m0'])==d for d in (rand_doc() for _ in range(N)))
res['trim is idempotent'] = 0
for _ in range(N):
    d = rand_doc(); once = vim(d,['%s/\\s\\+$//e']); twice = vim(d,['%s/\\s\\+$//e','%s/\\s\\+$//e'])
    res['trim is idempotent'] += once == twice
res['sort u is idempotent'] = 0
for _ in range(N):
    d = rand_doc(); once = vim(d,['%sort u']); twice = vim(d,['%sort u','%sort u'])
    res['sort u is idempotent'] += once == twice
res['sort u keeps the set of lines'] = sum(set(vim(d,['%sort u']).splitlines())==set(d.splitlines()) for d in (rand_doc() for _ in range(N)))
res['reversal preserves the multiset of lines'] = sum(sorted(vim(d,['g/^/m0']).splitlines())==sorted(d.splitlines()) for d in (rand_doc() for _ in range(N)))
bad = 0
for k,v in res.items():
    print(f'{v}/{N}  {k}'); bad += v != N
w = 'a\n'
print('noncommuting pair:', repr(vim(w,['%s/a/b/ge','%s/b/c/ge'])), 'versus', repr(vim(w,['%s/b/c/ge','%s/a/b/ge'])))
sys.exit(1 if bad else 0)

#!/usr/bin/env python3
"""Run every fixture in fixtures.json in a headless Vim with no configuration.
Usage: python3 -I run-fixtures.py [fixtures.json]   Exits nonzero on any failure."""
import json, subprocess, sys, tempfile, os
path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures.json')
fixtures = json.load(open(path))
ver = subprocess.run(['vim','--version'],capture_output=True,text=True).stdout.splitlines()[0]
print(ver)
failed = 0
for f in fixtures:
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'buf.txt'); out = os.path.join(d, 'out.txt')
        open(p, 'w').write(f['initial'])
        args = ['vim','-es','-u','NONE','-i','NONE','-N']
        for c in f['commands']: args += ['-c', c]
        args += ['-c', 'w! ' + out, '-c', 'qa!', p]
        subprocess.run(args, cwd=d, capture_output=True, timeout=20)
        got = open(out).read() if os.path.exists(out) else None
    ok = got == f['expected']
    failed += not ok
    print(('PASS ' if ok else 'FAIL ') + f['id'] + '  ' + f['note'])
    if not ok: print('   expected', repr(f['expected']), 'got', repr(got))
print(f'{len(fixtures)-failed}/{len(fixtures)} passed')
sys.exit(1 if failed else 0)

#!/usr/bin/env bash
set -euo pipefail
cd -- "${1:-$(dirname -- "$0")}" 2>/dev/null || cd -- "$(dirname -- "$0")"
python3 - <<'PY'
from pathlib import Path
import re
fixes = {
'Floxchain':'Flyxion', 'Lyaxian':'Flyxion',
'effort as evidence':'Effort as Evidence',
'first base. To explain':'first place. To explain',
'Amat Zahavi':'Amotz Zahavi',
'Baldazzari Castiglione':'Baldassare Castiglione',
'The Book of the Court Here':'The Book of the Courtier',
'horseback ready':'horseback riding',
'apply Bordeaux and Castiglione':'apply Bourdieu and Castiglione',
'Marilyn Strothern':'Marilyn Strathern',
'finished daily in Sunday comic strips':'finished daily and Sunday comic strips',
'chat GPT':'ChatGPT',
'spreczatura':'sprezzatura',
'Merely Lederman Euclees':'Mierle Laderman Ukeles',
'Euclees':'Ukeles',
'consider it a senior network administrator':'consider a senior network administrator',
'trash cams':'trash cans',
'Alignment working':'A lineman working',
'Pamela Hurd':'Pamela Herd',
'Providence is the modern equivalent':'Provenance is the modern equivalent',
'degrades at a pure cynical theater':'degrades into pure cynical theater',
'digital pandemime':'digital pantomime',
'Polish pros':'polished prose',
}
prepared=[]
for ext in ('txt','vtt'):
    p=Path('How_AI_Destroyed_Proof_of_Effort.'+ext)
    raw=p.read_bytes(); s=raw.decode('utf-8'); count=0
    for a,b in fixes.items():
        count+=s.count(a); s=s.replace(a,b)
    assert re.findall(r'\r\n|\r|\n',s)==re.findall(r'\r\n|\r|\n',raw.decode('utf-8'))
    assert [l for l in s.splitlines() if '-->' in l]==[l for l in raw.decode('utf-8').splitlines() if '-->' in l]
    prepared.append((p,raw,s.encode('utf-8'),count))
for p,raw,new,count in prepared:
    if raw!=new:
        backup=p.with_name(p.name+'.bak')
        if not backup.exists(): backup.write_bytes(raw)
        p.write_bytes(new)
    print(f'{p}: {count} corrections')
PY


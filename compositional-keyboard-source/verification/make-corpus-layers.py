#!/usr/bin/env python3
"""Build corpus-layered.tsv from the untouched archival corpus.
The archival columns (original_command, original_definition, original_notes) are copied
verbatim. Editorial columns are derived or set by hand and are kept separate."""
import csv, re, os, sys, collections
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
src = os.path.join(here, 'command-corpus.tsv')
rows = list(csv.DictReader(open(src), delimiter='\t', quoting=csv.QUOTE_NONE))
exists = {}
for l in open(os.path.join(here, 'exists.txt')):
    c, p, e = l.rstrip('\n').split('\t'); exists.setdefault(c, []).append(e)
exec(open(os.path.join(here, 'families.py')).read())   # defines fam(), full_name()
CORR = {
 '34':  ('Write a Vim script that restores the view of the current window, for :mkview; the command :mkvimrc writes mappings and settings to a startup file', 'Vim 9.1 help, starting.txt'),
 '106': ('Terminal paste binding; distinct from Vim Ctrl-V, which starts a blockwise Visual selection in Normal mode', 'terminal dependent; not checked'),
 '115': ('Delete four characters beginning at the cursor', 'Normal-mode key; executed'),
 '164': ('Print the last line number when no range is given; with a range, :.= prints the current line number', 'Vim 9.1 help, various.txt; executed'),
 '402': ('Repeat the latest f, F, t or T search in the same direction', 'Vim 9.1 help, motion.txt'),
 '406': ('Physical notation (Shift 8); in Normal mode searches forward for the identifier under the cursor', 'recorded in the original note'),
}
def mode(r):
    c, m = r['command'], r['meaning'].lower()
    if not c.startswith(':'): return 'Normal' if c != 'Esc' else 'Insert'
    for k, v in (('normal','Normal'),('operator-pending','Operator-pending'),('insert','Insert'),('command-line','Command-line'),('visual and select','Visual and Select'),('visual','Visual'),('select','Select')):
        if k in m and ('mode' in m or 'menu' in m or 'map' in m or 'abbrev' in m): return v
    return 'Command-line'
cols = ['card_id','deck','original_command','original_definition','original_notes','normalized_command','minimum_abbreviation','corrected_definition','mode','command_family','transcription_status','existence_status','semantic_verification_status','version','help_topic','provenance']
out = csv.writer(open(os.path.join(here,'corpus-layered.tsv'),'w'), delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_NONE, escapechar='\\')
out.writerow(cols)
UNC = ('uncertain','mismatched','not verified','inconsistent')
for r in rows:
    c = r['command']
    if c.startswith(':'):
        norm = ' | '.join(':' + re.sub(r'[\[\]]','',p.strip()).lstrip(':').split(' ')[0] for p in c.split(' / '))
        mn = ' | '.join(re.match(r':[A-Za-z0-9]*',p.strip()).group(0) for p in c.split(' / ') if re.match(r':[A-Za-z0-9]*',p.strip()))
        ex = exists.get(r['card'], ['?'])
        ex_s = 'absent in Vim 9.1' if '0' in ex else 'present in Vim 9.1'
        help_topic = norm.split(' | ')[0]
    else:
        norm, mn, ex_s, help_topic = c, '', 'not applicable', c
    cor, how = CORR.get(r['card'], ('', ''))
    if r['card'] in CORR: sem = 'corrected: ' + how
    elif c.startswith(':'): sem = 'existence checked only'
    else: sem = 'unverified'
    tr = 'uncertain' if any(u in r['notes'].lower() for u in UNC) else 'as read'
    out.writerow([r['card'], r['deck'], c, r['meaning'], r['notes'], norm, mn, cor, mode(r), fam(r), tr, ex_s, sem, 'Vim 9.1 (patches 1-16)', help_topic, 'handwritten card, photographed and transcribed'])
print('wrote', len(rows), 'rows')

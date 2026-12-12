import csv,re,collections
rows=list(csv.DictReader(open('/home/claude/src/command-corpus.tsv'),delimiter='\t',quoting=csv.QUOTE_NONE))
absent={}
for l in open('exists.txt'):
    c,p,e=l.rstrip('\n').split('\t')
    if e=='0': absent[c]=True

def esc(s):
    out=[]
    for ch in s:
        out.append({'\\':r'\textbackslash{}','{':r'\{','}':r'\}','#':r'\#','$':r'\$','%':r'\%','&':r'\&','_':r'\_','~':r'\textasciitilde{}','^':r'\textasciicircum{}','`':r'\textasciigrave{}'}.get(ch,ch))
    return ''.join(out)
def tt(s): return r'\texttt{'+esc(s)+'}'

def stem(c):
    m=re.match(r':([A-Za-z0-9]+)',c)
    return m.group(1) if m else None


EXPLICIT={
 'startreplace':'Modes and display','undojoin':'Undo, history and recovery','redraw':'Options, syntax and display',
 'earlier':'Undo, history and recovery','redo':'Undo, history and recovery','undolist':'Undo, history and recovery','wundo':'Undo, history and recovery','recover':'Undo, history and recovery','swapname':'Undo, history and recovery',
 'helptags':'Help','help':'Help','helpfind':'Help','helpgrep':'Help','lhelpgrep':'Help','exusage':'Help','intro':'Help','messages':'Help','history':'Help',
 'gui':'Menus and graphical dialogs','gvim':'Menus and graphical dialogs','browse':'Menus and graphical dialogs','promptrepl':'Menus and graphical dialogs','promptfind':'Menus and graphical dialogs','simalt':'Menus and graphical dialogs','behave':'Menus and graphical dialogs','tearoff':'Menus and graphical dialogs','popup':'Menus and graphical dialogs','winsize':'Windows and splitting','winpos':'Windows and splitting',
 'wsverb':'Embedded language interfaces','cscope':'Tags','scscope':'Tags','lcscope':'Tags',
 'ls':'Files, buffers and the argument list','files':'Files, buffers and the argument list','buffers':'Files, buffers and the argument list','mkview':'Sessions and views','mkvimrc':'Sessions and views','mkexrc':'Sessions and views','mksession':'Sessions and views','loadview':'Sessions and views','wviminfo':'Sessions and views','oldfiles':'Sessions and views',
 'q!':'Files, buffers and the argument list','X':'Files, buffers and the argument list',
 'open':'Modes and display','visual':'Modes and display','mode':'Modes and display','fixdel':'Options, syntax and display','sign':'Options, syntax and display','digraphs':'Options, syntax and display',
 'match':'Options, syntax and display','ownsyntax':'Options, syntax and display','options':'Options, syntax and display',
 'global':'Searching and pattern-directed execution','vglobal':'Searching and pattern-directed execution','grep':'Searching and pattern-directed execution','grepadd':'Searching and pattern-directed execution','lgrep':'Searching and pattern-directed execution','lgrepadd':'Searching and pattern-directed execution','vimgrep':'Searching and pattern-directed execution','vimgrepadd':'Searching and pattern-directed execution','lvimgrep':'Searching and pattern-directed execution','lvimgrepadd':'Searching and pattern-directed execution',
 'ijump':'Searching and pattern-directed execution','ilist':'Searching and pattern-directed execution','isearch':'Searching and pattern-directed execution','djump':'Searching and pattern-directed execution','dlist':'Searching and pattern-directed execution','isplit':'Searching and pattern-directed execution','dsplit':'Searching and pattern-directed execution','psearch':'Searching and pattern-directed execution',
 'jumps':'Line editing, registers and marks','keepjumps':'Line editing, registers and marks','lockmarks':'Line editing, registers and marks','keepalt':'Files, buffers and the argument list','hide':'Files, buffers and the argument list','unhide':'Files, buffers and the argument list','sunhide':'Files, buffers and the argument list',
 'autocmd':'Autocommands','augroup':'Autocommands','doautocmd':'Autocommands','doautoall':'Autocommands','noautocmd':'Autocommands',
 'silent':'Scripting, control flow and execution','unsilent':'Scripting, control flow and execution','verbose':'Scripting, control flow and execution','normal':'Scripting, control flow and execution','profile':'Scripting, control flow and execution','profdel':'Scripting, control flow and execution','source':'Scripting, control flow and execution','scriptnames':'Scripting, control flow and execution','scriptencoding':'Scripting, control flow and execution','finish':'Scripting, control flow and execution','sleep':'Scripting, control flow and execution','!':'Scripting, control flow and execution','shell':'Scripting, control flow and execution','suspend':'Scripting, control flow and execution','make':'Scripting, control flow and execution','lmake':'Scripting, control flow and execution','@':'Line editing, registers and marks','argdo':'Files, buffers and the argument list','windo':'Windows and splitting','folddoopen':'Folding','folddoclosed':'Folding',
 'ascii':'Line editing, registers and marks','pwd':'Files, buffers and the argument list','lcd':'Files, buffers and the argument list','lchdir':'Files, buffers and the argument list','left':'Line editing, registers and marks',
 'filetype':'Options, syntax and display','setfiletype':'Options, syntax and display','syntax':'Options, syntax and display','highlight':'Options, syntax and display','noh':'Options, syntax and display','nohlsearch':'Options, syntax and display',
 'only':'Windows and splitting','new':'Windows and splitting','vnew':'Windows and splitting','vertical':'Windows and splitting','winc':'Windows and splitting','wincmd':'Windows and splitting','pclose':'Windows and splitting','pedit':'Windows and splitting','ppop':'Tags','view':'Files, buffers and the argument list','sview':'Windows and splitting','sfind':'Windows and splitting',
 'botright':'Windows and splitting','belowright':'Windows and splitting','topleft':'Windows and splitting','aboveleft':'Windows and splitting','leftabove':'Windows and splitting','rightbelow':'Windows and splitting','split':'Windows and splitting','vsplit':'Windows and splitting','stag':'Windows and splitting','stselect':'Windows and splitting','stjump':'Windows and splitting',
 'tcl':'Embedded language interfaces','tcldo':'Embedded language interfaces','tclfile':'Embedded language interfaces',
}
def full_name(c):
    s=c.split(' / ')[0].split(' ')[0]
    return re.sub(r'[\[\]]','',s).lstrip(':')
def fam(r):
    c=r['command']; m=r['meaning'].lower()
    if not c.startswith(':'):
        return 'Normal-mode keys and key notation'
    f=full_name(c)
    if f in EXPLICIT: return EXPLICIT[f]
    if f.startswith('tab') : return 'Tab pages'
    if f.startswith('diff') or f=='dif' : return 'Diff mode'
    if f.startswith('fold') : return 'Folding'
    if f.startswith('spell'): return 'Spelling'
    if 'menu' in f: return 'Menus and graphical dialogs'
    if re.search(r'(map|abbrev|abclear|mapclear|keymap)',f) or f in('cabbrev','iabbrev','unabbreviate'): return 'Mappings and abbreviations'
    if re.match(r'^(perl|py|python|lua|tcl|ruby)',f): return 'Embedded language interfaces'
    if f in ('if','else','elseif','endif','while','endwhile','for','endfor','try','endtry','finally','throw','break','continue','let','unlet','lockvar','unlockvar','echo','echon','echomsg','echohl','echoerr','execute','call','function','endfunction','delfunction','delcommand','command'): return 'Scripting, control flow and execution'
    if re.match(r'^(tag|tselect|tnext|tNext|tprevious|trewind|tfirst|tlast|tjump|pop|ptag|ptnext|ptNext|ptprevious|ptrewind|ptfirst|ptlast|ptjump|ltag)$',f) or re.match(r'^(tN|tp|tr|tf|ts|ptN)',f) and 'tag' in m: return 'Tags'
    if re.match(r'^(c|l)(next|Next|previous|first|last|rewind|file|nfile|pfile|window|open|close|buffer|addbuffer|addexpr|addfile|getbuffer|getexpr|getfile|expr|list|list|older|newer|fir|la|ll)',f) or f in('ll','cNext','lNext','cexpr','cwindow','lwindow','lopen','lclose','lolder','lnewer','lfile','lexpr','laddbuffer','lgetexpr','lgetbuffer','lbuffer','lnfile','lpfile','lfirst','llast','lrewind','lprevious','lnext','llist','cexpr','caddfile','caddexpr'): return 'Quickfix and location lists'
    if re.match(r'^(b|bd|bdelete|bunload|bwipeout|badd|ball|bfirst|blast|bmodified|bnext|bNext|bprevious|brewind|buffer|sbuffer|sball|sbfirst|sblast|sbmodified|sbnext|sbNext|sbprevious|sbrewind|args|argadd|argdelete|argedit|argument|arglocal|argglobal|all|next|Next|previous|first|last|rewind|wnext|wNext|wprevious|snext|sNext|sprevious|sfirst|slast|srewind|sargument|sall|enew|edit|find|tabfind|saveas|read|write|update|wall|wq|wqall|xit|exit|x|quit|qall|file|write|bad|ba|bf|bl|bm|bn|bN|bp|br)$',f): return 'Files, buffers and the argument list'
    if re.match(r'^(set|setlocal|setglobal)$',f): return 'Options, syntax and display'
    if f in ('mark','k','move','copy','t','join','delete','yank','put','change','insert','display','registers','marks','substitute','snomagic','smagic','&','&&','~','<','>','retab','print','number','list','changes'): return 'Line editing, registers and marks'
    if f.startswith('sav') or f in('sav','w','e','r','f','n','q','qa','wa','wn'): return 'Files, buffers and the argument list'
    return 'Miscellaneous and system'

UNC=('uncertain','mismatched','not verified','inconsistent')
def flag(r):
    n=r['notes'].lower()
    return any(u in n for u in UNC)
def sortkey(r):
    return re.sub(r'[\[\]]','',r['command']).lstrip(':').lower()
dups=collections.defaultdict(list)
for r in rows: dups[r['command']].append(r['card'])

def row_tex(r):
    mark=''
    if flag(r): mark=r'$^{\dagger}$'
    if 'ws[verb]' in r['command']: mark+=r'$^{\ddagger}$'
    return f"{r['card']} & {tt(r['command'])} & {esc(r['meaning'])}{mark} \\\\\n"

def table(rs,cap):
    s=r"\begin{longtable}{@{}r>{\raggedright\arraybackslash}p{0.27\textwidth}>{\raggedright\arraybackslash}p{0.50\textwidth}@{}}"+"\n"
    s+=r"\toprule Card & Command & Meaning \\ \midrule \endhead"+"\n"
    for r in rs: s+=row_tex(r)
    s+=r"\bottomrule"+"\n"+r"\end{longtable}"+"\n"
    return s

keys=[r for r in rows if not r['command'].startswith(':')]
ex=[r for r in rows if r['command'].startswith(':')]
keys.sort(key=lambda r:(r['command'].lower(),r['command']))
ex.sort(key=sortkey)
a=r"\chapter{Alphabetical Command Reference}"+"\n"
a+=r"""The recovered corpus contains 408 records on 408 cards. Entries are reproduced with their original abbreviation notation, in which the square brackets of an Ex command enclose the optional tail of its name, so that \texttt{:bd[elete]} may be typed as \texttt{:bd}, \texttt{:bdel} or \texttt{:bdelete}. A dagger marks a card whose transcription, or whose pairing of command and definition, was flagged as uncertain when the cards were photographed and transcribed. A double dagger marks a command that the Vim 9.1 build used for verification does not recognise. All remaining Ex commands were confirmed to exist in that build by querying the editor itself, which establishes existence and not the accuracy of each definition. Four commands appear on two cards each (\texttt{C}, \texttt{D}, \texttt{:wq} and the shifted backtick), and both cards are retained."""+"\n\n"
a+=r"\section{Normal-Mode Keys and Key Notation}"+"\n"+table(keys,'')
a+=r"\section{Ex Commands}"+"\n"+table(ex,'')
a+=r"\noindent\textbf{Notes on flagged cards.} "
for r in rows:
    if flag(r):
        a+=f"Card {r['card']} ({tt(r['command'])}): {esc(r['notes'].rstrip('.'))}. "
a+=r"The pairing on card 34 is resolved by the editor itself: \texttt{:mkv[imrc]} writes mappings and settings to a startup file, whereas the definition recorded on the card, writing the view of the current window, belongs to \texttt{:mkvie[w]}. Card 164 records \texttt{:=} as printing the cursor line number, whereas without a range it prints the number of the last line and \texttt{:.=} prints the current line. Card 402 records the semicolon as moving down, which does not match any Normal-mode meaning of the key in Vim, where it repeats the latest \texttt{f}, \texttt{F}, \texttt{t} or \texttt{T} search in the same direction; the transcription is retained unchanged and the discrepancy is left unresolved."+"\n"
open('appendix-a.tex','w').write(a)

by=collections.defaultdict(list)
for r in rows: by[fam(r)].append(r)
order=['Normal-mode keys and key notation','Line editing, registers and marks','Files, buffers and the argument list','Windows and splitting','Tab pages','Tags','Quickfix and location lists','Searching and pattern-directed execution','Mappings and abbreviations','Scripting, control flow and execution','Embedded language interfaces','Autocommands','Undo, history and recovery','Sessions and views','Options, syntax and display','Modes and display','Folding','Diff mode','Spelling','Help','Menus and graphical dialogs','Miscellaneous and system']
b=r"\chapter{Command Families, Abbreviations and Mode Distinctions}"+"\n"
b+=r"""The 408 records divide into families whose members differ by a prefix, a mode letter or a destination, and the regularity of those families is what makes the corpus compressible. The assignment below was made by the structure of each command name, with explicit exceptions for commands whose names mislead, and each record appears in exactly one family."""+"\n\n"
for k in order:
    rs=by.get(k,[])
    if not rs: continue
    b+=r"\section{"+esc(k)+f" ({len(rs)})"+"}\n"
    b+=', '.join(tt(r['command']) for r in sorted(rs,key=sortkey))+".\n\n"
b+=r"""\section{Mode Letters in Mapping, Abbreviation and Menu Commands}
Mapping commands are generated from a small set of independent choices, and the corpus contains many of them. A prefix letter restricts the command to a mode: \texttt{n} for Normal, \texttt{v} for Visual and Select together, \texttt{x} for Visual only, \texttt{s} for Select, \texttt{o} for operator-pending, \texttt{i} for Insert, \texttt{c} for Command-line and \texttt{l} for the Insert, Command-line and language-argument modes together. The stem is \texttt{map} to define, \texttt{unmap} to remove and \texttt{mapclear} to remove all, and the variant \texttt{noremap} defines a mapping whose right-hand side is not itself subject to remapping. Abbreviation commands follow the same scheme with stems \texttt{abbreviate}, \texttt{unabbreviate} and \texttt{abclear}, restricted to Insert (\texttt{i}) and Command-line (\texttt{c}) modes, and menu commands follow it again with the stems \texttt{menu}, \texttt{noremenu} and \texttt{unmenu}. The prefix letters therefore multiply with the stems, and the number of commands in this region is far larger than the number of ideas required to produce them."""+"\n"
open('appendix-b.tex','w').write(b)
print(len(a),len(b))

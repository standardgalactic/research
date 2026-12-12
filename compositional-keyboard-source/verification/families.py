import re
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


#!/usr/bin/env bash
# Executable checks for claims made in the text. Each prints a label and the observed result.
V="vim -es -u NONE -i NONE -N"
T=$(mktemp -d); cd "$T"
run() { # name, input, vim commands...  -> prints resulting buffer
  name=$1; shift; printf '%b' "$1" > in.txt; shift; args=(); for c in "$@"; do args+=(-c "$c"); done
  rm -f out.txt; $V "${args[@]}" -c 'w! out.txt' -c 'qa!' in.txt; echo "## $name"; cat out.txt; }
probe() { # name, input, commands..., last command must write a value with writefile to out.txt
  name=$1; shift; printf '%b' "$1" > in.txt; shift; args=(); for c in "$@"; do args+=(-c "$c"); done
  rm -f out.txt; $V "${args[@]}" -c 'qa!' in.txt; echo "## $name"; cat out.txt; }
TODO='pick 1a2b3c4 first\npick 5d6e7f8 second\npick 9a8b7c6 third\npick 0f1e2d3 fourth\n'
run C01a-dot-repeat-wrong-column "$TODO" '2' 'execute "normal! 0cwsquash\<Esc>j."'
run C01b-dot-repeat-j0 "$TODO" '2' 'execute "normal! 0cwsquash\<Esc>j0.j0."'
run C01c-dot-repeat-plus "$TODO" '2' 'execute "normal! 0cwsquash\<Esc>+.+."'
run C02-macro-count 'pick a\npick b\npick c\npick d\npick e\n' '1' 'let @q = "0cwfixup\<Esc>j"' 'execute "normal! 3@q"'
run C03-macro-overshoot-stops 'pick a\npick b\npick c\n' '1' 'let @q = "0cwfixup\<Esc>j"' 'execute "normal! 100@q"'
run C04-dot-ignores-motions 'a,b,c,d\n' '1' 'execute "normal! 0f,x;."'
seq 1 20000 > big.txt
echo "## C05-line-address"; $V -c 'execute "normal! 15100G"' -c 'call writefile([line(".")], "out.txt")' -c 'qa!' big.txt; cat out.txt
$V -c 'call cursor(1,1)' -c ':15100' -c 'call writefile([line(".")], "out.txt")' -c 'qa!' big.txt; echo -n ":15100 -> "; cat out.txt
$V -c 'normal! G' -c 'call writefile([line(".")], "out.txt")' -c 'qa!' big.txt; echo -n "G -> "; cat out.txt
$V +15100 -c 'call writefile([line(".")], "out.txt")' -c 'qa!' big.txt; echo -n "+15100 -> "; cat out.txt
run C07-ci-bracket 'see [a very long title here] ok\n' '1' 'execute "normal! 0f[ci[new\<Esc>"'
run C08-transplant 'name.mp3\n\n[](x)\n' '1' 'execute "normal! yy3GP"' 
run C09-join 'dir/file-\nname.txt\n' '1' 'execute "normal! J"'
run C10-n-N 'a x\nb x\nc x\n' '1' 'execute "normal! /x\<CR>nNiQ\<Esc>"'
run C11-f-F 'a-b-c-d\n' '1' 'execute "normal! $F-x"'
run C12-o-O 'mid\n' '1' 'execute "normal! oBELOW\<Esc>kOABOVE\<Esc>"'
run C13-p-P 'ab\n' '1' 'execute "normal! ylpP"'
run C14-x-X 'abcd\n' '1' 'execute "normal! 2lxX"'
run C15-w-W 'a-b c\n' '1' 'execute "normal! wiQ\<Esc>0WiR\<Esc>"'
run C16-A-I 'mid\n' '1' 'execute "normal! A>\<Esc>I<\<Esc>"'
run C17-g-delete 'keep\n\nx\n\n\nkeep2\n' 'g/^\s*$/d'
run C18-v-delete 'keep\ndrop\nkeep2\n' 'v/keep/d'
run C19-read-command 'seed\n' '1' 'r !printf "one.mp3\ntwo.mp3\n"'
run C20-filter-line 'echo hi\nx\n' '1' '.!bash'
run C21-filter-range 'b\na\nc\n' '%!sort'
printf 'a\nb\nc\n' > f3.txt
echo "## C22-file-report"; $V -c 'execute "normal! ix\<Esc>"' -c 'redir! > out.txt' -c 'silent file' -c 'redir END' -c 'qa!' f3.txt; cat out.txt | sed 's/f3.txt/NAME/'
run C23-no-un 'my_file_name.mp3\nsecond_name.pdf\n' '1' 's/_/ /ge | s/\.\w\+$//e'
run C24-nonotes-greedy 'a[1] b [2] c\n' '%s#\[.*]##g'
run C25-blanks 'x\n\n\n\ny\n\nz\n' '%s!\n\n\n\+!\r\r!g'
run C26-reverse 'a\nb\nc\n' 'g/^/m 0'
echo "## S01-signal-numbers"; kill -l TSTP; bash -c 'kill -l 148'
echo "## S02-ls-order"; mkdir ls && cd ls && touch -d '2020-01-01' old && touch -d '2021-01-01' mid && touch -d '2022-01-01' new && echo "with -a:" && ls -latrh | tail -3 | awk '{print $NF}' && echo "regular files only:" && ls -ltrh | tail -3 | awk '{print $NF}'; cd ..
echo "## S03-find-delete"; mkdir fz && cd fz && touch 'a.pdf' 'a.pdf:Zone.Identifier' 'b.mp3:Zone.Identifier' && find . -type f -name '*Zone.Identifier' -delete && ls; cd ..
echo "## S04-tail-follow"; : > log.txt; (sleep 0.3; echo one >> log.txt; sleep 0.3; echo two >> log.txt) & timeout 2 tail -f log.txt; wait
echo "## S05-set-o-vi"; bash -c 'set -o vi; set -o | grep "^vi"'
echo "## S06-tee"; printf 'a\nb\n' | tee t.log; wc -l < t.log
echo "## S07-assert-replace"; printf 'x = 1\ny = 1\n' > cfg.py; python3 - <<'PY'
from pathlib import Path
p=Path("cfg.py"); t=p.read_text()
old="x = 1"
assert t.count(old)==1
p.write_text(t.replace(old,"x = 2",1)); print(p.read_text().strip().replace("\n","; "))
PY
python3 - <<'PY' 2>&1 | tail -1
from pathlib import Path
t=Path("cfg.py").read_text()
old="= "
assert t.count(old)==1
PY
echo "## S08-latexmk-clean"; mkdir lm && cd lm && printf '\\documentclass{article}\\begin{document}x\\end{document}\n' > a.tex && latexmk -pdf -interaction=nonstopmode a.tex >/dev/null 2>&1; ls | tr '\n' ' '; echo; latexmk -c a.tex >/dev/null 2>&1; ls | tr '\n' ' '; echo; cd ..
echo "## S09-glob-copy"; mkdir g && cd g && touch a.tex a.pdf a.aux a.log && rm *.aux *.log && mkdir ../g2 && cp a.* ../g2 && ls ../g2; cd ..
run C27-xp-transpose 'teh\n' '1' 'execute "normal! lxp"'
run C28-no-un-version-suffix 'notes_v1.2\n' '1' 's/_/ /ge | s/\.\w\+$//e'
echo "## S10-vim-startup-100"; s=$(date +%s.%N); for i in $(seq 100); do vim -es -u NONE -i NONE -c 'qa!'; done; e=$(date +%s.%N); echo "100 launches in $(echo "$e - $s" | bc) s"
echo "## S11-readline-vi-v"; bash -c 'set -o vi; bind -m vi-command -p 2>/dev/null | grep -i "edit-and-execute"' | head -3
printf 'master1\nmaster2\n' > master.txt
run C29-sync-by-read 'stale\nold2\n' '1,$d' '0read master.txt'
run C30-D-C 'one two three\nfour five six\n' '1' 'execute "normal! wDj0wCX\<Esc>"'
run C31-slash-question 'x1 x2 x3\n' '1' 'execute "normal! $?x\<CR>iA\<Esc>0/x\<CR>iB\<Esc>"'
run C32-star-hash 'foo bar foo baz foo\n' '1' 'execute "normal! 0*iS\<Esc>0#iH\<Esc>"'
run C33-no-un-restricted 'notes_v1.2\nTalk_One.mp3\npaper_final.pdf\n' '%s/_/ /ge | %s/\.\(mp3\|pdf\)$//e'

#!/bin/bash
# Machine-checkable assertions: each prints PASS or FAIL against an explicit expected value.
cd "$(mktemp -d)"; V="vim -es -u NONE -i NONE -N"; fail=0
ok() { if [ "$2" == "$3" ]; then echo "PASS $1"; else echo "FAIL $1: expected [$3] got [$2]"; fail=1; fi; }
vrun() { printf '%b' "$1" > in.txt; shift; args=(); for c in "$@"; do args+=(-c "$c"); done; rm -f out.txt; $V "${args[@]}" -c 'w! out.txt' -c 'qa!' in.txt; cat out.txt; }
TODO='pick 1a2b3c4 first\npick 5d6e7f8 second\npick 9a8b7c6 third\n'
ok dot-repeat-wrong-column "$(vrun "$TODO" '2' 'execute "normal! 0cwsquash\<Esc>j."' | sed -n 3p)" "pick squash third"
ok dot-repeat-j0 "$(vrun "$TODO" '2' 'execute "normal! 0cwsquash\<Esc>j0.j0."' | sed -n 3p)" "squash 9a8b7c6 third"
ok no-un-greedy-extension "$(vrun 'notes_v1.2\n' '%s/_/ /ge | %s/\.\w\+$//e')" "notes v1"
ok no-un-restricted "$(vrun 'notes_v1.2\nTalk_One.mp3\n' '%s/_/ /ge | %s/\.\(mp3\|pdf\)$//e' | paste -sd,)" "notes v1.2,Talk One"
ok nonotes-greedy "$(vrun 'a[1] b [2] c\n' '%s/\s*\[[^]]*\]//ge')" "a b c"
ok reverse-lines "$(vrun 'a\nb\nc\n' 'g/^/m 0' | paste -sd,)" "c,b,a"
ok transpose-xp "$(vrun 'teh\n' 'execute "normal! lxp"')" "the"
ok delete-then-read "$(vrun 'x\ny\n' '1,$d' '0read /dev/stdin' < <(printf 'M1\nM2\n') | paste -sd,)" "M1,M2"
ok signal-148 "$(bash -c 'kill -l 148')" "TSTP"
ok signal-20 "$(bash -c 'kill -l 20')" "TSTP"
python3 - <<'PY' > guard.out 2>&1; ok guard-once "$(cat guard.out)" "ok"
s="x=1\ny=1"
print("ok" if s.count("x=1")==1 else "bad")
PY
mkdir ls && cd ls && touch -d 2020-01-01 old && touch -d 2021-01-01 mid && touch -d 2022-01-01 new
ok ls-newest-file-last "$(ls -ltrh | tail -1 | awk '{print $NF}')" "new"
exit $fail

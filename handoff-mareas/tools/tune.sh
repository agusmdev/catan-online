#!/bin/bash
# tune.sh GAMES ARGS... : trial seat against three hard ones in each scenario
g=$1; shift
for s in dos_orillas collar bruma faros guarida ferias archipielago; do
 ( nice engine/dist/arena xhhh $g 11 "$@" mareas=$s 2>&1 | awk -v s=$s '/^trial/{t=$5} /^games/{split($0,a,"turns x10 "); split(a[2],b," "); n=b[1]} /^offers/{i=index($0,"ships"); print s, "trial wins", t, "turns", n, substr($0,i)}' ) &
 while [ $(jobs -r | wc -l) -ge 4 ]; do sleep .3; done
done; wait

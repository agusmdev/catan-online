# arena.sh GAMES SEED LEVELS:SCENARIO[+variant...] ...: plays them side by side, 5 at a time, one line of result each
G=$1; S=$2; shift 2; cd /tmp/cv/ws/engine
one() { L=${1%%:*}; C=${1#*:}; O=/tmp/cv/out-$(echo $1 | tr ':+' '__').txt; timeout 55 nice dist/arena $L $G $S caravanas=$(echo $C | tr + ' ') >$O 2>&1
  python3 - "$1" $O <<'P'
import re,sys
t=open(sys.argv[2]).read()
g=re.search(r'games (\d+) illegal (\d+) endless (\d+) \| turns x10 (\d+) p5 (\d+) p95 (\d+)',t); x=re.search(r'winner (\d+) everybody (\d+) \| first seat won (\d+)',t)
w=' '.join(f"{a[0]}:{int(a[2])/int(a[1]):.0%}" for a in re.findall(r'(\w+) seats (\d+) wins (\d+)',t))
rp=re.search(r'repeated (\d+)',t); r=re.search(r'with road (\d+) army (\d+)',t)
print(f"{sys.argv[1]:38}", "NO RESULT "+t[-200:] if not g else f"games {g[1]} bad {int(g[2])+int(g[3])+int(rp[1])} turns {int(g[4])/10:.0f} ({g[5]}-{g[6]}) extra won {int(x[1])/100:.1f} all {int(x[2])/100:.1f} first {int(x[3])/int(g[1]):.0%} road {int(r[1])/int(g[1]):.0%} | {w}")
P
}
export -f one; export G S
printf '%s\n' "$@" | xargs -P 5 -I{} bash -c 'one {}'

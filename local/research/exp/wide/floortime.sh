cd ~/seam-next
D=/mnt/d/IU/local/research/exp/wide
.venv/bin/python $D/mkin.py 45 run/in45 < <(tr -d '\r' < $D/easy.txt)
go() { SEAMNEST_LANE_DEBUG=1 FLOOR_SEC=$2 timeout $3 .cache/nest-d < run/in45/set_000$1.txt 2>&1 >/dev/null | awk -v f=$1 -v s=$2 '/^plan kinds/{c=$7} /^seeds/{sd=$NF} /^floor [0-9]/{b=b" "int($4); e=$NF} /^floor plans/{fl=$5; printf "%s sec %s section %.0f floor %.0f evals %d |%s\n",f,s,c,fl,e,b; exit}'; }
export -f go
for f in 902 105 498 117 339 499 618; do echo $f 1.7 40; echo $f 30 44; done | xargs -P 14 -n 3 bash -c 'go $0 $1 $2' | sort

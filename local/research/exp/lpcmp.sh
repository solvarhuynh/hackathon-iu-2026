cd ~/seamnest; mkdir -p .cache/one
run() { n=$1; k=$2; .venv/bin/python .cache/one/in.py $n $k 4 1 > .cache/one/lp-$n.in; a=$(SEAMNEST_NO_PAIRS=1 SEAMNEST_LANE_DEBUG=1 .cache/nest-$B < .cache/one/lp-$n.in 2>&1 >/dev/null | grep "^plan"); b=$(SEAMNEST_LANE_DEBUG=1 .cache/nest-$B < .cache/one/lp-$n.in 2>&1 >/dev/null | grep "^plan"); echo "$n | $a | $b"; }
export -f run; export B=$1
printf "%s\n" 000846:37 000459:14 000657:14 000007:16 000709:30 000785:13 000545:17 000125:25 000445:25 000805:28 000440:17 000609:25 000395:34 000511:31 000231:22 000704:31 000674:30 000529:23 000710:26 000682:13 | tr : " " | xargs -P 10 -L 1 bash -c 'run $0 $1' | sed 's/proposals [0-9]* //g; s/plan //g'

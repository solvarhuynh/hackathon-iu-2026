cd ~/seamnest; rm -f .cache/one/dump-*
for t in 000589:31 000704:31 000607:15; do n=${t%%:*}; .venv/bin/python .cache/one/in.py $n ${t##*:} 35 2 > .cache/one/$n.in; SEAMNEST_LANE_DUMP=.cache/one/dump-$n- SEAMNEST_LANE_DEBUG=1 .cache/nest-$1 < .cache/one/$n.in 2>&1 >/dev/null | grep "^fit" | tail -2 & done; wait
for n in 000589 000704 000607; do .venv/bin/python /mnt/d/IU/local/research/exp/overlap.py $n .cache/one/dump-$n-; done

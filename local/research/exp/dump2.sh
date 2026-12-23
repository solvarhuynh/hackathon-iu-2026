cd ~/seamnest; rm -f .cache/one/dump-*
for t in 000843:37 000254:16; do n=${t%%:*}; .venv/bin/python .cache/one/in.py $n ${t##*:} 60 2 > .cache/one/$n.in; SEAMNEST_LANE_DUMP=.cache/one/dump-$n- SEAMNEST_LANE_DEBUG=1 .cache/nest-$1 < .cache/one/$n.in 2>&1 >/dev/null | grep "^again" | tail -1 & done; wait
for n in 000843 000254; do .venv/bin/python /mnt/d/IU/local/research/exp/overlap.py $n .cache/one/dump-$n-; done

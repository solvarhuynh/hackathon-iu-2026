# near.sh <binary tag> <seconds> <seeds> [ref log]
cd ~/seamnest
NEAR=set_000254,set_000025,set_000657,set_000607,set_000459,set_000007,set_000709,set_000785,set_000545,set_000125,set_000589,set_000155,set_000445,set_000805,set_000440,set_000683,set_000609,set_000395,set_000843,set_000511,set_000483,set_000231,set_000704,set_000674,set_000529,set_000710,set_000844
timeout 118 .venv/bin/python /mnt/d/IU/local/research/exp/cpp_lanes.py $2 14 $3 $NEAR .cache/nest-$1 > .cache/near-$1$TAG.log 2>&1
tail -1 .cache/near-$1$TAG.log
.venv/bin/python /mnt/d/IU/local/research/exp/cmp_len.py ${4:-.cache/lane48-v5.log} .cache/near-$1$TAG.log
grep -o "plan kinds.*t [0-9.]*\"" .cache/near-$1$TAG.log | awk '{print $NF}' | sort -n | tail -2

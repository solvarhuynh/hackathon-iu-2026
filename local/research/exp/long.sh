cd ~/seamnest
NEAR=$(grep -o 'NEAR=set[^ ]*' /mnt/d/IU/local/research/exp/near.sh | cut -d= -f2)
.venv/bin/python /mnt/d/IU/local/research/exp/cpp_lanes.py $2 12 $3 $NEAR .cache/nest-$1 > .cache/long-$1.log 2>&1
tail -1 .cache/long-$1.log

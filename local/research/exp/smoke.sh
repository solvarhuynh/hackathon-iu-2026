cd ~/seamnest; OUT=.cache/nest bash /mnt/d/IU/local/research/exp/build40.sh 2>&1 | grep -E "error"; cp .cache/nest .cache/nest-v13; grep -n -A3 "void prepare() {" engine/nest.cpp
bash /mnt/d/IU/local/research/exp/apply_race.sh 2>&1 | grep -v "^[a-z_]*.py$\|pycache" &
.venv/bin/python /mnt/d/IU/local/research/exp/exp_run.py --out .cache/smoke-race --files set_000483,set_000254 --workers 2 --budget 60 --env SEAMNEST_LANES=3 | cut -c1-150 &
wait; pgrep -c nest

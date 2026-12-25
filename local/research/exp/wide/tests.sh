# Python tests of the working tree in WSL, split into parallel parts
set -e
T=~/seam-next/run/wt; mkdir -p $T/.cache $T/data/iu; cd /mnt/d/IU
rm -rf $T/engine $T/tests $T/scripts $T/deploy $T/models; cp -r engine tests scripts deploy models pyproject.toml package.json $T/ 2>/dev/null || true
cd $T; ln -sfn ~/seamnest/.venv .venv; ln -sfn ~/seam-next/data/iu/train data/iu/train
g++ -std=c++17 -O3 -ffast-math -march=native -Wall -Wextra engine/nest.cpp -o .cache/nest
.venv/bin/ruff check engine tests deploy | tail -5
ls tests/test_*.py | xargs -P 5 -I{} sh -c 'timeout 280 .venv/bin/python -m pytest -q -x {} > .cache/$(basename {}).log 2>&1; echo $(basename {}) "$(tail -1 .cache/$(basename {}).log)"'

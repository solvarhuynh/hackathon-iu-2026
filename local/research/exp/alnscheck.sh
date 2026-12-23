cd ~/seamnest
tail -45 .cache/t/test_alns.log
grep -n "def build\|BIN =\|BIN=\|g++" engine/core.py tests/*.py | head
git log --oneline -2
rm -rf ~/seam-base; git worktree prune; git worktree add -f --detach ~/seam-base HEAD >/dev/null 2>&1
cd ~/seam-base && mkdir -p .cache && g++ -std=c++17 -O3 -ffast-math engine/nest.cpp -o .cache/nest && ls ~/seamnest/data/iu | head -3; [ -e data/iu/train ] || { mkdir -p data/iu; ln -s ~/seamnest/data/iu/train data/iu/train; }
for i in 1 2 3; do (~/seamnest/.venv/bin/python -m pytest -q tests/test_alns.py -k long_repair -p no:cacheprovider 2>&1 | tail -2 | sed "s/^/base $i: /") & done; wait
cd ~/seamnest
for i in 1 2 3; do (.venv/bin/python -m pytest -q tests/test_alns.py -k long_repair 2>&1 | tail -2 | sed "s/^/mine $i: /") & done; wait

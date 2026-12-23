cd ~/seamnest || exit 1
OUT=.cache/nest-check bash /mnt/d/IU/local/research/exp/build40.sh 2>&1 | grep -E "error|rror:"
cmp .cache/nest .cache/nest-v13 && echo "installed = v13"
cmp .cache/nest-check .cache/nest-v13 && echo "rebuild = v13"
cp /mnt/d/IU/local/research/exp/test_lanes.py tests/
git status --short; ls tests; nproc; free -g | head -2; pgrep -af "nest|evaluate|exp_run" | head

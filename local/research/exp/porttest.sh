cd ~/seam-base
grep -c "race.won" engine/core.py; grep -c "def won" engine/race.py
cmp .cache/nest ~/seamnest/.cache/nest-v13 && echo "binary v13"
pgrep -af "race152" | cut -c1-120
mkdir -p .cache/t
printf '%s\n' test_lanes test_engine test_adaptive test_mixed test_relocate test_columns test_sprint | xargs -P 4 -I{} sh -c '~/seamnest/.venv/bin/python -m pytest -q tests/{}.py -p no:cacheprovider > .cache/t/{}.log 2>&1; echo "{} exit $? $(tail -1 .cache/t/{}.log)"'
~/seamnest/.venv/bin/ruff check engine tests

# every test file in its own process, a few at a time
cd ~/seamnest
mkdir -p .cache/t
ls tests/test_*.py | xargs -P 5 -I{} sh -c 'n=$(basename {} .py); timeout 560 .venv/bin/python -m pytest -q {} > .cache/t/$n.log 2>&1; echo "$n exit $? : $(tail -1 .cache/t/$n.log)"'
.venv/bin/ruff check engine tests 2>&1 | tail -5
grep -hE "^(FAILED|ERROR)" .cache/t/*.log | head -20

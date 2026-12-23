kill 607 608 609 610 611 612 2>/dev/null; sleep 1
pgrep -af "race152|\.cache/nest" | cut -c1-120
cd ~/seam-base
~/seamnest/.venv/bin/python - <<'P'
from pathlib import Path
f = Path("engine/race.py"); s = f.read_text()
s = s.replace('''    def ready(self):
        return any(proc.poll() is not None for proc, _, _ in self.procs)
''', '''    def ready(self):
        return any(proc.poll() is not None for proc, _, _ in self.procs)

    def won(self):
        """A worker has a layout. Only then may the current pass be interrupted."""
        for proc, sink, _ in self.procs:
            if proc.poll() == 0:
                sink.seek(0)
                head = sink.read(24).split(None, 1)
                if head and int(head[0]):
                    return True
        return False
''')
f.write_text(s)
f = Path("engine/core.py"); s = f.read_text()
assert "cancel() or race.ready()" in s
f.write_text(s.replace("cancel() or race.ready()", "cancel() or race.won()"))
f = Path("tests/test_lanes.py"); s = f.read_text()
s = s.replace('''@pytest.mark.parametrize("value,expected"''', '''def test_failed_worker_does_not_interrupt_the_schedule(tmp_path):
    p = garment()
    for text, won in (("0 0 0 0 0 1", False), ("", False), ("7 0 0 0 0 0", True)):
        fake = tmp_path / f"nest{len(text)}{won}"
        fake.write_text(f"#!/bin/sh\\ncat > /dev/null\\necho '{text}'\\n")
        fake.chmod(0o755)
        race = LaneRace(p, 1, 1, core.encode, core.decode, fake)
        race.start(5, 10)
        end = time.monotonic() + 5
        while not race.ready() and time.monotonic() < end:
            time.sleep(0.01)
        assert race.ready() and race.won() is won
        race.stop()


@pytest.mark.parametrize("value,expected"''')
f.write_text(s)
P
R=~/seamnest/.venv/bin/ruff; $R format engine/race.py tests/test_lanes.py; $R check engine tests
g++ -std=c++17 -O3 -ffast-math -Wall -Wextra engine/nest.cpp -o .cache/nest && cmp .cache/nest ~/seamnest/.cache/nest-v13 && echo binary=v13
ls -la ~/seamnest/data/iu ~/seam-base/data/iu
(~/seamnest/.venv/bin/python -m pytest -q tests/test_lanes.py -p no:cacheprovider | tail -5) &
(~/seamnest/.venv/bin/python -m pytest -q tests/test_engine.py -p no:cacheprovider | tail -5) &
(~/seamnest/.venv/bin/python -m pytest -q tests/test_adaptive.py tests/test_mixed.py tests/test_relocate.py -p no:cacheprovider | tail -5) &
wait

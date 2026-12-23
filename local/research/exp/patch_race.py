"""Apply the lane race to ~/seamnest/engine/core.py (idempotent, asserts every anchor)."""
from pathlib import Path
f = Path("engine/core.py"); s = f.read_text()
if "LaneRace" in s: raise SystemExit("already patched")
def sub(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:80]); s = s.replace(a, b)
sub("from .geometry import ROOT, check, fit, placed, require\n", "from .geometry import ROOT, check, fit, placed, require\nfrom .race import LaneRace, workers\n")
# shared decoder for a complete layout
sub('''def lattice(p, gap):
    """Stagger''', '''def decode(problem, text):
    """Read one complete unpinned layout, numbering the kits piece by piece."""
    head, *lines = text.splitlines()
    n, used, pairs, filled, repairs, aborted, *_ = head.split()
    seen = [0] * len(problem.ps)
    plan = []
    for line in lines:
        i, a, x, y = line.split()
        i = int(i)
        sid = 1 + seen[i] // problem.ps[i]["quantity"]
        seen[i] += 1
        plan.append(placed(problem, (i, float(a), float(x), float(y)), sid))
    require(len(plan) == int(n) * problem.m, "Thiếu mảnh khi ghép bộ.")
    return plan, dict(
        pairs=int(pairs),
        filled=int(filled),
        repairs=int(repairs),
        used=round(max(0, float(used) - 1.01), 5),
        limited=False,
        aborted=bool(int(aborted)),
    )

def lattice(p, gap):
    """Stagger''')
sub('''    attempted = set()

''', '''    attempted = set()
    count = workers() if adaptive and not pins and gap == 1 else 0
    race = LaneRace(p, gap, count, encode, decode, BIN) if count else None

    def poll():
        """Accept a finished lane search and keep the workers on the next kit."""
        if not race or best is None or time.monotonic() - start < 4:
            return False
        gained = False
        while race.ready():
            found = race.take()
            if found and len(found[0]) > len(best):
                accept(*found, 40, "Ghép làn theo khổ")
                gained = True
        # A better incumbent makes the current target obsolete.
        if bestn < upper and (race.target != bestn + 1 or not race.active()):
            race.start(bestn + 1, remaining() - 0.7)
        return gained

''')
i = s.index("    # Research option: after the whole schedule"); j = s.index("    return finish()\n", i)
body = s[i:j]
body = body.replace("            emit(\"phase\", phase)\n", "            emit(\"phase\", phase)\n            poll()\n", 1)
body = body.replace("                    cancel=cancel,\n", "                    cancel=(lambda: cancel() or race.ready()) if race else cancel,\n", 1)
body = body.replace("            if cancel():\n                break\n            if plan is None", "            if cancel():\n                break\n            if poll() and plan is None:\n                continue\n            if plan is None", 1)
assert body.count("poll()") == 2 and "race.ready()" in body
body = "    try:\n" + "".join(("    " + l if l.strip() else l) for l in body.splitlines(True)) + '''        # The schedule usually ends early. Let the lane searches use the rest.
        while race and best is not None and bestn < upper and remaining() > 0.3:
            poll()
            if cancel() or not race.active():
                break
            time.sleep(0.05)
    finally:
        if race:
            race.stop()
'''
s = s[:i] + body + s[j:]
f.write_text(s)

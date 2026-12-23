"""Patch engine/core.py (research clone): optional spare-time refill sweeps."""
from pathlib import Path

f = Path("engine/core.py")
s = f.read_text()
start = ("    attempted = set()\n\n    # Repetition with the same seed and target would give the same layout.\n"
         "    for idx in range(len(schedule)):\n")
end = "        accept(plan, meta, mode, label)\n    return finish()\n"
i = s.index(start)
j = s.index(end) + len(end)
block = s[i:j]
head = "    attempted = set()\n\n"
loop = block[len(head):-len("    return finish()\n")]
loop = "\n".join(("    " + ln if ln.strip() else ln) for ln in loop.split("\n"))
new = head + '''    # Research option: after the whole schedule, spend spare time re-running
    # the target passes (n + 1) with scaled strip widths. Off by default.
    scales = [None] + [
        float(x) for x in os.getenv("SEAMNEST_REFILL", "").split(",") if x.strip()
    ]
    for sweep, scale in enumerate(scales):
        if sweep:
            if remaining() < 4.0 or best is None or bestn >= upper:
                break
            schedule = [
                (m, st * scale, sc, r)
                for m, st, sc, r in schedule[:tail]
                if m == 7 or (m >= 11 and r > 0)
            ]
            ordered_index = mixed_index = retry_index = extra_index = -1
            tail = len(schedule) + 1
''' + loop + "    return finish()\n"
f.write_text(s[:i] + new + s[j:])
print("patched")

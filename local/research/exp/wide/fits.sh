# fits.sh BIN : how often drafts of a given length can be closed
cd ~/seam-next
.venv/bin/python /mnt/d/IU/local/research/exp/wide/mkin.py 30 run/in30 < <(tr -d '\r' < /mnt/d/IU/local/research/exp/wide/easy.txt)
.venv/bin/python - <<'P'
from pathlib import Path
for q in Path("run/in30").glob("*.txt"):
    t = q.read_text().split("\n", 1); h = t[0].split(); h[3] = "4.0"; q.write_text(" ".join(h) + "\n" + t[1])
P
ls run/in30 | sed 's/.txt//' | awk 'NR%3!=0' | xargs -P 14 -I{} sh -c "SEAMNEST_LANE_DEBUG=1 .cache/$1 < run/in30/{}.txt 2>&1 >/dev/null | grep -aE '^fit|^again|^evals|^start' | sed 's/^/{} /'" > run/fits.txt
.venv/bin/python - <<'P'
import re, collections
b = collections.defaultdict(list); last = {}; again = collections.Counter()
for l in open("run/fits.txt"):
    m = re.search(r"fit left (\S+) used (\S+) full (\S+) loss (\S+) -> (\w+) t (\S+)", l)
    if m: full = float(m[3]); b[int((full - 6000) // 20)].append((m[5] == "OK", float(m[1]), float(m[4])))
    if " again " in l:
        q = l.split(); again["better" if float(q[5]) < .9 * float(q[3]) else "same"] += 1; last[q[0]] = float(q[5])
for k in sorted(b): v = b[k]; r = sorted(x[1] for x in v if not x[0]); print(f"draft over by {20*k:4d}..{20*k+20:4d} mm: {sum(x[0] for x in v):3d}/{len(v):3d} closed, median rest loss {r[len(r)//2] if r else 0:.1f}")
print(dict(again), "last loss of retried", sorted(last.values())[:20])
P

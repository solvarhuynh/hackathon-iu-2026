"""Gói sơ đồ xếp thật của set_000573 thành src/sheets.json.
  python timeline/pack.py <thư mục chứa 0.json, 1.json, ...>
Tên tệp là số thứ tự mục trong STEPS, riêng nhánh một chiều là branch.json. Sơ đồ đã gói từ trước được giữ lại.
Mỗi mảnh lưu thành loại, x, y, góc, số bộ."""
import json, math, sys
from collections import Counter
from pathlib import Path
root = Path(__file__).resolve().parents[1]
data = json.loads((root / "data/iu/train/set_000573.json").read_text())
ps = data["pieces"]; index = {p["id"]: i for i, p in enumerate(ps)}
def area(v): return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(v, v[1:] + v[:1]))) / 2
rank = sorted(range(len(ps)), key=lambda i: -area(ps[i]["vertices"]) * ps[i]["quantity"]); place = {t: k for k, t in enumerate(rank)}
kit = sum(area(p["vertices"]) * p["quantity"] for p in ps); out = root / "timeline/src/sheets.json"
sims = json.loads(out.read_text())["sims"] if out.exists() else {}
for f in sorted((f for f in Path(sys.argv[1]).glob("*.json") if f.stem.isdigit() or f.stem == "branch"), key=lambda f: int(f.stem) if f.stem.isdigit() else 999):
    rows, worst, seen = [], 0, Counter()
    for q in json.loads(f.read_text())["placements"]:
        t = index[q["piece_id"]]; a, b = ps[t]["vertices"], q["vertices"]; n = len(a); seen[q["set_id"], t] += 1
        ca, cb = [[sum(v[k] for v in s) / n for k in (0, 1)] for s in (a, b)]
        c = sum((p[0]-ca[0])*(r[0]-cb[0]) + (p[1]-ca[1])*(r[1]-cb[1]) for p, r in zip(a, b)); s = sum((p[0]-ca[0])*(r[1]-cb[1]) - (p[1]-ca[1])*(r[0]-cb[0]) for p, r in zip(a, b))
        w = math.atan2(s, c); co, si = math.cos(w), math.sin(w); x, y = cb[0]-co*ca[0]+si*ca[1], cb[1]-si*ca[0]-co*ca[1]
        worst = max(worst, max(math.hypot(co*p[0]-si*p[1]+x-r[0], si*p[0]+co*p[1]+y-r[1]) for p, r in zip(a, b)))
        rows.append((place[t], int(cb[1] // 60), cb[0], [place[t], round(x, 1), round(y, 1), round(w, 4), q["set_id"]]))
    kits = len({k for k, _ in seen}); assert worst < 0.05 and all(seen[k, t] == p["quantity"] for k in {k for k, _ in seen} for t, p in enumerate(ps)), (f, worst)
    rows.sort(key=lambda r: r[:3]); sims[f.stem] = {"kits": kits, "util": round(kits * kit / 9e4, 2), "pieces": [r[3] for r in rows]}
    print(f.stem, kits, "bộ", sims[f.stem]["util"], "%", len(rows), "mảnh")
out.write_text(json.dumps({"name": "573", "shapes": [[[round(v, 1) for v in p] for p in ps[t]["vertices"]] for t in rank], "sims": sims}, separators=(",", ":")), newline="\n"); print(out.stat().st_size // 1024, "KB")

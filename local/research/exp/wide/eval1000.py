"""Join a new run with an earlier table on 1000 sheets: python eval1000.py [NEWDIR OLDTABLE OLDCOL]. Sheets that were not run again keep the old result, column nguon says which."""
import csv, json, sys
R = "local/research/results/"
NEW, OLD, COL = sys.argv[1:4] if len(sys.argv) > 3 else ("2026-12-25-mep-lan", "modal-1k/eval-1000.csv", "n_ban_24_12")
old = {r["file"]: r for r in csv.DictReader(open(R + OLD))}
new = {r["file"]: r for r in map(json.loads, open(R + NEW + "/full-1000.jsonl"))}
rows = []
for q, o in old.items():
    a, b = float(o["kit_area_mm2"]), new.get(q); n = b["n"] if b else int(o["n"])
    rows.append(dict(file=q, group=o["group"], nguon="moi" if b else "ban-24-12", kit_area_mm2=o["kit_area_mm2"], **{COL: o["n"]}, n=n, WA_mm2=round(9e6 - n * a, 4),
        phan_tram=round(n * a / 9e4, 4), khe_nho_nhat_mm=b["gap"] if b else o.get("min_gap_mm") or o["khe_nho_nhat_mm"], giay=b["seconds"] if b else o.get("seconds") or o["giay"], hop_le=b["valid"] if b else o.get("valid") or o["hop_le"]))
with open(R + NEW + "/eval-1000.csv", "w", newline="") as h:
    w = csv.DictWriter(h, rows[0], lineterminator="\n"); w.writeheader(); w.writerows(rows)
def show(t, s):
    d = [r["n"] - int(r[COL]) for r in s]; x = [r for r in s if r["nguon"] == "moi"]; k = sorted(float(r["giay"]) for r in x)
    print(f"{t}: {len(s)} sheets, {len(x)} new, kits {sum(int(r[COL]) for r in s)} -> {sum(r['n'] for r in s)}, mean {sum(float(r['kit_area_mm2']) * int(r[COL]) for r in s)/9e4/len(s):.3f} -> {sum(r['phan_tram'] for r in s)/len(s):.3f}%, waste {sum(9e6 - float(r['kit_area_mm2']) * int(r[COL]) for r in s)/1e6:.2f} -> {sum(r['WA_mm2'] for r in s)/1e6:.2f} m2, up {sum(z > 0 for z in d)} same {sum(z == 0 for z in d)} down {sum(z < 0 for z in d)}, invalid {sum(not int(r['hop_le']) for r in s)}, gap {min(float(r['khe_nho_nhat_mm']) for r in s):.4f}, median {k[len(k)//2] if k else 0} max {k[-1] if k else 0} s")
show("holdout", [r for r in rows if r["group"] == "holdout"]); show("train", [r for r in rows if r["group"] != "holdout"]); show("all", rows)
u = [r["phan_tram"] for r in rows]; print("at least 90%:", sum(x >= 90 for x in u), " under 80%:", sum(x < 80 for x in u), " best", max(u), " worst", min(u))

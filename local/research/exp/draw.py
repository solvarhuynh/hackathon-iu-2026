import json, sys
from PIL import Image, ImageDraw
import colorsys
out, *fs = sys.argv[1:]
H = 560; im = Image.new("RGB", (2100, (H // 1 - 20) * len(fs)), "white"); d = ImageDraw.Draw(im)
for k, f in enumerate(fs):
    pl = json.load(open(f))["placements"]; ids = sorted({b["piece_id"] for b in pl}); y0 = k * (H - 20) + 10; s = .34
    d.rectangle([5, y0, 5 + 6000 * s, y0 + 1500 * s], outline="black", fill=(60, 60, 60))
    for b in pl:
        c = tuple(int(255 * t) for t in colorsys.hsv_to_rgb(ids.index(b["piece_id"]) / len(ids), .45, .98))
        d.polygon([(5 + x * s, y0 + y * s) for x, y in b["vertices"]], fill=c, outline="black")
im.save(out)

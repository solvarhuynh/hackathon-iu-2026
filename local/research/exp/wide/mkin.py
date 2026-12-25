"""mkin.py SECONDS OUTDIR < sheet list : write mode 40 inputs"""
import json, sys, os
from pathlib import Path
sys.path.insert(0, os.getcwd())
from engine import core
from engine.geometry import Problem
o = Path(sys.argv[2]); o.mkdir(exist_ok=True)
for l in sys.stdin:
    f, n = l.split(); p = Problem(json.loads(Path(f"data/iu/train/{f}.json").read_text()))
    (o / f"{f}.txt").write_text(core.encode(p, 40, 1.0, 4.0, (), 1, float(sys.argv[1]), (), int(n))[0])

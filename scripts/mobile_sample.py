"""Build a clearly labelled, independent practice sheet for the Expo client only."""

import json
import os
from pathlib import Path

from engine import core
from engine.geometry import ROOT, TRAIN, Problem, check

path = Path(ROOT / "mobile/assets/practice.json")
data = json.loads((TRAIN / "set_000000.json").read_text())
p = Problem(data)
# The bundled practice sheet follows the same 15 s solver as the public app.
# It never enters solve() or the library as a saved answer.
os.environ["SEAMNEST_SPRINT"] = "1"
plan = core.solve(p, budget=15, quality="auto", gap=1)
example = dict(
    placements=plan,
    radii={},
    name="set_000000.json",
    L=data["L"],
    W=data["W"],
    completed=[],
    issue="",
    created=0,
    expires=0,
    revision=0,
    gap=1,
)
report = check(p, json.loads(json.dumps(plan)))
if not report["valid"] or not report["n"]:
    raise ValueError("Mẫu thực hành không hợp lệ.")
example.update({k: report[k] for k in ("n", "util", "minGap")})
path.write_text(json.dumps(example, separators=(",", ":"), allow_nan=False))
print("Mẫu thực hành", report["n"], len(plan))

import json
import subprocess
from functools import lru_cache

import numpy as np

from .geometry import ROOT

# IDs are stable across saved jobs, even when the learned portfolio changes.
STARTS = (11, 17, 18)


def infer(model, v):
    v = np.array(v, dtype=np.float32)

    def leaf(t):
        while "leaf" not in t:
            branch = (
                t["yes"]
                if v[int(t["split"][1:])] < np.float32(t["split_condition"])
                else t["no"]
            )
            t = next(node for node in t["children"] if node["nodeid"] == branch)
        return t["leaf"]

    return [0.0, *[sum(leaf(t) for t in trees) for trees in model["trees"]]]


@lru_cache
def load():
    return json.loads((ROOT / "models" / "policy.json").read_text())


def recommend(p, gap, pins, simulate=True):
    if (
        not simulate
        or pins
        or any(p.r)
        or (p.L, p.W) != (6000, 1500)
        or gap != 1
        or p.bound(gap) > 100
        or not (6 <= len(p.ps) <= 16 and 9 <= p.m <= 40)
    ):
        return {"ai": False, "order": [1, 2, 3], "gain": []}
    try:
        model = load()
        if model["modes"] != list(STARTS):
            raise ValueError("Mô hình dùng bộ chiến lược cũ.")
        gain = infer(model, p.features + (probe(p) if model["probe"] else []))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return {"ai": False, "order": [1, 2, 3], "gain": []}
    return {
        "ai": True,
        "order": sorted(STARTS, key=lambda i: -gain[STARTS.index(i)]),
        "modes": list(STARTS),
        "gain": [round(a, 3) for a in gain],
    }


def probe(p):
    # A single short prefix per strategy on a coarser grid. Discard the
    # coordinates. Compare densities and the fraction inserted in holes.
    from .core import BIN, encode

    count = max(1, int(0.62 * p.bound(1)))
    densities = []
    for mode in STARTS:
        raw, _ = encode(p, mode, 1.0, 5.0, (), 0, 0.35, ())
        header, body = raw.split("\n", 1)
        attrs = header.split()
        attrs[6:8] = [str(count)] * 2
        out = subprocess.check_output(
            [str(BIN)], input=" ".join(attrs) + "\n" + body, text=True, timeout=0.65
        )
        n, used, _, filled, _, stopped = out.splitlines()[0].split()
        if int(stopped):
            raise ValueError("Hết thời gian thăm dò")
        densities.append(int(n) * p.area / max(float(used) * p.W, 1.0))
    return [
        *densities,
        densities[1] - densities[0],
        densities[2] - densities[0],
        int(filled) / (count * p.m),
    ]

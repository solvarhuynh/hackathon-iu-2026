"""Input geometry and an independent rigid-fit verifier, in millimetres."""

import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import shapely as sh

ROOT = Path(__file__).resolve().parents[1]
TRAIN = ROOT / "data" / "iu" / "train"
EPS = 1e-6


def require(ok, message):
    if not ok:
        raise ValueError(message)


def num(x):
    return type(x) in (int, float) and abs(x) < 1e10 and math.isfinite(x)


def point(q):
    return isinstance(q, list) and len(q) == 2 and all(num(x) for x in q)


def carray(v):
    a = np.asarray(v, dtype=float)
    return a[:, 0] + 1j * a[:, 1]


def rectangle(shape):
    z = carray(shape.convex_hull.exterior.coords)[:-1]
    a = -np.angle(np.roll(z, -1) - z)
    p = np.exp(1j * a[:, None]) * z
    w, h = np.ptp(p.real, axis=1), np.ptp(p.imag, axis=1)
    i = int(np.argmin(w * h))
    return (
        float(a[i] % (math.pi / 2)),
        float(w[i] * h[i]),
        float(max(w[i], h[i]) / min(w[i], h[i])),
    )


class Problem:
    def __init__(self, data):
        require(isinstance(data, dict), "Đầu vào cần là một đối tượng JSON.")
        self.data = data
        self.L, self.W = data.get("L"), data.get("W")
        require(
            all(type(t) is int and 1 <= t <= 6000 for t in (self.L, self.W)),
            "Kích thước vải phải là số nguyên từ 1 đến 6.000 mm.",
        )
        self.sheet = self.L * self.W
        self.ps = data.get("pieces")
        require(
            isinstance(self.ps, list) and 1 <= len(self.ps) <= 30,
            "Cần từ 1 đến 30 loại mảnh.",
        )
        self.ids = {}
        self.orig = []
        self.r = []
        self.oversized_circle = False
        self.areas = []
        self.angles = []
        self.counts = {}
        dd = 0
        self.hull_perimeter = 0.0
        areas = []
        hulls = []
        boxes = []
        aspects = []
        verts = []
        for i, p in enumerate(self.ps):
            require(isinstance(p, dict), "Mảnh không đúng định dạng.")
            name = p.get("id")
            require(
                isinstance(name, str) and name and name not in self.ids,
                "Mã mảnh phải là chuỗi khác rỗng và không trùng nhau.",
            )
            q = p.get("quantity")
            require(
                type(q) is int and 1 <= q <= 40, f"{name} có số lượng không hợp lệ."
            )
            self.ids[name] = i
            self.counts[name] = q
            require(
                ("radius" in p) != ("vertices" in p),
                f"{name} cần đúng một dạng hình học.",
            )
            if "radius" in p:
                r = p["radius"]
                require(
                    type(r) is int and r >= 1,
                    f"{name} cần bán kính nguyên dương.",
                )
                # Test the exact integer diameter before floating-point work.
                # A circle tangent to both edges still fits.
                diam = 2 * r
                self.oversized_circle |= diam > min(self.L, self.W)
                try:
                    area = math.pi * r * r
                except OverflowError:
                    area = math.inf
                box = diam * diam
                hull = area
                aspect = 1.0
                angle = 0.0
                perimeter = 2 * math.pi * r if not self.oversized_circle else 0.0
                z = np.array([], dtype=complex)
            else:
                v = p["vertices"]
                require(
                    isinstance(v, list)
                    and 3 <= len(v) <= 256
                    and all(point(a) for a in v),
                    f"{name} cần 3 đến 256 đỉnh hữu hạn.",
                )
                z = carray(v)
                shape = sh.Polygon(v)
                require(
                    shape.is_valid and shape.area > 0 and (z != np.roll(z, 1)).all(),
                    f"{name} có đa giác tự cắt, đỉnh trùng hoặc diện tích bằng 0.",
                )
                angle, box, aspect = rectangle(shape)
                area = shape.area
                convex = shape.convex_hull
                hull = convex.area
                perimeter = convex.length
                diam = float(abs(z[:, None] - z).max())
                r = 0
            self.r.append(r)
            self.orig.append(z)
            self.angles.append(angle)
            self.areas.append(area if math.isfinite(area) else None)
            areas.append(area * q)
            if self.oversized_circle:
                # Validate every remaining piece and quantity, but skip features
                # and offsets that cannot be used for a complete kit.
                continue
            hulls.append(hull * q)
            boxes.append(box * q)
            aspects.append(aspect)
            verts.append(len(z))
            dd += diam * q
            self.hull_perimeter += perimeter * q
        self.m = sum(self.counts.values())
        require(self.m <= 40, "Tổng số mảnh trong một bộ vượt quá 40.")
        self.area = sum(areas)
        if self.oversized_circle:
            if not math.isfinite(self.area):
                self.area = None
            self.features = []
            return
        top = sorted(areas, reverse=True)
        self.features = list(
            map(
                float,
                [
                    len(self.ps),
                    self.m,
                    self.area / self.sheet,
                    self.area / sum(hulls),
                    self.area / sum(boxes),
                    max(aspects),
                    np.mean(aspects),
                    max(verts),
                    np.mean(verts),
                    top[0] / self.area,
                    sum(top[:3]) / self.area,
                    min(self.areas) / max(self.areas),
                    np.std(self.areas) / np.mean(self.areas),
                    dd / math.sqrt(self.area),
                    sum(n == 1 for n in self.counts.values()) / len(self.ps),
                    np.std(list(self.counts.values())),
                ],
            )
        )

    def bound(self, g):
        if self.oversized_circle:
            return 0
        # The g/2 offsets have disjoint interiors. Dilation of a connected
        # piece adds at least as much area as dilation of its convex hull
        # (see docs/NGHIEN-CUU.md). Include checker tolerances on both sides.
        r = (g - EPS) / 2
        length, width = self.L + 2 * EPS, self.W + 2 * EPS
        disc = math.pi * r * r
        sheet = length * width
        expanded = sheet + 2 * r * (length + width) + disc
        kit = self.area + r * self.hull_perimeter + self.m * disc
        return math.floor(min(sheet / self.area, expanded / kit) + 1e-10)


def fit(problem, p):
    require(
        isinstance(p, dict)
        and type(p.get("set_id")) is int
        and isinstance(p.get("piece_id"), str)
        and p["piece_id"] in problem.ids,
        "Sai mã mảnh hoặc mã bộ.",
    )
    i = problem.ids[p["piece_id"]]
    if problem.r[i]:
        require(2 * problem.r[i] <= min(problem.L, problem.W), "Mảnh vượt mép vải.")
        require(
            point(p.get("center")) and "vertices" not in p,
            "Tâm hình tròn không hợp lệ.",
        )
        return i, 0.0, *p["center"]
    v = p.get("vertices")
    x = problem.orig[i]
    require(
        isinstance(v, list)
        and len(v) == len(x)
        and all(point(q) for q in v)
        and "center" not in p,
        "Sai số lượng hoặc định dạng đỉnh.",
    )
    y = carray(v)
    rot = np.vdot(x - x.mean(), y - y.mean())
    require(abs(rot) > 0, "Mảnh co về một điểm.")
    rot /= abs(rot)
    shift = y.mean() - rot * x.mean()
    require(
        float(abs(y - (rot * x + shift)).max()) <= EPS,
        "Đổi kích thước, lật hoặc sai thứ tự đỉnh.",
    )
    return i, float(np.angle(rot)), float(shift.real), float(shift.imag)


def placed(problem, pose, sid):
    i, a, x, y = pose
    out = {"piece_id": problem.ps[i]["id"], "set_id": sid}
    if problem.r[i]:
        out["center"] = [round(x, 10), round(y, 10)]
    else:
        z = problem.orig[i] * np.exp(1j * a) + complex(x, y)
        out["vertices"] = np.column_stack((z.real, z.imag)).round(10).tolist()
    return out


def _unique_fields(pairs):
    # A duplicate JSON key would silently overwrite an earlier placement.
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Tệp placements có tên trường JSON bị lặp.")
    return obj


def read_placements(text):
    """Validate the submission format separately from geometric feasibility."""
    obj = json.loads(text, object_pairs_hook=_unique_fields)
    return submission_items(obj)


def submission_items(obj):
    """Check the output fields before geometric verification on CLI and web."""
    if not isinstance(obj, dict) or set(obj) != {"placements"}:
        raise ValueError("Tệp kết quả chỉ được chứa trường placements.")
    items = obj["placements"]
    if not isinstance(items, list):
        raise ValueError("Trường placements phải là một danh sách.")
    polygon = {"piece_id", "set_id", "vertices"}
    circle = {"piece_id", "set_id", "center"}
    for i, item in enumerate(items):
        if not isinstance(item, dict) or set(item) not in (polygon, circle):
            raise ValueError(
                f"placements[{i}] chỉ được chứa piece_id, set_id "
                "và một trong hai trường vertices hoặc center."
            )
    return items


def check(problem, placements, gap=1.0, partial=False):
    require(isinstance(placements, list), "Thiếu danh sách placements.")
    require(len(placements) <= 100000, "Quá nhiều mảnh để kiểm tra trong một lần.")
    counts = defaultdict(Counter)
    geoms = []
    radii = []
    issues = []
    errors = 0

    def fail(msg, indices):
        nonlocal errors
        errors += 1
        if len(issues) < 40:
            issues.append({"message": msg, "indices": indices})

    for j, part in enumerate(placements):
        try:
            i, a, x, y = fit(problem, part)
        except ValueError as ex:
            fail(str(ex), [j])
            continue
        r = problem.r[i]
        counts[part["set_id"]][part["piece_id"]] += 1
        if r:
            geo = sh.Point(x, y)
        else:
            v = problem.orig[i] * np.exp(1j * a) + complex(x, y)
            geo = sh.Polygon(np.column_stack((v.real, v.imag)))
        left, d, h, t = geo.bounds
        if min(left - r, d - r, problem.L - h - r, problem.W - t - r) < -EPS:
            fail("Mảnh vượt mép vải.", [j])
        radii.append(r)
        geoms.append(geo)
    for sid, c in counts.items():
        if not c <= Counter(problem.counts) or (not partial and c != problem.counts):
            fail(f"Bộ {sid} thiếu hoặc thừa mảnh.", [])
    nearest = None
    pair = []
    if len(geoms) >= 2 and len(geoms) == len(placements):
        # STRtree works on centres of circles. Expand the query before
        # subtracting both radii from exact Euclidean distances.
        arr = np.array(geoms, dtype=object)
        rr = np.array(radii)
        tree = sh.STRtree(arr)
        # A nearby pair of polygons can enter the broad phase solely due
        # to the largest circle. It need not minimize the true boundary gap.
        # Seed a global upper bound, then query every potentially closer pair.
        radius = float(rr.max())
        if radius:
            a, b = tree.query_nearest(arr, exclusive=True, all_matches=False)
            hi = float(
                np.min(sh.distance(arr[a], arr[b]) - rr[a] - rr[b], initial=math.inf)
            )
            if not math.isfinite(hi):
                hi = 0.0
        else:
            hi = 0.0
        # Most layouts have many contacts just above the working gap.
        # A small look-ahead avoids a second full nearest-neighbour pass.
        limit = max(gap + 0.05, hi) + EPS
        batch = max(1, 500000 // len(arr))
        for start in range(0, len(arr), batch):
            stop = start + batch
            ii, jj = tree.query(
                arr[start:stop],
                predicate="dwithin",
                distance=rr[start:stop] + radius + limit,
            )
            ii = ii + start
            mask = ii < jj
            ii, jj = ii[mask], jj[mask]
            if not len(ii):
                continue
            ds = sh.distance(arr[ii], arr[jj]) - rr[ii] - rr[jj]
            k = int(np.argmin(ds))
            if nearest is None or ds[k] < nearest:
                nearest = max(0.0, float(ds[k]))
                pair = [int(ii[k]), int(jj[k])]
            bad = np.flatnonzero(ds < gap - EPS)
            for k in bad[:40]:
                fail(
                    f"Khe {max(0, float(ds[k])):.6f} mm nhỏ hơn {gap:g} mm.",
                    [int(ii[k]), int(jj[k])],
                )
            errors += max(0, len(bad) - 40)
        if nearest is None and not radius:
            # No collisions or duplicates. For all-polygons the GEOS nearest
            # neighbour query is already exact.
            ii, jj = tree.query_nearest(arr, exclusive=True, all_matches=False)
            ds = sh.distance(arr[ii], arr[jj])
            k = int(np.argmin(ds))
            nearest = float(ds[k])
            pair = [int(ii[k]), int(jj[k])]
        if nearest is not None:
            nearest = round(nearest, 9)
    n = len(counts) if not errors and not partial else 0
    used = n * problem.area if n else 0.0
    return dict(
        valid=not errors,
        n=n,
        WA=problem.sheet - used,
        util=used / problem.sheet,
        minGap=nearest,
        closest=pair,
        errors=issues,
        errorCount=errors,
    )

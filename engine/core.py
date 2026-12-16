import math
import subprocess
import time

from .geometry import ROOT, check, fit, placed, require

BIN = ROOT / ".cache" / "nest"
MODES = [
    "Hộp bao",
    "Theo từng bộ",
    "Gom theo loại",
    "Ghép ngược đầu",
    "Xoay theo cạnh",
    "Ghép và nén",
    "Lấp khoảng trống",
    "Tháo và xếp lại",
    "Lưới hình tròn",
    "Lưới chữ nhật",
    "Góc vuông · IU",
    "Cân bằng biên",
    "Bám cạnh dài",
    "Tinh chỉnh góc",
    "Bám mép vải",
    "Căn theo dải",
    "Ghép cặp sát mép",
    "Căn dải theo biên cong",
    "Ưu tiên chiều dài",
    "Ép biên cong",
    "Nén và xoay đồng thời",
    "Xếp nhiều phương án",
]


def encode(problem, mode, gap, step, pins, rounds, seconds, warm, target=0):
    # Keep a 0.01 mm working allowance, never included at the cloth edges.
    # Bound the amount of memory used on pathological tiny shapes.
    max_count = min(
        28000 // problem.m,
        1200000
        // max(
            1,
            sum(
                len(v) * p["quantity"]
                for v, p in zip(problem.orig, problem.ps, strict=True)
            ),
        ),
    )
    if mode == 10:
        # Only the separate viewer preset uses the demo site's display cap.
        max_count = min(max_count, 400 // problem.m)
    upper = min(problem.bound(gap), max_count)
    lower = max([1, target] + [p["set_id"] for p in pins])
    rows = [
        f"{problem.L} {problem.W} {gap + 0.01} {step} {len(problem.ps)} {mode} {upper} {lower} {rounds} {int(seconds * 1000)}"
    ]
    for i, p in enumerate(problem.ps):
        v = p.get("vertices", [])
        rows.append(
            f"{p['quantity']} {problem.areas[i]} {problem.angles[i]} {problem.r[i]} {len(v)} "
            + " ".join(f"{x} {y}" for x, y in v)
        )
    rows.append(str(len(pins)))
    rows.extend(" ".join(map(str, fit(problem, p))) for p in pins)
    rows.append(str(len(warm)))
    rows.extend(" ".join(map(str, fit(problem, p))) for p in warm)
    # A complete restart only needs the next target and the operator locks.
    # The Python side retains the last verified incumbent.
    rows.append(str(int(target > 0)))
    return "\n".join(rows) + "\n", upper


def trial(
    problem,
    mode,
    seconds=30,
    gap=1.0,
    step=3.0,
    pins=(),
    rounds=6,
    warm=(),
    cancel=None,
    target=0,
):
    data, cap = encode(problem, mode, gap, step, pins, rounds, seconds, warm, target)
    start = time.monotonic()
    if not cap:
        return [], dict(
            pairs=0,
            filled=0,
            repairs=0,
            used=0,
            limited=False,
            seconds=0,
            aborted=False,
        )
    with subprocess.Popen(
        [str(BIN)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
    ) as proc:
        try:
            while True:
                if cancel and cancel():
                    proc.kill()
                    return None, None
                left = seconds + 0.4 - (time.monotonic() - start)
                if left <= 0:
                    raise subprocess.TimeoutExpired(str(BIN), seconds)
                try:
                    wait = min(0.15, left) if cancel else left
                    output, _ = proc.communicate(input=data, timeout=wait)
                    break
                except subprocess.TimeoutExpired:
                    # Retrying with input=None drains stdout but cannot finish
                    # writing a partially sent request. Do not strand the child
                    # waiting on stdin for the rest of this pass.
                    if not cancel or (proc.stdin and not proc.stdin.closed):
                        raise
                    data = None
            if proc.returncode:
                raise subprocess.CalledProcessError(proc.returncode, str(BIN))
        finally:
            if proc.poll() is None:
                proc.kill()
    lines = iter(output.splitlines())
    n, used, pairs, filled, repairs, aborted = next(lines).split()
    n = int(n)
    if pins and n == 0:
        return None, None
    todo = [[] for _ in problem.ps]
    for i, p in enumerate(problem.ps):
        for sid in range(1, n + 1):
            rest = p["quantity"] - sum(
                1 for b in pins if b["piece_id"] == p["id"] and b["set_id"] == sid
            )
            todo[i].extend([sid] * rest)
        todo[i].reverse()
    plan = list(pins)
    for j, line in enumerate(lines):
        if j < len(pins):
            continue
        i, a, x, y = line.split()
        i = int(i)
        plan.append(placed(problem, (i, float(a), float(x), float(y)), todo[i].pop()))
    require(len(plan) == n * problem.m, "Thiếu mảnh khi ghép bộ.")
    return plan, dict(
        pairs=int(pairs),
        filled=int(filled),
        repairs=int(repairs),
        used=round(max(0, float(used) - gap - 0.01), 5),
        limited=cap < problem.bound(gap),
        seconds=round(time.monotonic() - start, 4),
        aborted=bool(int(aborted)),
    )


def lattice(p, gap):
    """Stagger rows in either direction, using the available slack at the edge."""
    r = p.r[0]
    pitch = 2 * r + gap
    best = []
    for length, width, swap in [(p.L, p.W, False), (p.W, p.L, True)]:
        if min(length, width) < 2 * r:
            break
        slack = (length - 2 * r) % pitch
        # A half-pitch offset can lose a circle on every other row.
        # The largest offset that preserves all columns may do better.
        for shift in (pitch / 2, min(slack, pitch / 2), 0):
            points = []
            rise = math.sqrt(pitch**2 - shift**2)
            for row in range(1 + int((width - 2 * r + 1e-8) / rise)):
                y = r + row * rise
                x = r + (shift if row % 2 else 0)
                while x + r <= length + 1e-8 and len(points) < 28000:
                    points.append([y, x] if swap else [x, y])
                    x += pitch
                if len(points) == 28000:
                    break
            if len(points) > len(best):
                best = points
    return [
        placed(p, (0, 0, *pt), j // p.m + 1)
        for j, pt in enumerate(best[: len(best) // p.m * p.m])
    ]


def rectangle_grid(p, gap):
    """Enumerate one straight cut with independently rotated regular blocks."""
    blocks = []
    for quarter in (0, math.pi / 2):
        a = p.angles[0] + quarter
        z = p.orig[0] * complex(math.cos(a), math.sin(a))
        w, h = float(z.real.max() - z.real.min()), float(z.imag.max() - z.imag.min())
        if abs(w * h - p.area / p.m) > 1e-5:
            return None
        blocks.append((a, w + gap, h + gap, float(z.real.min()), float(z.imag.min())))

    # Work in pitches including the gap. The final gap lies outside the sheet.
    best = 0
    rows = []
    for vertical in (True, False):
        length, width = (p.L, p.W) if vertical else (p.W, p.L)
        u, v = (1, 2) if vertical else (2, 1)
        a, b = blocks
        across = length + gap + 1e-8
        na, nb = (int((width + gap + 1e-8) / block[v]) for block in blocks)
        for i in range(int(across / a[u]) + 1):
            j = max(0, int((across - i * a[u]) / b[u]))
            total = min(28000, i * na + j * nb) // p.m * p.m
            if total > best:
                best = total
                rows = [(vertical, a, 0, i, na), (vertical, b, i * a[u], j, nb)]
    out = []
    for vertical, (angle, dx, dy, mx, my), offset, count, size in rows:
        for k in range(min(best - len(out), count * size)):
            i, j = divmod(k, size)
            x, y = (offset + i * dx, j * dy) if vertical else (j * dx, offset + i * dy)
            out.append(placed(p, (0, angle, x - mx, y - my), len(out) // p.m + 1))
    return out


def solve(
    p,
    budget=15,
    quality="auto",
    gap=1,
    pins=(),
    start_plan=None,
    emit=lambda *args: None,
    cancel=lambda: False,
):
    from .predict import recommend

    require(
        1 <= budget <= 110
        and quality in ("quick", "auto", "deep", "viewer")
        and 1 <= gap <= 20,
        "Cấu hình không hợp lệ.",
    )
    start = time.monotonic()
    remaining = lambda: budget - (time.monotonic() - start)
    require(
        all(type(b.get("set_id")) is int and 1 <= b["set_id"] <= 28000 for b in pins),
        "Mã bộ được khóa không hợp lệ.",
    )
    if pins:
        require(
            check(p, list(pins), gap, True)["valid"],
            "Vị trí khóa vi phạm khe hoặc mép vải.",
        )
    preview = quality == "viewer"
    if preview:
        require(
            not pins and start_plan is None, "Mở khóa các mảnh trước khi chạy Demo IU."
        )
    choice = recommend(p, gap, pins, simulate=not preview)
    if preview:
        choice["order"] = [10]
    upper = p.bound(gap)
    best = None
    bestn = -1
    best_used = float("inf")
    emit("start", dict(bound=upper, choice=choice, m=p.m, area=p.area))

    def accept(plan, meta, mode, title):
        nonlocal best, bestn, best_used
        stats = check(p, plan, gap)
        if not stats["valid"]:
            emit("skip", dict(title=title, reason=stats["errors"][0]["message"]))
            return
        used = meta["used"]
        better = stats["n"] > bestn or (stats["n"] == bestn and used < best_used - 1e-6)
        if better:
            best = plan
            bestn = stats["n"]
            best_used = used
        record = dict(
            **meta,
            **stats,
            mode=mode,
            title=title,
            improved=better,
            elapsed=round(time.monotonic() - start, 4),
        )
        emit("result", record, plan)

    if start_plan is not None:
        require(
            check(p, start_plan, gap)["valid"], "Sơ đồ ban đầu không đáp ứng cấu hình."
        )
        require(
            all(b in start_plan for b in pins), "Thiếu vị trí khóa trong sơ đồ ban đầu."
        )
        base = [*pins, *[b for b in start_plan if b not in pins]]
        used = max(
            (
                max(q[0] for q in b["vertices"])
                if "vertices" in b
                else b["center"][0] + p.r[p.ids[b["piece_id"]]]
                for b in base
            ),
            default=0,
        )
        accept(
            base,
            dict(
                used=used,
                seconds=0,
                pairs=0,
                filled=0,
                repairs=0,
                limited=False,
                aborted=False,
            ),
            -1,
            "Sơ đồ đã khóa",
        )
    if len(p.ps) == 1 and not pins and not preview:
        v = lattice(p, gap) if p.r[0] else rectangle_grid(p, gap)
        if v is not None:
            mode = 8 if p.r[0] else 9
            used = max(
                (
                    q["center"][0] + p.r[0]
                    if p.r[0]
                    else max(x for x, y in q["vertices"])
                    for q in v
                ),
                default=0,
            )
            accept(
                v,
                dict(
                    used=used,
                    seconds=round(time.monotonic() - start, 4),
                    pairs=0,
                    filled=0,
                    repairs=0,
                    limited=upper * p.m > 28000,
                    aborted=False,
                ),
                mode,
                MODES[mode],
            )
    # The first result favours low latency. Further passes spend the remaining
    # budget on contacts, orientation refinement and a new complete set.
    # Each pass specifies its mode, strip height, time slice and search rounds.
    # Start with distinct strategies, then refine only accepted incumbents.
    schedule = [(i, 3.0, 2.5, 0) for i in choice["order"]] + [(0, 3.0, 1.5, 0)]
    if preview:
        schedule = [(10, 3.0, budget, 0)]
    elif quality == "quick":
        schedule += [(17, 2.0, min(1.5, budget), 5), (18, 2.5, budget, 5)]
    else:
        schedule += [
            (17, 2.0, 2.2, 12),
            (18, 2.5, 1.8, 12),
            (16, 3.0, 1.0, 12),
            (14, 2.0, 1.7, 12),
            (11, 2.0, 1.7, 12),
            (19, 1.4, 1.9, 12),
            (15, 3.0, 1.0, 12),
        ]
        repairs = [
            (12, 3.0, 1.6, 14),
            (6, 3.0, 1.0, 0),
            (4, 4.0, 1.2, 0),
            (5, 4.0, 1.5, 4),
            (7, 3.0, 1.5, 10),
            (11, 1.5, 1.5, 6),
        ]
        # The learned portfolio starts from polygons in the training domain.
        # Give compression and the beam time before the slower local repairs.
        # Keep the original repair order for locks and other input families.
        if not choice["ai"]:
            schedule += repairs
        schedule += [
            (17, 1.25, 2.4, 16),
            (18, 1.8, 2.0, 14),
            (20, 1.6, 12.0 if quality == "deep" else 8.5, 60),
        ]
        # Extend the verified incumbent only. The beam stores complete batches
        # of one type at a time, so keep pinned layouts on the other passes.
        if not pins:
            window = 10.0 if quality == "deep" else 6.0
            schedule += [(21, 2.2, window, 6), (21, 1.6, window, 6)]
        if choice["ai"]:
            schedule += repairs
    if quality == "deep":
        schedule += [
            (20, 1.25, 8.0, 64),
            (20, 2.0, 6.0, 90),
            (17, 0.8, 10.0, 52),
            (18, 1.0, 9.0, 40),
            (19, 0.9, 8.0, 40),
            (16, 1.5, 4.0, 40),
            (20, 0.9, 10.0, 75),
            (13, 2.5, 9.0, 40),
            (11, 1.0, 14.0, 30),
            (12, 1.5, 14.0, 36),
            (5, 2.0, 6.0, 6),
            (7, 2.0, 8.0, 28),
            (13, 1.5, 18.0, 60),
            (11, 0.8, budget, 42),
        ]
    for idx, (mode, step, sec, rounds) in enumerate(schedule):
        if cancel() or remaining() < 0.18 or (bestn >= upper and best is not None):
            break
        label = MODES[mode]
        if any(i == mode for i, *_ in schedule[:idx]):
            label += f" · {step:g} mm".replace(".", ",")
        # The three learned starts run independently at training resolution.
        refine = mode == 7 or (mode >= 11 and rounds > 0)
        emit("phase", dict(mode=mode, title=label, index=idx, total=len(schedule)))
        try:
            plan, meta = trial(
                p,
                mode,
                seconds=max(0.08, min(sec, remaining() - 0.15)),
                gap=gap,
                step=step,
                pins=pins,
                rounds=rounds,
                warm=best if mode == 7 and best else (),
                target=bestn + 1 if mode >= 11 and refine and best else 0,
                cancel=cancel,
            )
        except subprocess.TimeoutExpired:
            emit("skip", dict(title=label, reason="Hết thời gian của lượt thử."))
            continue
        if cancel():
            break
        if plan is None or (not plan and meta["aborted"]):
            emit("skip", dict(title=label, reason="Chưa tìm được sơ đồ đủ bộ."))
            continue
        if refine and best and len(plan) <= len(best):
            emit(
                "skip",
                dict(
                    title=label,
                    reason=f"Đã thử {meta['repairs']} lượt, chưa thêm được một bộ.",
                ),
            )
            continue
        accept(plan, meta, mode, label)
    if best is None:
        if cancel():
            return []
        require(not pins, "Chưa xếp đủ bộ với các mảnh đã khóa.")
        if not cancel():
            accept(
                [],
                dict(
                    used=0,
                    seconds=0,
                    pairs=0,
                    filled=0,
                    repairs=0,
                    limited=False,
                    aborted=False,
                ),
                -2,
                "Chưa xếp đủ bộ",
            )
    return best or []

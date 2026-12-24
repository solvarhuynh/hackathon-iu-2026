import math
import os
import subprocess
import time

from .geometry import ROOT, check, fit, placed, require
from .race import LaneRace, workers

BIN = ROOT / ".cache" / "nest"
RANKER = ROOT / "models" / "compaction-rank.txt"
RANKED = 31  # IDs 24 through 30 are reserved for standalone research probes.
RELOCATE = 32
COLUMNS = 33
MIXED = 34
ALNS = 35
PORTIONS = 36
CELLS = 37
WEAVE = 38
CONTACT = 39
# The contest allows 120 s for the whole program. Leave 4 s for start-up, the last
# check and the output file. From FULL seconds on, solve() runs the contest schedule.
LIMIT = 116
FULL = 100
HANDOVER = 45
# Search for the order of the two types after the 90 s portfolio.
ORDER_PASS = (MIXED, 2.5, 20.0, 5)
SPAN_PASS = (COLUMNS, 2.5, 20.0, 12)
ROW_PASS = (COLUMNS, 2.2, 12.0, 21)
ALNS_PASS = (ALNS, 2.5, 10.0, 96)
# Different strip heights change the contact pattern even at the same angle.
RELOCATION_STEPS = (3.15, 2.1, 3.65, 4.25)
# Variant 2 uses the original angle pair, 4 also tests tilted columns.
COLUMN_PASSES = ((2.5, 2), (2.2, 2), (4.1, 4), (2.85, 4), (3.25, 2), (2.7, 4))


def adaptive_enabled():
    return os.getenv("SEAMNEST_ALNS") == "1" and os.getenv("SEAMNEST_ADAPTIVE") == "1"


def extra_passes(p, target):
    """Prioritise a new contact pattern for the current target, never its ID."""
    dense = p.area * target > 0.89 * p.sheet
    # For large assemblies use the coarser resolution first. Try complementary
    # angles before repeated cells on the most densely packed targets.
    many = target * p.m >= 480
    coarse = (ALNS, 3.15, 9.0, 130)
    fine = (ALNS, 2.05, 9.0, 110)
    contact = (CONTACT, 2.8, 9.0, 88)
    cells = (WEAVE, 2.5, 9.0, 110)
    if dense:
        return [contact, coarse, cells]
    options = [
        coarse if many else fine,
        cells,
        contact,
        (MIXED, 3.05, 10.0, 5),
        fine if many else coarse,
        (COLUMNS, 2.85, 9.0, 12),
        (ALNS, 2.85, 8.0, 152),
        (MIXED, 2.15, 10.0, 5),
    ]
    # A near-by strip height changes which pairs can share a column. Only
    # spend time on that second discretisation after the full first search.
    if os.getenv("SEAMNEST_GRID_RETRY") == "1":
        options.extend([(MIXED, 2.10, 12.0, 5), (ALNS, 3.05, 9.0, 130)])
    return options


def balanced_passes(p, rank_pass):
    """Vary contact geometry early, while there is time to repair a full set."""
    # Estimated number of pieces at full density, independent of sample IDs.
    many = p.sheet * p.m > 590 * p.area
    small = sum(
        area * item["quantity"]
        for area, item in zip(p.areas, p.ps, strict=True)
        if area < 5000
    )
    # Mirror relocate.hpp's choice for the first proposal. Then try the other
    # chord depth (0.4 or 1.2 mm). Neither depth changes the validated gap.
    depths = (1, 3) if small > 0.08 * p.area else (3, 1)
    passes = [(21, 2.0, 4.0, 4)]
    if many:
        passes.append((21, 2.2, 3.5, 6))
    return passes + [
        (RELOCATE, 2.4, 7.0, depths[0]),
        (RELOCATE, 2.4, 6.0, depths[1]),
        (MIXED, 2.5, 5.5, 5),
        (COLUMNS, 2.5, 5.5, 2),
        (COLUMNS, 4.1, 5.0, 4),
        (RELOCATE, 3.15, 5.0, 2),
        (COLUMNS, 2.85, 4.0, 4),
        rank_pass,
        (20, 1.6, 4.0, 60),
    ]


def settle_on():
    """Ablation switch for the in-construction compaction pass (mode 22).

    Measured on 48 tuning cases: 929 sets without it, 925 with it, and the
    pass costs about two seconds of the budget. Off by default; the code
    stays for the ablation table in docs/NGHIEN-CUU.md.
    """
    return os.environ.get("SEAMNEST_SETTLE", "0") == "1"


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
    "Nén trong lúc xếp",
    "Nén hai chiều",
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
    if mode == RANKED:
        # An empty forest provides a geometry-only control with the exact
        # same proposals. The executable never opens training or result files.
        try:
            weights = (
                "0" if os.getenv("SEAMNEST_RANK") == "length" else RANKER.read_text()
            )
        except (OSError, UnicodeError):
            weights = "0"
        rows.append(weights.strip())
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
    n, used, pairs, filled, repairs, aborted, *extra = next(lines).split()
    require(len(extra) == int(mode == MIXED), "Sai định dạng kết quả từ bộ xếp.")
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
        **({"mixed_pieces": int(extra[0])} if mode == MIXED else {}),
        pairs=int(pairs),
        filled=int(filled),
        repairs=int(repairs),
        used=round(max(0, float(used) - gap - 0.01), 5),
        limited=cap < problem.bound(gap),
        seconds=round(time.monotonic() - start, 4),
        aborted=bool(int(aborted)),
    )


def decode(problem, text):
    """Read one complete unpinned layout, numbering the kits piece by piece."""
    head, *lines = text.splitlines()
    n, used, pairs, filled, repairs, aborted, *_ = head.split()
    seen = [0] * len(problem.ps)
    plan = []
    for line in lines:
        i, a, x, y = line.split()
        i = int(i)
        sid = 1 + seen[i] // problem.ps[i]["quantity"]
        seen[i] += 1
        plan.append(placed(problem, (i, float(a), float(x), float(y)), sid))
    require(len(plan) == int(n) * problem.m, "Thiếu mảnh khi ghép bộ.")
    return plan, dict(
        pairs=int(pairs),
        filled=int(filled),
        repairs=int(repairs),
        used=round(max(0, float(used) - 1.01), 5),
        limited=False,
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
        1 <= budget <= LIMIT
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
    eligible = quality in ("auto", "deep") and choice["ai"] and not pins
    sprint = (
        eligible
        and quality == "auto"
        and budget == 15
        and os.getenv("SEAMNEST_SPRINT") == "1"
    )
    long_auto = eligible and quality == "auto" and budget >= 90
    alns = long_auto and budget >= FULL and os.getenv("SEAMNEST_ALNS") == "1"
    adaptive = alns and adaptive_enabled()
    mixed = long_auto and (alns or os.getenv("SEAMNEST_MIXED") == "1")
    columns = mixed or (long_auto and os.getenv("SEAMNEST_COLUMNS") == "1")
    relocate = sprint or columns or (eligible and os.getenv("SEAMNEST_RELOCATE") == "1")
    ranked = eligible and (relocate or os.getenv("SEAMNEST_RANK") in ("1", "length"))
    # With an extended auto budget, run the complete ranked portfolio first.
    # No stored plan or reference count is used for either variant.
    extended = relocate and quality == "auto" and budget >= 30
    early_relocation = relocate and not extended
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

    def finish(title="Chưa xếp đủ bộ"):
        if best is None and not cancel():
            require(not pins, "Chưa xếp đủ bộ với các mảnh đã khóa.")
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
                title,
            )
        return best or []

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
    if p.oversized_circle:
        return finish("Đường kính hình tròn vượt khổ vải")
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
    extra_index = -1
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
        ]
        # A partial build that compacts its own front keeps the free space in
        # one piece, so the next batch still has somewhere to go.
        if settle_on():
            schedule += [(22, 1.6, 2.6, 6), (22, 2.2, 2.4, 14)]
        rank_pass = (RANKED, 2.25, 2.5 if budget < 30 or extended else 12.0, 3)
        if sprint:
            extra_index = len(schedule)
            schedule.extend(balanced_passes(p, rank_pass))
        elif early_relocation:
            # Get a cheap four-branch solution before the variable-cost search.
            extra_index = len(schedule)
            schedule += [
                (21, 2.0, 4.0, 4),
                (RELOCATE, 2.4, 9.5 if budget < 30 else 18.0, 2),
                rank_pass,
            ]
        if not sprint:
            schedule.append((20, 1.6, 12.0 if quality == "deep" else 8.5, 60))
        # Extend the verified incumbent only. The beam stores complete batches
        # of one type at a time, so keep pinned layouts on the other passes.
        if not pins and not sprint:
            window = 10.0 if quality == "deep" else 6.0
            schedule += [(21, 2.2, window, 6), (21, 1.6, window, 6)]
        if ranked:
            # Compare the two closest widths before the costlier wide passes.
            if not early_relocation:
                schedule.append(rank_pass)
        elif choice["ai"]:
            schedule += repairs
    # Make the experimental pass optional and keep the entire auto schedule.
    if (
        not sprint
        and (ranked or os.environ.get("SEAMNEST_BIAXIAL") == "1")
        and quality in ("auto", "deep")
        and not pins
        and len(p.ps) > 1
    ):
        schedule.append((23, 1.8, 7.0, 6))
    if quality == "deep":
        schedule += [
            (20, 1.25, 8.0, 64),
            (20, 2.0, 6.0, 90),
        ]
        if settle_on():
            schedule += [(22, 0.9, 12.0, 8), (22, 1.3, 10.0, 18)]
        schedule += [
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

    # A 2 mm, four-branch beam explores different prefixes than either
    # six-branch pass. The early relocation schedule has already included it.
    extra_beam = (
        (ranked or os.environ.get("SEAMNEST_EXTRA_BEAM") == "1")
        and quality in ("auto", "deep")
        and not pins
        and len(p.ps) > 1
    )
    if extra_beam and not early_relocation:
        extra_index = len(schedule)
        schedule.append((21, 2.0, 4.0, 4))
    if ranked:
        schedule += repairs

    mixed_index = len(schedule) if mixed else -1
    if mixed:
        # Give complementary columns a chance before the long repair passes.
        # Keep the incumbent if no two profiles qualify or time runs out.
        schedule.append((MIXED, 2.5, 20.0, 2))

    # Research only. Move one fine column trial ahead of the four slower
    # relocation passes. Keep its time cap and the phase count unchanged.
    early = os.getenv("SEAMNEST_EARLY_COLUMNS") if mixed and budget >= FULL else None
    if extended:
        # Use both contact topologies. A successful pass raises the next
        # target. Keep the previous solution if either search runs out of time.
        schedule += [(RELOCATE, 2.4, 14.0, 1), (RELOCATE, 2.4, 14.0, 3)]
        if early in ("base", "angles"):
            schedule.append(ROW_PASS if early == "angles" else (COLUMNS, 2.2, 12.0, 2))
        if budget >= 60:
            steps = RELOCATION_STEPS if budget >= 90 else RELOCATION_STEPS[:2]
            schedule.extend((RELOCATE, step, 12.0, 2) for step in steps)

    if columns:
        schedule.extend(
            (COLUMNS, step, 12.0, variant)
            for step, variant in COLUMN_PASSES
            if not (early in ("base", "angles") and (step, variant) == (2.2, 2))
        )

    # The contest schedule keeps the same first 90 s, even on slow machines. The last
    # pass only needs the number of complete sets, never their coordinates.
    ordered_index = len(schedule)
    retry_column_target = None
    retry_index = -1
    if mixed and budget >= FULL:
        schedule.append(ORDER_PASS)
        if adaptive:
            schedule.append(ALNS_PASS)
        if os.getenv("SEAMNEST_SPAN") == "1":
            schedule.append(SPAN_PASS)
            # Only retry the original geometry if it ran out of its own
            # 12 s slice. A completed deterministic miss cannot improve.
            retry_index = len(schedule)
            schedule.append((COLUMNS, 2.5, 20.0, 2))
        # ALNS uses only spare time, after the whole existing portfolio.
        # A failed repair must never displace the verified incumbent.
        if alns and not adaptive:
            schedule.append(ALNS_PASS)
    tail = len(schedule)
    if adaptive:
        # Reserve slots for the largest portfolio. Rank the upcoming trials
        # again when the previous pass has raised the target by one kit.
        schedule.extend(extra_passes(p, 0))
    attempted = set()
    count = workers() if adaptive and not pins and gap == 1 else 0
    race = LaneRace(p, gap, count, encode, decode, BIN) if count else None

    def poll():
        """Accept a finished lane search and keep the workers on the next kit."""
        if not race or best is None or time.monotonic() - start < 4:
            return False
        gained = False
        while race.ready():
            found = race.take()
            if found and len(found[0]) > len(best):
                accept(*found, 40, "Ghép làn theo khổ")
                gained = True
        # A better incumbent makes the current target obsolete.
        if bestn < upper and (race.target != bestn + 1 or not race.active()):
            race.start(bestn + 1, remaining() - 0.7)
        return gained

    try:
        # Repetition with the same seed and target would give the same layout.
        for idx in range(len(schedule)):
            if cancel() or remaining() < 0.18 or (bestn >= upper and best is not None):
                break
            # Late passes rarely add a kit. Once the lane searches are running, hand
            # this core to one more of them.
            if race and race.active() and time.monotonic() - start > HANDOVER:
                break
            reserve = ORDER_PASS[2] if idx < ordered_index < len(schedule) else 0
            if reserve and remaining() - reserve < 0.18:
                continue
            # At lower densities, protect the time of the original repair passes.
            # Move this single trial to the end, retaining the same phase count.
            if idx == mixed_index and (bestn + 1) * p.area < 0.88 * p.sheet:
                schedule.insert(ordered_index - 1, schedule.pop(idx))
            if adaptive and idx >= tail:
                if not best or remaining() < 0.65:
                    break
                options = extra_passes(p, bestn + 1)
                trial_spec = next(
                    (x for x in options if (bestn, x) not in attempted), None
                )
                if trial_spec is None:
                    break
                attempted.add((bestn, trial_spec))
                schedule[idx] = trial_spec
            mode, step, sec, rounds = schedule[idx]
            if adaptive and idx == ordered_index:
                # Keep a final ALNS slice even when the column search is slow.
                sec = min(sec, max(0.5, remaining() - 10.2))
            if idx == retry_index and (
                retry_column_target != bestn + 1 or remaining() < 13.0
            ):
                continue
            first_columns = (mode, step, rounds) == (
                COLUMNS,
                2.5,
                2,
            ) and idx < ordered_index
            extra = idx == extra_index
            if (
                mode in (23, RANKED, RELOCATE, COLUMNS, MIXED, ALNS, WEAVE, CONTACT)
                or extra
            ) and (not best or remaining() - reserve < 0.50):
                continue
            if mode == WEAVE:
                label = "Chia nhóm và xếp cụm lặp"
            elif mode == CONTACT:
                label = "Chọn góc theo đường biên"
            elif mode == ALNS:
                label = "Xếp lại từng nhóm rập"
            elif mode == MIXED:
                label = "Tìm thứ tự cột" if rounds == 5 else "Xếp xen kẽ hai loại mảnh"
            elif mode == COLUMNS and rounds == 21:
                label = "Chọn góc theo khổ vải"
            elif mode == COLUMNS and rounds == 12:
                label = "Ưu tiên mảnh chiếm khung lớn"
            elif idx == retry_index:
                label = "Thử lại cột bị ngắt"
            elif mode == COLUMNS:
                label = "Xếp cột nghiêng" if rounds == 4 else "Xếp lệch cột"
            elif mode == RELOCATE:
                label = "Dời mảnh và xếp lại"
            elif mode == RANKED:
                label = "Chọn sơ đồ để nén"
            else:
                label = MODES[mode]
            if mode == RELOCATE and (extended or sprint) and rounds != 2:
                label += " · " + (
                    ("lượt 1" if rounds == 1 else "lượt 2")
                    if extended
                    else ("biên hẹp" if rounds == 1 else "biên rộng")
                )
            elif any(i == mode for i, *_ in schedule[:idx]):
                label += f" · {step:g} mm".replace(".", ",")
            # The three learned starts run independently at training resolution.
            refine = mode == 7 or (mode >= 11 and rounds > 0)
            phase = dict(mode=mode, title=label, index=idx, total=len(schedule))
            if adaptive and idx >= tail:
                phase["adaptive"] = True
            if mode in (RELOCATE, COLUMNS, MIXED, ALNS, WEAVE, CONTACT):
                phase["strip_mm"] = step
            if idx == ordered_index:
                phase["ordered"] = True
            if extra:
                phase["extra"] = True
            emit("phase", phase)
            poll()
            try:
                plan, meta = trial(
                    p,
                    mode,
                    seconds=max(0.08, min(sec, remaining() - reserve - 0.15)),
                    gap=gap,
                    step=step,
                    pins=pins,
                    rounds=rounds,
                    warm=best if mode == 7 and best else (),
                    target=bestn + 1 if mode >= 11 and refine and best else 0,
                    cancel=(lambda: cancel() or race.won()) if race else cancel,
                )
            except subprocess.TimeoutExpired:
                if first_columns:
                    retry_column_target = bestn + 1
                emit("skip", dict(title=label, reason="Hết thời gian của lượt thử."))
                continue
            if cancel():
                break
            if poll() and plan is None:
                continue
            if plan is None or (not plan and meta["aborted"]):
                if first_columns:
                    retry_column_target = bestn + 1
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
        # The schedule usually ends early. Let the lane searches use the rest.
        if race:
            race.widen(remaining() - 0.7)
        while race and best is not None and bestn < upper and remaining() > 0.3:
            poll()
            if cancel() or not race.active():
                break
            time.sleep(0.05)
    finally:
        if race:
            race.stop()
    return finish()

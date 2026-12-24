"""One origin for the UI and the native solver. Hosted sessions have isolated jobs."""

import csv
import gzip
import hashlib
import json
import logging
import os
import re
import secrets
import shutil
import threading
import time
import uuid
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import asynccontextmanager
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, StrictInt

from . import tickets
from .core import FULL, LIMIT, MODES, adaptive_enabled, solve
from .geometry import (
    ROOT,
    TRAIN,
    Problem,
    check,
    read_placements,
    require,
    submission_items,
)
from .predict import recommend


@dataclass
class Task:
    stop: threading.Event
    future: Future


@asynccontextmanager
async def lifespan(app):
    try:
        yield
    finally:
        with mutex:
            for task in live.values():
                task.stop.set()


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=1500)
app.include_router(tickets.router)
HISTORY = Path(os.environ.get("SEAMNEST_HISTORY", ROOT / ".cache" / "history"))
HISTORY.mkdir(exist_ok=True, parents=True)
HOSTED = os.environ.get("SEAMNEST_WEB") == "1"
MOBILE = ROOT / "mobile/dist"
COOKIE = "__Host-seamnest"
MAX_WEB_BYTES = 48 * 1024 * 1024
pool = ThreadPoolExecutor(max_workers=2 if HOSTED else 1)
mutex = threading.RLock()
live: dict[tuple[Path, str], Task] = {}
files = {f.stem: f for f in sorted(TRAIN.glob("set_*.json"))}


@app.middleware("http")
async def guard(req: Request, call_next):
    path = req.url.path
    issue = False
    req.state.home = HISTORY
    if HOSTED:
        token = req.cookies.get(COOKIE, "")
        if not re.fullmatch(r"[0-9a-f]{64}", token):
            token = secrets.token_hex(32)
            issue = path in ("/", "/index.html", "/api/info")
            if path.startswith("/api/jobs"):
                return JSONResponse(
                    {"detail": "Mở lại trang để bắt đầu phiên mới."}, 401
                )
        # Cookies are opaque capabilities. Never use a client-supplied path.
        req.state.home = HISTORY / "web" / hashlib.sha256(token.encode()).hexdigest()
    if path.startswith("/api/") and req.method in {"POST", "DELETE"}:
        origin = req.headers.get("origin", "")
        if HOSTED:
            allowed = origin == "https://" + req.headers.get("host", "")
        else:
            allowed = re.fullmatch(
                r"https?://(localhost|127[.]0[.]0[.]1)(:[0-9]+)?", origin
            )
        if origin and not allowed:
            return JSONResponse({"detail": "Nguồn yêu cầu không hợp lệ."}, 403)
        if req.method == "POST":
            if (
                req.headers.get("content-type", "").split(";")[0].strip().lower()
                != "application/json"
            ):
                return JSONResponse({"detail": "Cần gửi nội dung JSON."}, 415)
            size = req.headers.get("content-length", "")
            if not re.fullmatch(r"[0-9]{1,12}", size):
                return JSONResponse({"detail": "Thiếu kích thước tệp."}, 411)
            if int(size) > MAX_WEB_BYTES:
                return JSONResponse({"detail": "Tệp vượt quá 48 MB."}, 413)
    resp = await call_next(req)
    if issue:
        resp.set_cookie(COOKIE, token, secure=True, httponly=True, samesite="lax")
    if path.startswith("/api/") or path in (
        "/",
        "/index.html",
        "/mobile/",
        "/mobile/index.html",
    ):
        resp.headers["Cache-Control"] = "no-store"
    if HOSTED:
        resp.headers["X-Robots-Tag"] = "noindex, nofollow"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


@app.exception_handler(ValueError)
def invalid(request, ex):
    return JSONResponse({"detail": str(ex)}, status_code=422)


class Run(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=200)
    data: dict
    seconds: float = Field(ge=1, le=LIMIT, default=15)
    gap: float = Field(ge=1, le=20, default=1)
    quality: Literal["quick", "auto", "deep", "viewer"] = "auto"
    locks: list[StrictInt] = Field(default_factory=list, max_length=28000)
    previous: str | None = None
    variant: int = Field(default=0, ge=0)


class Verify(BaseModel):
    data: dict
    output: dict | str
    gap: float = Field(ge=1, le=20, default=1)


def folder(home, key):
    if not re.fullmatch("[a-f0-9]{32}", key):
        raise HTTPException(404, "Không tìm thấy lượt chạy.")
    return home / key


def meta(home, key):
    # Read the file and live registry in one snapshot. compute() publishes
    # the final status and removes the live entry under this same RLock.
    with mutex:
        f = folder(home, key) / "run.json"
        if not f.exists():
            raise HTTPException(404, "Không tìm thấy lượt chạy.")
        info = json.loads(f.read_text())
        if info["status"] == "running" and (home, key) not in live:
            info["status"] = "interrupted"
        return info


def write(home, info):
    f = folder(home, info["id"]) / "run.tmp"
    f.write_text(json.dumps(info, ensure_ascii=False, allow_nan=False))
    f.replace(f.with_suffix(".json"))


def payload(home, info, v):
    if v < 0 or v >= len(info["results"]):
        raise HTTPException(404, "Chưa có phương án.")
    return gzip.decompress((folder(home, info["id"]) / f"{v}.json.gz").read_bytes())


def compute(home, info, p, base, pins, stop):
    start = time.monotonic()
    key = info["id"]

    def emit(kind, detail, plan=None):
        if kind == "start":
            info.update(detail)
        if kind == "phase":
            info["phase"] = detail
        if kind == "skip":
            info["skipped"].append(detail)
        if kind == "result":
            require(
                id_bytes * detail["n"] <= MAX_WEB_BYTES,
                "Mã mảnh trong kết quả vượt 48 MB. Hãy xuất bằng bộ giải ngoại tuyến.",
            )
            i = len(info["results"])
            blob = json.dumps(
                {"placements": plan},
                ensure_ascii=False,
                separators=(",", ":"),
                allow_nan=False,
            ).encode()
            (folder(home, key) / f"{i}.json.gz").write_bytes(
                gzip.compress(blob, compresslevel=1)
            )
            info["results"].append(detail)
            if detail["improved"]:
                info["best"] = i
        info["elapsed"] = round(time.monotonic() - start, 3)
        write(home, info)

    try:
        if stop.is_set():
            info["status"] = "stopped"
            return
        # One long identifier may appear thousands of times in an exported plan.
        # Avoid allocating a result whose identifiers alone exceed the web budget.
        id_bytes = sum(
            len(json.dumps(name, ensure_ascii=False).encode()) * count
            for name, count in p.counts.items()
        )
        solve(
            p,
            info["seconds"],
            info["quality"],
            info["gap"],
            pins,
            base,
            emit,
            stop.is_set,
        )
        info["status"] = "stopped" if stop.is_set() else "done"
    except Exception as ex:
        logging.exception("Solver error")
        info.update(
            status="failed",
            error=str(ex)
            if isinstance(ex, ValueError)
            else "Lỗi xử lý. Kiểm tra nhật ký máy chủ.",
        )
    finally:
        with mutex:
            info["elapsed"] = round(time.monotonic() - start, 3)
            write(home, info)
            live.pop((home, key), None)


@app.get("/api/health")
def health():
    from .core import BIN, RANKER

    ready = os.access(BIN, os.X_OK) and (ROOT / "dist/index.html").is_file()
    if HOSTED:
        ready = (
            ready
            and len(files) == 1000
            and RANKER.is_file()
            and (ROOT / "models/policy.json").is_file()
        )
    return JSONResponse({"ready": ready, "samples": len(files)}, 200 if ready else 503)


def contest_enabled():
    return os.getenv("SEAMNEST_MIXED") == "1" or os.getenv("SEAMNEST_ALNS") == "1"


@lru_cache
def contest_summary(alns=False, adaptive=False, grid_retry=False):
    # The UI shows a measured aggregate. Never pass benchmark data to solve().
    filename = "alns-110.csv" if alns else "mixed-110.csv"
    if adaptive:
        filename = "grid-110.csv" if grid_retry else "adaptive-110.csv"
    path = ROOT / "models/benchmarks" / filename
    if not path.is_file():
        return None
    with path.open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        return None
    waste = sum(float(row["WA"]) for row in rows) / 1e6
    return {
        "count": len(rows),
        "sets": sum(int(row["n"]) for row in rows),
        "meanUtil": 100 * (1 - waste / (len(rows) * 9)),
        "waste": waste,
    }


@app.get("/api/info")
def about(request: Request, startup: bool = False):
    sprint = os.getenv("SEAMNEST_SPRINT") == "1"
    report = (
        ROOT
        / "models/benchmarks"
        / ("balanced-15.json" if sprint else "evaluation.json")
    )
    info = {
        "sprint": sprint,
        "name": "SeamNest",
        "hosted": HOSTED,
        "mobile": (MOBILE / "index.html").is_file(),
        "mixed": contest_enabled(),
        "contest": contest_summary(
            os.getenv("SEAMNEST_ALNS") == "1",
            adaptive_enabled(),
            os.getenv("SEAMNEST_GRID_RETRY") == "1",
        ),
        "modes": MODES,
        "samples": list(files),
        "evaluation": json.loads(report.read_text()) if report.is_file() else None,
        "training": json.loads((ROOT / "models/benchmarks/metrics.json").read_text())
        if (ROOT / "models/benchmarks/metrics.json").exists()
        else None,
    }
    if startup:
        # One request establishes the cookie and loads the first screen.
        rows = history(request)
        info["recent"] = rows
        if files and not rows:
            info["example"] = sample(next(iter(files)))
    return info


@app.get("/api/sample/{name}")
def sample(name: str):
    if name not in files:
        raise HTTPException(404, "Không tìm thấy mẫu.")
    return json.loads(files[name].read_text())


@app.post("/api/inspect")
def inspect(data: dict):
    p = Problem(data)
    return dict(
        areas=p.areas,
        area=p.area,
        m=p.m,
        bound=p.bound(1),
        choice=recommend(p, 1, [], False),
    )


@app.post("/api/check")
def verify(req: Verify):
    # Uploaded files arrive as text so duplicate keys survive the browser.
    try:
        items = (
            read_placements(req.output)
            if isinstance(req.output, str)
            else submission_items(req.output)
        )
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"JSON không hợp lệ ở dòng {exc.lineno}, cột {exc.colno}."
        ) from exc
    return check(Problem(req.data), items, req.gap)


def trim_sessions(home):
    # Only ephemeral hosted workspaces, never the local history. Called under mutex.
    runs = sorted(
        home.parent.glob("*/*/run.json"), key=lambda f: f.stat().st_mtime, reverse=True
    )
    mine = 0
    for index, path in enumerate(runs):
        owner, key = path.parent.parent, path.parent.name
        mine += int(owner == home)
        if (owner, key) in live:
            continue
        if index >= 63 or (owner == home and mine >= 12):
            shutil.rmtree(folder(owner, key))


@app.post("/api/jobs", status_code=202)
def create(req: Run, request: Request):
    home = request.state.home
    p = Problem(req.data)
    pins = []
    base = None
    if req.locks:
        require(req.quality != "viewer", "Mở khóa các mảnh trước khi chạy Demo IU.")
        require(req.previous is not None, "Thiếu sơ đồ nguồn.")
        previous = meta(home, req.previous)
        require(
            previous["data"] == req.data,
            "Sơ đồ đã chọn dùng mẫu cắt khác.",
        )
        base = json.loads(payload(home, previous, req.variant))["placements"]
        require(
            len(set(req.locks)) == len(req.locks)
            and all(0 <= i < len(base) for i in req.locks),
            "Chỉ số mảnh khóa không hợp lệ.",
        )
        pins = [base[i] for i in req.locks]
        require(
            check(p, pins, req.gap, True)["valid"], "Các mảnh khóa vi phạm khe đã chọn."
        )
        if not check(p, base, req.gap)["valid"]:
            base = None
    with mutex:
        if any(user == home for user, _ in live):
            raise HTTPException(
                409, "Đang tối ưu một sơ đồ khác. Hãy chờ hoặc dừng lượt hiện tại."
            )
        if HOSTED:
            if len(live) >= 8:
                raise HTTPException(
                    429, "Hàng chờ đã đầy. Vui lòng thử lại sau ít phút."
                )
            trim_sessions(home)
        key = uuid.uuid4().hex
        folder(home, key).mkdir(parents=True)
        info = dict(
            id=key,
            name=req.name,
            data=req.data,
            quality=req.quality,
            seconds=req.seconds,
            gap=req.gap,
            contest=(
                contest_enabled()
                and req.quality == "auto"
                and req.seconds >= FULL
                and req.gap == 1
            ),
            created=time.time(),
            elapsed=0,
            status="running",
            best=-1,
            results=[],
            skipped=[],
            lockCount=len(pins),
            phase={
                "title": "Đang chờ đến lượt" if len(live) >= 2 else "Đọc hình học",
                "index": 0,
                "total": 1,
            },
            area=p.area,
            m=p.m,
            bound=p.bound(req.gap),
            choice=recommend(p, req.gap, pins, False),
        )
        write(home, info)
        event = threading.Event()
        future = pool.submit(compute, home, info, p, base, pins, event)
        live[home, key] = Task(event, future)
        return {"id": key}


@app.get("/api/jobs")
def history(request: Request):
    home = request.state.home
    entries = []
    with mutex:
        for path in home.glob("*/run.json"):
            info = meta(home, path.parent.name)
            entries.append(
                {
                    k: info[k]
                    for k in [
                        "id",
                        "created",
                        "name",
                        "status",
                        "quality",
                        "seconds",
                        "gap",
                        "elapsed",
                        "lockCount",
                    ]
                }
                | {
                    "contest": info.get("contest", False),
                    "result": info["results"][info["best"]]
                    if info["best"] >= 0
                    else None,
                }
            )
    return sorted(entries, key=lambda it: it["created"], reverse=True)


@app.get("/api/jobs/{key}")
def one(key: str, request: Request):
    home = request.state.home
    return meta(home, key)


@app.post("/api/jobs/{key}/stop")
def stop(key: str, request: Request):
    home = request.state.home
    with mutex:
        if task := live.get((home, key)):
            task.stop.set()
            # A waiting job has no worker yet to acknowledge the stop signal.
            if task.future.cancel():
                info = meta(home, key)
                info["status"] = "stopped"
                write(home, info)
                del live[home, key]
    return {"status": meta(home, key)["status"]}


@app.delete("/api/jobs/{key}")
def delete(key: str, request: Request):
    home = request.state.home
    with mutex:
        if (home, key) in live:
            raise HTTPException(409, "Dừng lượt chạy trước khi xóa.")
        meta(home, key)
        shutil.rmtree(folder(home, key))
    return {"deleted": True}


@app.get("/api/jobs/{key}/result/{i}")
def result(key: str, i: int, request: Request):
    home = request.state.home
    with mutex:
        info = meta(home, key)
        blob = payload(home, info, i)
    prefix = "seamnest-demo-iu" if info["quality"] == "viewer" else "seamnest"
    return Response(
        blob,
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="{prefix}-{key[:8]}-{i}.json"'
        },
    )


@app.post("/api/jobs/{key}/ticket/{i}", status_code=201)
def create_ticket(key: str, i: int, request: Request):
    home = request.state.home
    with mutex:
        info = meta(home, key)
        if info["status"] not in ("done", "stopped"):
            raise HTTPException(409, "Chờ xếp xong hoặc dừng trước khi giao phiếu.")
        output = json.loads(payload(home, info, i))
    # Recheck the exact stored variant, including the original circle radii.
    report = check(Problem(info["data"]), output["placements"], info["gap"])
    require(report["valid"] and report["n"] > 0, "Sơ đồ chưa có bộ hợp lệ.")
    return tickets.issue(
        home, info, output, report, method=info["results"][i].get("title")
    )


if (MOBILE / "index.html").is_file():

    @app.get("/mobile/scan")
    @app.get("/mobile/work")
    @app.get("/mobile/board")
    def mobile_route():
        from fastapi.responses import FileResponse

        return FileResponse(
            MOBILE / "index.html", headers={"Cache-Control": "no-store"}
        )

    app.mount("/mobile", StaticFiles(directory=MOBILE, html=True), name="mobile")

if (ROOT / "dist").is_dir():
    app.mount("/", StaticFiles(directory=ROOT / "dist", html=True), name="ui")

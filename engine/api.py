"""Loopback-only workstation. Native work runs outside the HTTP event loop."""

import gzip
import json
import logging
import os
import re
import shutil
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, StrictInt

from .core import MODES, solve
from .geometry import ROOT, TRAIN, Problem, check, require
from .predict import recommend


@asynccontextmanager
async def lifespan(app):
    try:
        yield
    finally:
        with mutex:
            for event in live.values():
                event.set()


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=1500)
HISTORY = Path(os.environ.get("SEAMNEST_HISTORY", ROOT / ".cache" / "history"))
HISTORY.mkdir(exist_ok=True, parents=True)
pool = ThreadPoolExecutor(max_workers=1)
mutex = threading.RLock()
live = {}
files = {f.stem: f for f in sorted(TRAIN.glob("set_*.json"))}


@app.middleware("http")
async def guard(req: Request, call_next):
    if req.url.path.startswith("/api/"):
        if req.method in {"POST", "DELETE"}:
            origin = req.headers.get("origin", "")
            if origin and not re.fullmatch(
                r"https?://(localhost|127\.0\.0\.1)(:\d+)?", origin
            ):
                return JSONResponse({"detail": "Nguồn yêu cầu không hợp lệ."}, 403)
            if req.method == "POST" and "application/json" not in req.headers.get(
                "content-type", ""
            ):
                return JSONResponse({"detail": "Cần gửi nội dung JSON."}, 415)
            if int(req.headers.get("content-length", 0)) > 48 * 1024 * 1024:
                return JSONResponse({"detail": "Tệp vượt quá 48 MB."}, 413)
    resp = await call_next(req)
    if req.url.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


@app.exception_handler(ValueError)
def invalid(request, ex):
    return JSONResponse({"detail": str(ex)}, status_code=422)


class Run(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=200)
    data: dict
    seconds: float = Field(ge=1, le=110, default=15)
    gap: float = Field(ge=1, le=20, default=1)
    quality: Literal["quick", "auto", "deep", "viewer"] = "auto"
    locks: list[StrictInt] = Field(default_factory=list, max_length=28000)
    previous: str | None = None
    variant: int = Field(default=0, ge=0)


class Verify(BaseModel):
    data: dict
    output: dict
    gap: float = Field(ge=1, le=20, default=1)


def folder(key):
    if not re.fullmatch("[a-f0-9]{32}", key):
        raise HTTPException(404, "Không tìm thấy lượt chạy.")
    return HISTORY / key


def meta(key):
    f = folder(key) / "run.json"
    if not f.exists():
        raise HTTPException(404, "Không tìm thấy lượt chạy.")
    info = json.loads(f.read_text())
    if info["status"] == "running" and key not in live:
        info["status"] = "interrupted"
    return info


def write(info):
    f = folder(info["id"]) / "run.tmp"
    f.write_text(json.dumps(info, ensure_ascii=False, allow_nan=False))
    f.replace(f.with_suffix(".json"))


def payload(key, v):
    if v < 0 or v >= len(meta(key)["results"]):
        raise HTTPException(404, "Chưa có phương án.")
    return gzip.decompress((folder(key) / f"{v}.json.gz").read_bytes())


def compute(info, p, base, pins, stop):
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
            i = len(info["results"])
            blob = json.dumps(
                {"placements": plan},
                ensure_ascii=False,
                separators=(",", ":"),
                allow_nan=False,
            ).encode()
            (folder(key) / f"{i}.json.gz").write_bytes(
                gzip.compress(blob, compresslevel=1)
            )
            info["results"].append(detail)
            if detail["improved"]:
                info["best"] = i
        info["elapsed"] = round(time.monotonic() - start, 3)
        write(info)

    try:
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
            write(info)
            live.pop(key, None)


@app.get("/api/info")
def about():
    return {
        "name": "SeamNest",
        "modes": MODES,
        "samples": list(files),
        "evaluation": json.loads(
            (ROOT / "models/benchmarks/evaluation.json").read_text()
        )
        if (ROOT / "models/benchmarks/evaluation.json").exists()
        else None,
        "training": json.loads((ROOT / "models/benchmarks/metrics.json").read_text())
        if (ROOT / "models/benchmarks/metrics.json").exists()
        else None,
    }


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
    return check(Problem(req.data), req.output.get("placements"), req.gap)


@app.post("/api/jobs", status_code=202)
def create(req: Run):
    p = Problem(req.data)
    pins = []
    base = None
    if req.locks:
        require(req.quality != "viewer", "Mở khóa các mảnh trước khi chạy Demo IU.")
        require(req.previous is not None, "Thiếu sơ đồ nguồn.")
        require(
            meta(req.previous)["data"] == req.data, "Sơ đồ đã chọn dùng mẫu cắt khác."
        )
        base = json.loads(payload(req.previous, req.variant))["placements"]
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
        if live:
            raise HTTPException(
                409, "Đang tối ưu một sơ đồ khác. Hãy chờ hoặc dừng lượt hiện tại."
            )
        key = uuid.uuid4().hex
        folder(key).mkdir()
        info = dict(
            id=key,
            name=req.name,
            data=req.data,
            quality=req.quality,
            seconds=req.seconds,
            gap=req.gap,
            created=time.time(),
            elapsed=0,
            status="running",
            best=-1,
            results=[],
            skipped=[],
            lockCount=len(pins),
            phase={"title": "Đọc hình học", "index": 0, "total": 1},
            area=p.area,
            m=p.m,
            bound=p.bound(req.gap),
            choice=recommend(p, req.gap, pins, False),
        )
        write(info)
        live[key] = threading.Event()
        pool.submit(compute, info, p, base, pins, live[key])
        return {"id": key}


@app.get("/api/jobs")
def history():
    entries = []
    with mutex:
        for path in HISTORY.glob("*/run.json"):
            info = meta(path.parent.name)
            entries.append(
                {
                    k: info[k]
                    for k in [
                        "id",
                        "created",
                        "name",
                        "status",
                        "quality",
                        "gap",
                        "elapsed",
                        "lockCount",
                    ]
                }
                | {
                    "result": info["results"][info["best"]]
                    if info["best"] >= 0
                    else None
                }
            )
    return sorted(entries, key=lambda it: it["created"], reverse=True)


@app.get("/api/jobs/{key}")
def one(key: str):
    return meta(key)


@app.post("/api/jobs/{key}/stop")
def stop(key: str):
    with mutex:
        if key in live:
            live[key].set()
    return {"status": meta(key)["status"]}


@app.delete("/api/jobs/{key}")
def delete(key: str):
    with mutex:
        if key in live:
            raise HTTPException(409, "Dừng lượt chạy trước khi xóa.")
        meta(key)
        shutil.rmtree(folder(key))
    return {"deleted": True}


@app.get("/api/jobs/{key}/result/{i}")
def result(key: str, i: int):
    return Response(
        payload(key, i),
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="seamnest-{key[:8]}-{i}.json"'
        },
    )


if (ROOT / "dist").is_dir():
    app.mount("/", StaticFiles(directory=ROOT / "dist", html=True), name="ui")

"""Share one verified layout, never a browser's jobs or solver credentials."""

import gzip
import hashlib
import json
import os
import re
import secrets
import threading
import time
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StrictInt

from .geometry import ROOT

router = APIRouter()
store = Path(os.getenv("SEAMNEST_TICKETS", ROOT / ".cache" / "tickets"))
lock = threading.RLock()
TTL = 86400


# One writer process per store (including on Modal). Tests override the path.
def commit():
    """Local renames are atomic. The deployment also commits its mounted volume."""


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def key_for(req: Request):
    auth = req.headers.get("Authorization", "")
    if not re.fullmatch("Bearer [0-9a-f]{48}", auth):
        raise HTTPException(401, "Cần mã trên phiếu cắt.")
    return store / digest(auth[7:])


def atomic(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


def save(folder, state):
    atomic(folder / "status.json", json.dumps(state, allow_nan=False).encode())
    commit()


def remove(folder):
    for name in ("status.json", "plan.gz", "status.tmp", "plan.tmp"):
        (folder / name).unlink(missing_ok=True)
    folder.rmdir()


def load(folder):
    path = folder / "status.json"
    if path.exists():
        state = json.loads(path.read_bytes())
        if state["expires"] > time.time():
            return state
        remove(folder)
        commit()
    raise HTTPException(410, "Phiếu đã hết hạn hoặc bị thu hồi. Hãy quét mã mới.")


def visible(state):
    return {k: v for k, v in state.items() if k not in ("owner", "ids", "piece_count")}


def issue(home, info, result, report, *, method=None):
    token = secrets.token_hex(24)
    now = int(time.time())
    owner = digest(str(home))
    ids = sorted({p["set_id"] for p in result["placements"]})
    state = dict(
        owner=owner,
        ids=ids,
        piece_count=len(result["placements"]),
        issueAt=None,
        name=info["name"],
        created=now,
        expires=now + TTL,
        L=info["data"]["L"],
        W=info["data"]["W"],
        n=report["n"],
        util=report["util"],
        minGap=report["minGap"],
        gap=info["gap"],
        revision=0,
        completed=[],
        issue="",
    )
    # This is the selected result, which may differ from the job's best.
    # Keep the label outside the contest JSON and the editable progress.
    if method:
        state["method"] = method
    geometry = gzip.compress(
        json.dumps(
            dict(
                placements=result["placements"],
                radii={
                    p["id"]: p["radius"]
                    for p in info["data"]["pieces"]
                    if "radius" in p
                },
            ),
            allow_nan=False,
            separators=(",", ":"),
        ).encode(),
        compresslevel=1,
    )
    if len(geometry) > 6 * 1024 * 1024:
        raise HTTPException(413, "Sơ đồ quá lớn để chuyển sang điện thoại.")
    with lock:
        store.mkdir(exist_ok=True, parents=True)
        total = mine = 0
        for path in store.glob("*/status.json"):
            old = json.loads(path.read_bytes())
            if old["expires"] <= now:
                remove(path.parent)
                continue
            total += 1
            mine += int(old["owner"] == owner)
        if mine >= 15 or total >= 256:
            raise HTTPException(
                429, "Đã đủ phiếu đang hoạt động. Hãy thu hồi phiếu cũ."
            )
        folder = store / digest(token)
        folder.mkdir()
        try:
            atomic(folder / "plan.gz", geometry)
            save(folder, state)
        except Exception:
            remove(folder)
            raise
    return dict(token=token, **visible(state))


@router.get("/api/ticket")
def read_ticket(request: Request, plan: bool = False):
    folder = key_for(request)
    with lock:
        result = visible(load(folder))
        if plan:
            result.update(
                json.loads(gzip.decompress((folder / "plan.gz").read_bytes()))
            )
    return result


class Progress(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: StrictInt = Field(ge=0)
    completed: list[StrictInt] = Field(max_length=28000)
    issue: str = Field(max_length=300)
    issueAt: StrictInt | None = Field(default=None, ge=0)


@router.post("/api/ticket")
def progress(request: Request, change: Progress):
    folder = key_for(request)
    with lock:
        state = load(folder)
        values = sorted(set(change.completed))
        if len(values) != len(change.completed) or not set(values).issubset(
            state["ids"]
        ):
            raise HTTPException(422, "Danh sách bộ không khớp phiếu cắt.")
        note = change.issue.strip()
        # The snapshot order is immutable. A position disambiguates multiple
        # copies of the same piece in the same set, even after a job is pruned.
        at = change.issueAt
        if at is not None:
            count = state.get("piece_count")
            if count is None:  # Tickets created before linked reports.
                count = len(
                    json.loads(gzip.decompress((folder / "plan.gz").read_bytes()))[
                        "placements"
                    ]
                )
                state["piece_count"] = count
            if not note or at >= count:
                raise HTTPException(422, "Vị trí mảnh không khớp báo lỗi.")
        elif "issueAt" not in change.model_fields_set and note == state["issue"]:
            at = state.get("issueAt")
        if (
            state["completed"] == values
            and state["issue"] == note
            and state.get("issueAt") == at
        ):
            # Retry after a lost response must not count a set twice.
            return visible(state)
        if change.revision != state["revision"]:
            raise HTTPException(
                409, "Tiến độ đã đổi trên thiết bị khác. Hãy tải lại phiếu."
            )
        state.update(
            completed=values, issue=note, issueAt=at, revision=state["revision"] + 1
        )
        save(folder, state)
        return visible(state)


@router.delete("/api/ticket")
def revoke(request: Request):
    folder = key_for(request)
    with lock:
        state = load(folder)
        if state["owner"] != digest(str(request.state.home)):
            raise HTTPException(403, "Chỉ trình duyệt tạo phiếu mới có thể thu hồi.")
        remove(folder)
        commit()
    return {"revoked": True}

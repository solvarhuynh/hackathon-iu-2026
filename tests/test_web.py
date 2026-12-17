"""The public app must never use another browser's saved geometry or controls."""

import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from engine import api


@pytest.fixture
def hosted(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "HISTORY", tmp_path)
    monkeypatch.setattr(api, "HOSTED", True)
    monkeypatch.setenv("SEAMNEST_MIXED", "1")
    with (
        ThreadPoolExecutor(max_workers=1) as pool,
        TestClient(api.app, base_url="https://web.test") as owner,
        TestClient(api.app, base_url="https://web.test") as guest,
    ):
        monkeypatch.setattr(api, "pool", pool)
        yield owner, guest


def configure(client):
    client.headers["origin"] = "https://web.test"
    response = client.get("/api/info?startup=true")
    assert response.status_code == 200
    assert all(
        v in response.headers["set-cookie"].lower()
        for v in ["secure", "httponly", "samesite=lax"]
    )
    info = response.json()
    assert info["hosted"] and info["mixed"]
    assert info["recent"] == []
    assert info["example"] == client.get("/api/sample/" + info["samples"][0]).json()
    assert info["contest"]["count"] == 200
    assert info["contest"]["sets"] == 3859
    assert info["contest"]["meanUtil"] == pytest.approx(83.4546, abs=0.0001)
    return {
        "data": {
            "L": 180,
            "W": 80,
            "pieces": [{"id": "round", "radius": 16, "quantity": 2}],
        },
        "name": "mau.json",
        "seconds": 2,
        "quality": "quick",
    }


def test_hosted_access(hosted):
    a, b = hosted
    assert a.get("/api/jobs").status_code == 401
    run = configure(a)
    configure(b)
    assert a.cookies[api.COOKIE] != b.cookies[api.COOKIE]
    assert (
        a.post(
            "/api/jobs", json=run, headers={"Origin": "https://other.test"}
        ).status_code
        == 403
    )
    assert a.post("/api/jobs", content="x").status_code == 415
    assert (
        a.post(
            "/api/jobs", json=run, headers={"content-length": str(49 * 1024 * 1024)}
        ).status_code
        == 413
    )
    assert not a.get("/api/jobs").json()
    created = a.post("/api/jobs", json=run)
    assert created.status_code == 202
    key = created.json()["id"]
    url = "/api/jobs/" + key
    for _ in range(100):
        job = a.get(url).json()
        if job["status"] != "running":
            break
        time.sleep(0.05)
    assert job["status"] == "done" and job["best"] >= 0
    start = a.get("/api/info?startup=true").json()
    assert "example" not in start and start["recent"][0]["id"] == key
    assert not start["recent"][0]["contest"]
    assert b.get("/api/info?startup=true").json()["recent"] == []
    output = url + "/result/" + str(job["best"])
    assert not b.get("/api/jobs").json()
    assert b.get(url).status_code == 404
    assert b.get(output).status_code == 404
    assert b.delete(url).status_code == 404
    assert (
        b.post(
            "/api/jobs",
            json={**run, "previous": key, "variant": job["best"], "locks": [0]},
        ).status_code
        == 404
    )
    plan = a.get(output).json()
    assert list(plan) == ["placements"]
    assert a.post("/api/check", json={"data": run["data"], "output": plan}).json()[
        "valid"
    ]
    assert a.delete(url).status_code == 200
    assert not a.get("/api/jobs").json()


def test_stop_is_private_and_only_one_job_per_browser(hosted, monkeypatch):
    a, b = hosted
    run = configure(a)
    configure(b)
    entered = threading.Event()
    release = threading.Event()

    def slow(*args):
        entered.set()
        release.wait(3)

    monkeypatch.setattr(api, "solve", slow)
    try:
        key = a.post("/api/jobs", json=run).json()["id"]
        assert entered.wait(2)
        assert a.post("/api/jobs", json=run).status_code == 409
        assert b.post(f"/api/jobs/{key}/stop", json={}).status_code == 404
        assert not next(iter(api.live.values())).stop.is_set()
        queued = b.post("/api/jobs", json={**run, "seconds": 110, "quality": "auto"})
        assert queued.status_code == 202
        (row,) = b.get("/api/jobs").json()
        assert row["contest"] and row["seconds"] == 110
        url = "/api/jobs/" + queued.json()["id"]
        assert b.post(url + "/stop", json={}).json()["status"] == "stopped"
        assert b.get(url).json()["status"] == "stopped"
        assert len(api.live) == 1
        assert a.post(f"/api/jobs/{key}/stop", json={}).status_code == 200
        assert next(iter(api.live.values())).stop.is_set()
    finally:
        release.set()
        for _ in range(100):
            if not api.live:
                break
            time.sleep(0.02)


def test_handoff_isolated_versioned_and_revocable(hosted, tmp_path, monkeypatch):
    a, b = hosted
    monkeypatch.setattr(api.tickets, "store", tmp_path / "tickets")
    run = configure(a)
    configure(b)
    key = a.post("/api/jobs", json=run).json()["id"]
    base = "/api/jobs/" + key
    for _ in range(160):
        job = a.get(base).json()
        if job["status"] != "running":
            break
        time.sleep(0.03)
    assert job["status"] == "done"
    path = base + "/ticket/" + str(job["best"])
    assert b.post(path, json={}).status_code == 404
    assert a.post(base + "/ticket/999", json={}).status_code == 404
    resp = a.post(path, json={})
    assert resp.status_code == 201
    ticket = resp.json()
    assert ticket["method"] == job["results"][job["best"]]["title"]
    auth = {"Authorization": "Bearer " + ticket["token"]}
    assert b.get("/api/ticket").status_code == 401
    assert (
        b.get(
            "/api/ticket", headers={"Authorization": "Bearer " + "a" * 48}
        ).status_code
        == 410
    )
    assert "placements" not in b.get("/api/ticket", headers=auth).json()
    view = b.get("/api/ticket?plan=true", headers=auth).json()
    assert view["method"] == ticket["method"]
    assert (
        view["radii"] == {"round": 16} and "owner" not in view and "token" not in view
    )
    assert (
        view["placements"]
        == a.get(base + "/result/" + str(job["best"])).json()["placements"]
    )
    assert a.delete(base).status_code == 200
    first_id = view["placements"][0]["set_id"]
    update = dict(revision=0, completed=[first_id], issue="Thiếu mảnh")
    for bad in ([first_id] * 2, [-10], [False]):
        assert (
            b.post(
                "/api/ticket", json={**update, "completed": bad}, headers=auth
            ).status_code
            == 422
        )
    for _ in range(2):
        result = b.post("/api/ticket", json=update, headers=auth)
        assert result.json()["revision"] == 1
    assert a.get("/api/ticket", headers=auth).json()["completed"] == [first_id]
    assert (
        b.post(
            "/api/ticket", json={**update, "issue": "Khác"}, headers=auth
        ).status_code
        == 409
    )
    assert b.delete("/api/ticket", headers=auth).status_code == 403
    assert a.delete("/api/ticket", headers=auth).status_code == 200
    assert b.get("/api/ticket", headers=auth).status_code == 410


def test_expiry_enforced_on_server(monkeypatch, tmp_path):
    from fastapi import HTTPException

    from engine import tickets

    monkeypatch.setattr(tickets, "store", tmp_path)
    saved = tickets.issue(
        tmp_path,
        dict(name="demo", gap=1, data=dict(L=30, W=10, pieces=[])),
        dict(placements=[{"set_id": 5}]),
        dict(n=1, util=0.3, minGap=None),
    )
    folder = tmp_path / tickets.digest(saved["token"])
    with monkeypatch.context() as m:
        m.setattr(tickets.time, "time", lambda: saved["expires"])
        with pytest.raises(HTTPException) as err:
            tickets.load(folder)
        assert err.value.status_code == 410 and not folder.exists()


def test_report_points_at_one_copy_and_survives_retries(hosted, tmp_path, monkeypatch):
    a, b = hosted
    monkeypatch.setattr(api.tickets, "store", tmp_path / "tickets")
    ticket = api.tickets.issue(
        tmp_path,
        dict(name="test", gap=1, data=dict(L=60, W=20, pieces=[])),
        dict(
            placements=[
                {"set_id": 10, "piece_id": "A", "center": [10, 10]},
                {"set_id": 10, "piece_id": "A", "center": [30, 10]},
            ]
        ),
        dict(n=1, util=0.3, minGap=2),
    )
    auth = {"Authorization": "Bearer " + ticket["token"]}

    def post(client, **kwargs):
        return client.post(
            "/api/ticket",
            headers=auth,
            json={"issue": "Rách", "revision": 0, "completed": [], **kwargs},
        )

    for bad in [-1, 2, True, 1.4, "0"]:
        assert post(b, issueAt=bad).status_code == 422
    assert post(a, issueAt=1, issue=" ").status_code == 422
    # Index zero is a real placement. A repeated request is idempotent.
    for _ in range(2):
        snapshot = post(b, issueAt=0).json()
        assert snapshot["issueAt"] == 0 and snapshot["revision"] == 1
        assert "piece_count" not in snapshot and "placements" not in snapshot
    assert post(a, issueAt=1).status_code == 409
    assert post(a, revision=1, issueAt=1).json()["issueAt"] == 1
    # Completing the set from an older client must preserve the reported copy.
    assert post(b, revision=2, completed=[10]).json()["issueAt"] == 1
    assert post(a, revision=3, issue="", completed=[10]).json()["issueAt"] is None
    # Tickets already in storage before the upgrade have no piece_count.
    folder = tmp_path / "tickets" / api.tickets.digest(ticket["token"])
    old = api.tickets.load(folder)
    del old["piece_count"], old["issueAt"]
    api.tickets.save(folder, old)
    assert post(a, revision=4, issueAt=2).status_code == 422
    assert post(a, revision=4, issueAt=1).json()["issueAt"] == 1

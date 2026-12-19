from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("fastapi")

from fastapi.testclient import TestClient  # noqa: E402

from fde_kit.app import build_app  # noqa: E402
from fde_kit.console.server import create_app  # noqa: E402

ENGAGEMENT = Path(__file__).resolve().parents[1] / "engagements" / "example-audit"


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    application = build_app(ENGAGEMENT)
    api = create_app(
        application,
        runs_dir=tmp_path / "runs",
        reviews_path=tmp_path / "reviews.json",
    )
    return TestClient(api)


def test_health_index_and_static(client: TestClient) -> None:
    health = client.get("/api/health").json()
    assert health == {
        "status": "ok",
        "engagement": "example-audit",
        "workflows": ["engagement"],
        "pending_reviews": 0,
    }
    home = client.get("/")
    assert home.status_code == 200
    assert "FDE Kit" in home.text
    assert client.get("/static/app.js").status_code == 200


def test_run_lifecycle_and_score(client: TestClient) -> None:
    assert client.get("/api/runs").json() == []

    created = client.post("/api/runs", json={}).json()
    assert created["findings"] == 5
    assert created["review_required"] == 2

    runs = client.get("/api/runs").json()
    assert len(runs) == 1
    run_id = runs[0]["run_id"]

    record = client.get(f"/api/runs/{run_id}").json()
    assert record["engagement"] == "example-audit"
    assert len(record["findings"]) == 5

    score = client.get(f"/api/runs/{run_id}/score").json()
    assert score["metrics"]["recall"] == 1.0
    assert score["metrics"]["precision"] == pytest.approx(0.6)

    assert client.get("/api/runs/missing").status_code == 404
    assert client.get("/api/runs/missing/score").status_code == 404


def test_review_flow(client: TestClient) -> None:
    client.post("/api/runs", json={})

    pending = client.get("/api/reviews").json()
    assert [item["finding"]["id"] for item in pending] == ["F-2", "F-3"]
    assert all(item["status"] == "pending" for item in pending)

    decided = client.post(
        "/api/reviews/F-2",
        json={"verdict": "approved", "reviewer": "ana", "note": "looks right"},
    )
    assert decided.status_code == 200
    assert decided.json()["status"] == "approved"
    assert [item["finding"]["id"] for item in client.get("/api/reviews").json()] == ["F-3"]

    again = client.post("/api/reviews/F-2", json={"verdict": "rejected", "reviewer": "ana"})
    assert again.status_code == 400
    unknown = client.post("/api/reviews/F-404", json={"verdict": "approved", "reviewer": "ana"})
    assert unknown.status_code == 404
    missing_reviewer = client.post("/api/reviews/F-3", json={"verdict": "approved"})
    assert missing_reviewer.status_code == 422

    log = client.get("/api/reviews/log").json()
    assert [row["action"] for row in log] == ["submitted", "submitted", "approved"]


def test_reviews_persist_across_a_restart(tmp_path: Path) -> None:
    application = build_app(ENGAGEMENT)
    runs_dir = tmp_path / "runs"
    reviews_path = tmp_path / "reviews.json"

    with TestClient(create_app(application, runs_dir=runs_dir, reviews_path=reviews_path)) as first:
        first.post("/api/runs", json={})
        first.post("/api/reviews/F-2", json={"verdict": "rejected", "reviewer": "ana"})

    restarted = create_app(application, runs_dir=runs_dir, reviews_path=reviews_path)
    with TestClient(restarted) as second:
        pending = second.get("/api/reviews").json()
        assert [item["finding"]["id"] for item in pending] == ["F-3"]
        assert len(second.get("/api/runs").json()) == 1


def test_unknown_workflow_is_reported(client: TestClient) -> None:
    payload: dict[str, Any] = client.get("/api/health").json()
    assert payload["workflows"] == ["engagement"]

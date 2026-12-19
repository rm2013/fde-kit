"""FastAPI shell for the HITL console.

Endpoints are thin: they load and save through the stores and delegate work to
a registered workflow adapter. The UI is static files; there is no build step.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from fde_kit.app import Application
from fde_kit.hitl.console import AdapterRegistry, default_adapters
from fde_kit.hitl.queue import IllegalTransition, ReviewItem, Verdict
from fde_kit.hitl.store import ReviewStore, RunStore
from fde_kit.kernel.models import RunRecord

STATIC_DIR = Path(__file__).parent / "static"


class RunRequest(BaseModel):
    request: str | None = None


class DecisionRequest(BaseModel):
    verdict: Verdict
    reviewer: str = Field(min_length=1)
    note: str = ""


def _run_summary(record: RunRecord) -> dict[str, Any]:
    return {
        "run_id": record.run_id,
        "engagement": record.engagement,
        "created_at": record.created_at.isoformat(),
        "findings": len(record.findings),
        "review_required": len(record.review_required()),
        "citation_validity": record.grounding.validity,
        "cost_usd": record.usage.cost_usd,
        "simulated": record.usage.simulated,
    }


def _review_payload(item: ReviewItem) -> dict[str, Any]:
    return {**item.to_dict(), "status": item.status}


def create_app(
    application: Application,
    *,
    runs_dir: Path,
    reviews_path: Path,
    adapters: AdapterRegistry | None = None,
) -> FastAPI:
    runs = RunStore(runs_dir)
    reviews = ReviewStore(reviews_path)
    queue = reviews.load()
    registry = adapters or default_adapters(application, queue)

    api = FastAPI(title=f"FDE Kit - {application.manifest.name}", version="0.3.0")

    @api.get("/api/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "engagement": application.manifest.name,
            "workflows": registry.names(),
            "pending_reviews": len(queue.pending()),
        }

    @api.get("/api/runs")
    def list_runs() -> list[dict[str, Any]]:
        return [_run_summary(record) for record in runs.list()]

    @api.post("/api/runs")
    def create_run(payload: RunRequest | None = None) -> dict[str, Any]:
        adapter = registry.get("engagement")
        record = adapter.run(payload.request if payload else None)
        runs.save(record)
        reviews.save(queue)
        return _run_summary(record)

    @api.get("/api/runs/{run_id}")
    def get_run(run_id: str) -> dict[str, Any]:
        try:
            return runs.load(run_id).model_dump(mode="json")
        except (KeyError, ValueError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.get("/api/runs/{run_id}/score")
    def score_run(run_id: str) -> dict[str, Any]:
        try:
            record = runs.load(run_id)
        except (KeyError, ValueError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        card = application.score_record(record)
        if card is None:
            raise HTTPException(status_code=404, detail="this engagement has no evals configured")
        return card.model_dump(mode="json")

    @api.get("/api/reviews")
    def list_reviews() -> list[dict[str, Any]]:
        return [_review_payload(item) for item in queue.pending()]

    @api.get("/api/reviews/log")
    def review_log() -> list[dict[str, object]]:
        return queue.audit_log()

    @api.post("/api/reviews/{finding_id}")
    def decide(finding_id: str, payload: DecisionRequest) -> dict[str, Any]:
        adapter = registry.get("engagement")
        try:
            item = adapter.resolve(
                finding_id, payload.verdict, reviewer=payload.reviewer, note=payload.note
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (IllegalTransition, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        reviews.save(queue)
        return _review_payload(item)

    @api.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    api.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    return api

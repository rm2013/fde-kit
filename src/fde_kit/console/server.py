"""FastAPI shell for the HITL console.

Endpoints are thin: they load and save through the stores and delegate work to
a registered workflow adapter. The UI is static files; there is no build step.

Access is loopback-only by default. Set ``CONSOLE_API_TOKEN`` (or pass
``api_token``) to allow remote clients, which must then send the token as
``X-API-Token``, ``Authorization: Bearer``, or ``?token=`` for the UI bootstrap.
"""

from __future__ import annotations

import hmac
import os
from dataclasses import asdict
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from fde_kit.app import Application
from fde_kit.delivery.adoption import build_adoption_report
from fde_kit.hitl.console import AdapterRegistry, default_adapters
from fde_kit.hitl.queue import IllegalTransition, ReviewItem, Verdict
from fde_kit.hitl.store import ReviewStore, RunStore
from fde_kit.kernel.models import RunRecord

STATIC_DIR = Path(__file__).parent / "static"
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "::1", "localhost", "testclient"})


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
        "workflow": str(record.metadata.get("workflow", "engagement")),
        "created_at": record.created_at.isoformat(),
        "findings": len(record.findings),
        "review_required": len(record.review_required()),
        "citation_validity": record.grounding.validity,
        "cost_usd": record.usage.cost_usd,
        "simulated": record.usage.simulated,
    }


def _review_payload(item: ReviewItem) -> dict[str, Any]:
    return {**item.to_dict(), "status": item.status}


def authorize(
    *, host: str | None, configured_token: str | None, supplied_token: str | None
) -> None:
    """Loopback-only by default; a configured token unlocks remote clients."""
    if configured_token:
        if not supplied_token or not hmac.compare_digest(supplied_token, configured_token):
            raise HTTPException(status_code=401, detail="invalid or missing console token")
        return
    if host not in LOOPBACK_HOSTS:
        raise HTTPException(status_code=403, detail="remote access requires CONSOLE_API_TOKEN")


def _supplied_token(request: Request) -> str | None:
    header = request.headers.get("x-api-token")
    if header:
        return header
    authorization = request.headers.get("authorization", "")
    if authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return request.query_params.get("token")


def create_app(
    application: Application,
    *,
    runs_dir: Path,
    reviews_path: Path,
    adapters: AdapterRegistry | None = None,
    api_token: str | None = None,
) -> FastAPI:
    runs = RunStore(runs_dir)
    reviews = ReviewStore(reviews_path)
    queue = reviews.load()
    registry = adapters or default_adapters(application, queue)
    configured_token = api_token or os.getenv("CONSOLE_API_TOKEN") or None

    def guard(request: Request) -> None:
        host = request.client.host if request.client else None
        authorize(
            host=host,
            configured_token=configured_token,
            supplied_token=_supplied_token(request),
        )

    api = FastAPI(title=f"FDE Kit - {application.manifest.name}", version="0.3.0")
    router = APIRouter(prefix="/api", dependencies=[Depends(guard)])

    def run_workflow(workflow: str, payload: RunRequest | None) -> dict[str, Any]:
        try:
            adapter = registry.get(workflow)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        record = adapter.run(payload.request if payload else None)
        runs.save(record)
        reviews.save(queue)
        return _run_summary(record)

    def resolve_review(
        workflow: str, finding_id: str, payload: DecisionRequest
    ) -> dict[str, Any]:
        try:
            adapter = registry.get(workflow)
            item = adapter.resolve(
                finding_id, payload.verdict, reviewer=payload.reviewer, note=payload.note
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (IllegalTransition, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        reviews.save(queue)
        return _review_payload(item)

    @router.get("/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "engagement": application.manifest.name,
            "workflows": registry.names(),
            "pending_reviews": len(queue.pending()),
            "auth": "token" if configured_token else "loopback",
        }

    @router.get("/runs")
    def list_runs() -> list[dict[str, Any]]:
        return [_run_summary(record) for record in runs.list()]

    @router.post("/workflows/{workflow}/runs")
    def create_workflow_run(
        workflow: str, payload: RunRequest | None = None
    ) -> dict[str, Any]:
        return run_workflow(workflow, payload)

    @router.post("/runs")
    def create_run(payload: RunRequest | None = None) -> dict[str, Any]:
        return run_workflow("engagement", payload)

    @router.get("/runs/{run_id}")
    def get_run(run_id: str) -> dict[str, Any]:
        try:
            return runs.load(run_id).model_dump(mode="json")
        except (KeyError, ValueError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.get("/runs/{run_id}/score")
    def score_run(run_id: str) -> dict[str, Any]:
        try:
            record = runs.load(run_id)
        except (KeyError, ValueError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        card = application.score_record(record)
        if card is None:
            raise HTTPException(status_code=404, detail="this engagement has no evals configured")
        return card.model_dump(mode="json")

    @router.get("/reviews")
    def list_reviews() -> list[dict[str, Any]]:
        return [_review_payload(item) for item in queue.pending()]

    @router.get("/reviews/log")
    def review_log() -> list[dict[str, object]]:
        return queue.audit_log()

    @router.post("/workflows/{workflow}/reviews/{finding_id}")
    def decide_workflow_review(
        workflow: str, finding_id: str, payload: DecisionRequest
    ) -> dict[str, Any]:
        return resolve_review(workflow, finding_id, payload)

    @router.post("/reviews/{finding_id}")
    def decide_review(finding_id: str, payload: DecisionRequest) -> dict[str, Any]:
        return resolve_review("engagement", finding_id, payload)

    @router.get("/adoption")
    def adoption() -> dict[str, Any]:
        return asdict(build_adoption_report(runs.list(), queue))

    @api.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @api.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    api.include_router(router)
    api.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    return api

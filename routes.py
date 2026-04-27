"""
backend/api/routes.py
──────────────────────
FastAPI REST API routes.

Endpoints:
  POST /review/{owner}/{repo}/{pr_number}  — trigger full workflow on a PR
  POST /review/diff                        — review an arbitrary code diff
  GET  /prs/{owner}/{repo}                 — list open PRs
  GET  /health                             — health check
  GET  /stats                              — runtime statistics
"""

from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, Field

from backend.agents.orchestrator import WorkflowOrchestrator, WorkflowResult
from backend.tools.github_tools import ListOpenPRsTool, GetPRDetailsTool

router = APIRouter()
_stats: dict[str, Any] = {
    "reviews_triggered": 0,
    "reviews_completed": 0,
    "total_duration_s": 0.0,
    "errors": 0,
    "start_time": time.time(),
}
_orchestrator: WorkflowOrchestrator | None = None


def get_orchestrator() -> WorkflowOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = WorkflowOrchestrator()
    return _orchestrator


# ─── Models ───────────────────────────────────────────────────────────────────

class ReviewRequest(BaseModel):
    post_comment: bool = Field(True, description="Whether to post the review as a PR comment")


class DiffReviewRequest(BaseModel):
    diff: str = Field(..., description="Unified diff string to review")
    language: str = Field("", description="Programming language hint")
    context: str = Field("", description="Optional context about the change")


class ReviewResponse(BaseModel):
    pr_number: int
    owner: str
    repo: str
    review: str
    bugs: str
    tests: str
    comment_url: str | None
    duration_s: float
    cot_steps: int


class PRListItem(BaseModel):
    number: int
    title: str
    author: str
    updated_at: str
    draft: bool


# ─── Routes ───────────────────────────────────────────────────────────────────

@router.get("/health")
def health():
    return {"status": "ok", "timestamp": time.time()}


@router.get("/stats")
def stats():
    uptime = time.time() - _stats["start_time"]
    return {
        **_stats,
        "uptime_s": round(uptime, 1),
        "avg_duration_s": (
            round(_stats["total_duration_s"] / _stats["reviews_completed"], 1)
            if _stats["reviews_completed"] > 0
            else 0
        ),
    }


@router.post("/review/{owner}/{repo}/{pr_number}", response_model=ReviewResponse)
def review_pr(
    owner: str,
    repo: str,
    pr_number: int,
    request: ReviewRequest = ReviewRequest(),
    background_tasks: BackgroundTasks = BackgroundTasks(),
):
    """Trigger the full AI workflow on a specific pull request."""
    _stats["reviews_triggered"] += 1
    orch = get_orchestrator()

    try:
        result: WorkflowResult = orch.run_pr_workflow(
            owner=owner,
            repo=repo,
            pr_number=pr_number,
            post_comment=request.post_comment,
        )
        _stats["reviews_completed"] += 1
        _stats["total_duration_s"] += result.total_duration_s

        return ReviewResponse(
            pr_number=pr_number,
            owner=owner,
            repo=repo,
            review=result.review_result.output if result.review_result else "",
            bugs=result.bug_result.output if result.bug_result else "",
            tests=result.test_result.output if result.test_result else "",
            comment_url=result.posted_comment_url,
            duration_s=round(result.total_duration_s, 2),
            cot_steps=result.cot_steps,
        )
    except Exception as exc:
        _stats["errors"] += 1
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/prs/{owner}/{repo}", response_model=list[PRListItem])
def list_prs(owner: str, repo: str, state: str = "open"):
    """List pull requests in a GitHub repository."""
    tool = ListOpenPRsTool()
    try:
        prs = tool._run(owner=owner, repo=repo, state=state)
        return [PRListItem(**pr) for pr in prs]
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"GitHub API error: {exc}")


@router.get("/pr/{owner}/{repo}/{pr_number}")
def get_pr(owner: str, repo: str, pr_number: int):
    """Fetch metadata for a single PR."""
    tool = GetPRDetailsTool()
    try:
        return tool._run(owner=owner, repo=repo, pr_number=pr_number)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))

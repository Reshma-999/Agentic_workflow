"""
backend/api/webhooks.py
────────────────────────
GitHub webhook handler.

Listens for pull_request events and triggers the AI workflow automatically
whenever a PR is opened or marked ready_for_review.
"""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request
from loguru import logger

from backend.agents.orchestrator import WorkflowOrchestrator
from backend.tools.github_tools import verify_github_webhook

webhook_router = APIRouter()
_orchestrator: WorkflowOrchestrator | None = None


def get_orchestrator() -> WorkflowOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = WorkflowOrchestrator()
    return _orchestrator


TRIGGER_ACTIONS = {"opened", "ready_for_review", "synchronize"}


def _process_webhook(payload: dict[str, Any]) -> None:
    """Background task: run the full workflow on the PR."""
    try:
        pr = payload.get("pull_request", {})
        repo = payload.get("repository", {})
        owner = repo.get("owner", {}).get("login", "")
        repo_name = repo.get("name", "")
        pr_number = pr.get("number")

        if not all([owner, repo_name, pr_number]):
            logger.warning("Webhook payload missing required fields — skipping")
            return

        logger.info(
            f"Webhook triggered workflow: {owner}/{repo_name}#{pr_number}"
        )
        orch = get_orchestrator()
        orch.run_pr_workflow(
            owner=owner,
            repo=repo_name,
            pr_number=pr_number,
            post_comment=True,
        )
    except Exception as exc:
        logger.error(f"Webhook processing failed: {exc}")


@webhook_router.post("/webhook/github")
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_github_event: str = Header(None, alias="X-GitHub-Event"),
    x_hub_signature_256: str = Header(None, alias="X-Hub-Signature-256"),
):
    """
    Receive GitHub webhook events.

    Automatically triggers AI review when a PR is:
    - opened
    - marked ready_for_review (draft → open)
    - synchronize (new commits pushed)
    """
    body = await request.body()

    # Verify signature
    if x_hub_signature_256:
        if not verify_github_webhook(body, x_hub_signature_256):
            raise HTTPException(status_code=401, detail="Invalid webhook signature")

    if x_github_event != "pull_request":
        return {"status": "ignored", "event": x_github_event}

    payload = await request.json()
    action = payload.get("action", "")

    if action not in TRIGGER_ACTIONS:
        return {"status": "ignored", "action": action}

    # Skip draft PRs unless they're being marked ready
    pr = payload.get("pull_request", {})
    if pr.get("draft") and action != "ready_for_review":
        return {"status": "ignored", "reason": "draft PR"}

    # Run in background so webhook returns immediately (< 10 s GitHub timeout)
    background_tasks.add_task(_process_webhook, payload)

    return {
        "status": "accepted",
        "action": action,
        "pr_number": pr.get("number"),
    }

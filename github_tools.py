"""
backend/tools/github_tools.py
───────────────────────────────
LangChain tools that wrap the GitHub REST API.

Tools:
  - GetPRDiff          — fetch the unified diff for a pull request
  - GetPRFiles         — list files changed in a PR
  - GetFileContent     — fetch raw file content at a specific ref
  - PostPRComment      — post a review comment on a PR
  - CreateReviewThread — create an inline review on a specific line
  - GetPRDetails       — fetch PR metadata (title, author, labels…)
  - ListOpenPRs        — list open PRs in a repo
"""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any, Optional, Type

import requests
from langchain_core.tools import BaseTool
from loguru import logger
from pydantic import BaseModel, Field

from backend.core.config import get_settings

settings = get_settings()

BASE_URL = "https://api.github.com"
HEADERS = {
    "Authorization": f"Bearer {settings.github_token}",
    "Accept": "application/vnd.github.v3+json",
    "X-GitHub-Api-Version": "2022-11-28",
}


def _get(path: str, **params) -> dict | list:
    url = f"{BASE_URL}{path}"
    resp = requests.get(url, headers=HEADERS, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()


def _post(path: str, payload: dict) -> dict:
    url = f"{BASE_URL}{path}"
    resp = requests.post(url, headers=HEADERS, json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()


# ─── Input schemas ────────────────────────────────────────────────────────────

class PRInput(BaseModel):
    owner: str = Field(..., description="Repository owner (GitHub username or org)")
    repo: str = Field(..., description="Repository name")
    pr_number: int = Field(..., description="Pull request number")


class FileContentInput(BaseModel):
    owner: str
    repo: str
    path: str = Field(..., description="File path within the repository")
    ref: str = Field("main", description="Branch, tag, or commit SHA")


class PostCommentInput(BaseModel):
    owner: str
    repo: str
    pr_number: int
    body: str = Field(..., description="Markdown body of the comment to post")


class InlineReviewInput(BaseModel):
    owner: str
    repo: str
    pr_number: int
    commit_id: str
    path: str
    line: int
    body: str


class ListPRsInput(BaseModel):
    owner: str
    repo: str
    state: str = Field("open", description="open | closed | all")
    per_page: int = Field(20, ge=1, le=100)


# ─── Tools ────────────────────────────────────────────────────────────────────

class GetPRDiffTool(BaseTool):
    name: str = "get_pr_diff"
    description: str = (
        "Fetch the unified diff for a GitHub pull request. "
        "Use this to see exactly what code was added or removed."
    )
    args_schema: Type[BaseModel] = PRInput

    def _run(self, owner: str, repo: str, pr_number: int) -> str:
        url = f"{BASE_URL}/repos/{owner}/{repo}/pulls/{pr_number}"
        hdrs = {**HEADERS, "Accept": "application/vnd.github.v3.diff"}
        resp = requests.get(url, headers=hdrs, timeout=30)
        resp.raise_for_status()
        diff = resp.text
        # Truncate very large diffs to avoid token limits
        MAX_CHARS = 40_000
        if len(diff) > MAX_CHARS:
            logger.warning(f"Diff truncated from {len(diff)} to {MAX_CHARS} chars")
            diff = diff[:MAX_CHARS] + "\n\n[... diff truncated ...]"
        return diff

    async def _arun(self, *args, **kwargs):
        raise NotImplementedError


class GetPRFilesTool(BaseTool):
    name: str = "get_pr_files"
    description: str = (
        "List all files changed in a pull request with their status "
        "(added/modified/deleted) and line counts."
    )
    args_schema: Type[BaseModel] = PRInput

    def _run(self, owner: str, repo: str, pr_number: int) -> list[dict]:
        data = _get(f"/repos/{owner}/{repo}/pulls/{pr_number}/files")
        return [
            {
                "filename": f["filename"],
                "status": f["status"],
                "additions": f["additions"],
                "deletions": f["deletions"],
                "changes": f["changes"],
            }
            for f in data
        ]

    async def _arun(self, *args, **kwargs):
        raise NotImplementedError


class GetFileContentTool(BaseTool):
    name: str = "get_file_content"
    description: str = (
        "Fetch the raw content of a file from a GitHub repository at a specific ref."
    )
    args_schema: Type[BaseModel] = FileContentInput

    def _run(self, owner: str, repo: str, path: str, ref: str = "main") -> str:
        import base64
        data = _get(f"/repos/{owner}/{repo}/contents/{path}", ref=ref)
        if isinstance(data, dict) and data.get("encoding") == "base64":
            return base64.b64decode(data["content"]).decode("utf-8", errors="replace")
        return str(data)

    async def _arun(self, *args, **kwargs):
        raise NotImplementedError


class PostPRCommentTool(BaseTool):
    name: str = "post_pr_comment"
    description: str = (
        "Post a markdown comment on a GitHub pull request. "
        "Use this to publish the final AI review as a PR comment."
    )
    args_schema: Type[BaseModel] = PostCommentInput

    def _run(self, owner: str, repo: str, pr_number: int, body: str) -> dict:
        result = _post(
            f"/repos/{owner}/{repo}/issues/{pr_number}/comments",
            {"body": body},
        )
        logger.info(
            f"Posted comment on {owner}/{repo}#{pr_number}: {result.get('html_url')}"
        )
        return {"comment_id": result["id"], "url": result["html_url"]}

    async def _arun(self, *args, **kwargs):
        raise NotImplementedError


class CreateInlineReviewTool(BaseTool):
    name: str = "create_inline_review"
    description: str = (
        "Post an inline review comment on a specific line of a file in a PR. "
        "Use for precise, line-level feedback."
    )
    args_schema: Type[BaseModel] = InlineReviewInput

    def _run(
        self,
        owner: str,
        repo: str,
        pr_number: int,
        commit_id: str,
        path: str,
        line: int,
        body: str,
    ) -> dict:
        result = _post(
            f"/repos/{owner}/{repo}/pulls/{pr_number}/comments",
            {
                "body": body,
                "commit_id": commit_id,
                "path": path,
                "line": line,
                "side": "RIGHT",
            },
        )
        return {"comment_id": result["id"], "url": result["html_url"]}

    async def _arun(self, *args, **kwargs):
        raise NotImplementedError


class GetPRDetailsTool(BaseTool):
    name: str = "get_pr_details"
    description: str = (
        "Fetch metadata for a GitHub pull request: title, author, labels, "
        "base/head branch, merge status, and description."
    )
    args_schema: Type[BaseModel] = PRInput

    def _run(self, owner: str, repo: str, pr_number: int) -> dict:
        data = _get(f"/repos/{owner}/{repo}/pulls/{pr_number}")
        return {
            "number": data["number"],
            "title": data["title"],
            "author": data["user"]["login"],
            "state": data["state"],
            "body": (data.get("body") or "")[:1000],
            "base": data["base"]["ref"],
            "head": data["head"]["ref"],
            "head_sha": data["head"]["sha"],
            "labels": [l["name"] for l in data.get("labels", [])],
            "draft": data.get("draft", False),
            "mergeable": data.get("mergeable"),
            "changed_files": data.get("changed_files", 0),
            "additions": data.get("additions", 0),
            "deletions": data.get("deletions", 0),
        }

    async def _arun(self, *args, **kwargs):
        raise NotImplementedError


class ListOpenPRsTool(BaseTool):
    name: str = "list_open_prs"
    description: str = "List pull requests in a GitHub repository."
    args_schema: Type[BaseModel] = ListPRsInput

    def _run(
        self, owner: str, repo: str, state: str = "open", per_page: int = 20
    ) -> list[dict]:
        data = _get(
            f"/repos/{owner}/{repo}/pulls",
            state=state,
            per_page=per_page,
            sort="updated",
        )
        return [
            {
                "number": pr["number"],
                "title": pr["title"],
                "author": pr["user"]["login"],
                "updated_at": pr["updated_at"],
                "draft": pr.get("draft", False),
            }
            for pr in data
        ]

    async def _arun(self, *args, **kwargs):
        raise NotImplementedError


# ─── Webhook verification ─────────────────────────────────────────────────────

def verify_github_webhook(payload_body: bytes, signature_header: str) -> bool:
    """Verify that the webhook request genuinely came from GitHub."""
    secret = settings.github_webhook_secret
    if not secret:
        logger.warning("GITHUB_WEBHOOK_SECRET not set — skipping verification")
        return True
    expected = "sha256=" + hmac.new(
        secret.encode(), payload_body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature_header)


# ─── Tool registry ────────────────────────────────────────────────────────────

def get_all_github_tools() -> list[BaseTool]:
    return [
        GetPRDiffTool(),
        GetPRFilesTool(),
        GetFileContentTool(),
        PostPRCommentTool(),
        CreateInlineReviewTool(),
        GetPRDetailsTool(),
        ListOpenPRsTool(),
    ]

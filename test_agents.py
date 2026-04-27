"""
tests/test_agents.py
─────────────────────
Tests for agents, tools, and the orchestrator.

Run:
    pytest tests/ -v
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest


# ─── Tool tests ───────────────────────────────────────────────────────────────

class TestCodeAnalysisTools:
    def test_detect_language_python(self):
        from backend.tools.code_analysis_tools import DetectLanguageTool
        t = DetectLanguageTool()
        result = t._run(code="def foo():\n    import os\n    pass", filename="utils.py")
        assert result == "python"

    def test_detect_language_by_extension(self):
        from backend.tools.code_analysis_tools import DetectLanguageTool
        t = DetectLanguageTool()
        assert t._run(code="", filename="main.go") == "go"
        assert t._run(code="", filename="App.tsx") == "typescript"
        assert t._run(code="", filename="main.rs") == "rust"

    def test_detect_language_unknown(self):
        from backend.tools.code_analysis_tools import DetectLanguageTool
        t = DetectLanguageTool()
        assert t._run(code="xyz abc 123", filename="file.bin") == "unknown"

    def test_extract_functions_python(self):
        from backend.tools.code_analysis_tools import ExtractFunctionsTool
        t = ExtractFunctionsTool()
        code = "def foo(x):\n    pass\n\ndef bar(y, z):\n    return y + z"
        result = t._run(code=code, filename="mod.py")
        assert "foo" in result
        assert "bar" in result

    def test_count_complexity_low(self):
        from backend.tools.code_analysis_tools import CountComplexityTool
        t = CountComplexityTool()
        result = t._run(code="x = 1\ny = x + 2")
        assert result["rating"] == "Low"
        assert result["complexity"] >= 1

    def test_count_complexity_high(self):
        from backend.tools.code_analysis_tools import CountComplexityTool
        t = CountComplexityTool()
        code = "\n".join(
            ["if True:"] * 5
            + ["for i in range(5):"] * 5
            + ["while True:"] * 5
        )
        result = t._run(code=code)
        assert result["rating"] in ("High", "Very High")

    def test_find_todos(self):
        from backend.tools.code_analysis_tools import FindTODOsTool
        t = FindTODOsTool()
        code = "x = 1\n# TODO: fix this\n# FIXME: broken\ny = 2"
        result = t._run(code=code)
        assert len(result) == 2
        types = [r["type"] for r in result]
        assert "TODO" in types
        assert "FIXME" in types

    def test_find_todos_empty(self):
        from backend.tools.code_analysis_tools import FindTODOsTool
        t = FindTODOsTool()
        assert t._run(code="x = 1\ny = 2") == []

    def test_check_secrets_aws_key(self):
        from backend.tools.code_analysis_tools import CheckSecretsTool
        t = CheckSecretsTool()
        code = 'AWS_ACCESS_KEY = "AKIAIOSFODNN7EXAMPLE"\n'
        result = t._run(code=code, filename="config.py")
        assert len(result) >= 1
        assert result[0]["severity"] == "CRITICAL"
        assert "REDACTED" in result[0]["snippet"]

    def test_check_secrets_clean(self):
        from backend.tools.code_analysis_tools import CheckSecretsTool
        t = CheckSecretsTool()
        code = 'x = 1\nprint("hello world")\n'
        result = t._run(code=code, filename="clean.py")
        assert result == []

    def test_check_secrets_github_token(self):
        from backend.tools.code_analysis_tools import CheckSecretsTool
        t = CheckSecretsTool()
        code = 'token = "ghp_aBcDeFgHiJkLmNoPqRsTuVwXyZ123456789"\n'
        result = t._run(code=code)
        assert any("GitHub" in r["type"] for r in result)


# ─── Prompt tests ─────────────────────────────────────────────────────────────

class TestPrompts:
    def test_pr_comment_template_renders(self):
        from backend.core.prompts import PR_COMMENT_TEMPLATE
        rendered = PR_COMMENT_TEMPLATE.format(
            summary="Test summary",
            bug_count=2,
            bugs_section="Bug 1\nBug 2",
            review_section="Review text",
            tests_section="Test suggestions",
            model="gpt-4o",
            review_time_s=12.5,
            time_saved_min=8,
            cot_steps=15,
        )
        assert "AI Code Review" in rendered
        assert "gpt-4o" in rendered
        assert "12.5" in rendered

    def test_code_review_system_has_cot_steps(self):
        from backend.core.prompts import CODE_REVIEW_SYSTEM
        # Verify chain-of-thought steps are present
        for step in ["UNDERSTAND", "CORRECTNESS", "QUALITY", "PERFORMANCE", "SECURITY"]:
            assert step in CODE_REVIEW_SYSTEM


# ─── Orchestrator unit tests ──────────────────────────────────────────────────

class TestOrchestrator:
    @patch("backend.agents.orchestrator.WorkflowOrchestrator._make_agent")
    @patch("backend.agents.orchestrator.PostPRCommentTool")
    def test_full_workflow_calls_all_agents(self, MockPost, MockMakeAgent):
        """Verify all three agents are invoked."""
        from backend.agents.orchestrator import WorkflowOrchestrator, AgentRunResult

        mock_executor = MagicMock()
        mock_executor.invoke.return_value = {
            "output": "Test output",
            "intermediate_steps": [("step1", "result1"), ("step2", "result2")],
        }
        MockMakeAgent.return_value = mock_executor

        mock_poster = MagicMock()
        mock_poster._run.return_value = {"id": 1, "html_url": "https://github.com/test"}
        MockPost.return_value = mock_poster

        orch = WorkflowOrchestrator.__new__(WorkflowOrchestrator)
        # Inject mock LLM and tools
        orch.llm = MagicMock()
        orch._github_tools = []
        orch._analysis_tools = []
        orch._all_tools = []

        result = orch.run_pr_workflow("owner", "repo", 42, post_comment=True)

        assert result.pr_number == 42
        assert result.review_result is not None
        assert result.bug_result is not None
        assert result.test_result is not None
        assert result.total_duration_s > 0

    def test_build_comment_includes_sections(self):
        from backend.agents.orchestrator import WorkflowOrchestrator, WorkflowResult, AgentRunResult
        result = WorkflowResult(
            pr_owner="owner",
            pr_repo="repo",
            pr_number=7,
        )
        result.review_result = AgentRunResult(
            agent_name="CodeReview",
            output="[SEVERITY: HIGH] Security — SQL injection risk.",
        )
        result.bug_result = AgentRunResult(
            agent_name="BugDetection",
            output="[SEVERITY: CRITICAL] Bug found.",
        )
        result.test_result = AgentRunResult(
            agent_name="TestGeneration",
            output="def test_foo(): assert True",
        )
        result.total_duration_s = 18.3
        result.cot_steps = 12

        comment = WorkflowOrchestrator._build_comment(result)
        assert "AI Code Review" in comment
        assert "repo" in comment
        assert "18.3" in comment


# ─── API route tests ──────────────────────────────────────────────────────────

class TestAPIRoutes:
    @pytest.fixture
    def client(self):
        from fastapi.testclient import TestClient
        from backend.main import app
        return TestClient(app)

    def test_health(self, client):
        resp = client.get("/api/v1/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_stats(self, client):
        resp = client.get("/api/v1/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert "reviews_triggered" in data
        assert "reviews_completed" in data


# ─── Webhook tests ────────────────────────────────────────────────────────────

class TestWebhookVerification:
    def test_verify_no_secret(self):
        from backend.tools.github_tools import verify_github_webhook
        # Without a configured secret, verification always passes
        result = verify_github_webhook(b"payload", "sha256=abc123")
        assert result is True

    def test_verify_valid_signature(self):
        import hashlib
        import hmac
        from unittest.mock import patch
        from backend.tools.github_tools import verify_github_webhook

        secret = "mysecret"
        payload = b'{"action": "opened"}'
        sig = "sha256=" + hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()

        with patch("backend.tools.github_tools.settings") as mock_s:
            mock_s.github_webhook_secret = secret
            result = verify_github_webhook(payload, sig)
        assert result is True

    def test_verify_invalid_signature(self):
        import hashlib
        import hmac
        from unittest.mock import patch
        from backend.tools.github_tools import verify_github_webhook

        secret = "mysecret"
        payload = b'{"action": "opened"}'

        with patch("backend.tools.github_tools.settings") as mock_s:
            mock_s.github_webhook_secret = secret
            result = verify_github_webhook(payload, "sha256=invalidsig")
        assert result is False

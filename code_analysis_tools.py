"""
backend/tools/code_analysis_tools.py
──────────────────────────────────────
LangChain tools for static code analysis.

Tools:
  - DetectLanguage     — infer programming language from code/filename
  - ExtractFunctions   — list function/method signatures from code
  - CountComplexity    — rough cyclomatic complexity estimate
  - FindTODOs          — extract TODO/FIXME/HACK comments
  - CheckSecrets       — scan for accidentally committed secrets
"""

from __future__ import annotations

import re
from typing import Type

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field


# ─── Input schemas ────────────────────────────────────────────────────────────

class CodeInput(BaseModel):
    code: str = Field(..., description="Source code to analyse")
    filename: str = Field("", description="Optional filename for context")


class SimpleCodeInput(BaseModel):
    code: str


# ─── Language detection ───────────────────────────────────────────────────────

EXTENSION_MAP = {
    ".py": "python", ".js": "javascript", ".ts": "typescript",
    ".jsx": "javascript", ".tsx": "typescript", ".java": "java",
    ".go": "go", ".rs": "rust", ".cpp": "cpp", ".c": "c",
    ".cs": "csharp", ".rb": "ruby", ".php": "php", ".kt": "kotlin",
    ".swift": "swift", ".sh": "bash", ".yml": "yaml", ".yaml": "yaml",
    ".tf": "terraform", ".sql": "sql",
}

SHEBANG_MAP = {"python": "python", "node": "javascript", "bash": "bash", "ruby": "ruby"}


class DetectLanguageTool(BaseTool):
    name: str = "detect_language"
    description: str = "Detect the programming language of a code snippet."
    args_schema: Type[BaseModel] = CodeInput

    def _run(self, code: str, filename: str = "") -> str:
        # 1. Extension
        if filename:
            for ext, lang in EXTENSION_MAP.items():
                if filename.endswith(ext):
                    return lang
        # 2. Shebang
        first_line = code.strip().splitlines()[0] if code.strip() else ""
        if first_line.startswith("#!"):
            for key, lang in SHEBANG_MAP.items():
                if key in first_line:
                    return lang
        # 3. Heuristics
        if "def " in code and "import " in code:
            return "python"
        if "func " in code and "package " in code:
            return "go"
        if "fn " in code and "let mut" in code:
            return "rust"
        if "public class" in code or "System.out" in code:
            return "java"
        if "const " in code and "=>" in code:
            return "javascript"
        return "unknown"

    async def _arun(self, *args, **kwargs):
        raise NotImplementedError


# ─── Function extractor ───────────────────────────────────────────────────────

FUNCTION_PATTERNS = {
    "python": re.compile(r"^\s*(?:async\s+)?def\s+(\w+)\s*\(([^)]*)\)", re.MULTILINE),
    "javascript": re.compile(
        r"(?:async\s+)?(?:function\s+(\w+)|const\s+(\w+)\s*=\s*(?:async\s*)?\()",
        re.MULTILINE,
    ),
    "java": re.compile(
        r"(?:public|private|protected|static|\s)+[\w<>\[\]]+\s+(\w+)\s*\(([^)]*)\)",
        re.MULTILINE,
    ),
    "go": re.compile(r"^func\s+(?:\(\w+\s+\*?\w+\)\s+)?(\w+)\s*\(", re.MULTILINE),
}


class ExtractFunctionsTool(BaseTool):
    name: str = "extract_functions"
    description: str = (
        "Extract function and method signatures from source code. "
        "Returns a list of function names."
    )
    args_schema: Type[BaseModel] = CodeInput

    def _run(self, code: str, filename: str = "") -> list[str]:
        for lang, pattern in FUNCTION_PATTERNS.items():
            matches = pattern.findall(code)
            if matches:
                names = []
                for m in matches:
                    name = m[0] if isinstance(m, tuple) else m
                    if name:
                        names.append(name)
                return names
        # Fallback: any word followed by (
        return re.findall(r"\b(\w+)\s*\(", code)[:20]

    async def _arun(self, *args, **kwargs):
        raise NotImplementedError


# ─── Cyclomatic complexity ────────────────────────────────────────────────────

BRANCH_KEYWORDS = re.compile(
    r"\b(if|elif|else|for|while|case|catch|except|and|or|&&|\|\|)\b"
)


class CountComplexityTool(BaseTool):
    name: str = "count_complexity"
    description: str = (
        "Estimate the cyclomatic complexity of code. "
        "Returns a score and a rating (Low/Medium/High/Very High)."
    )
    args_schema: Type[BaseModel] = SimpleCodeInput

    def _run(self, code: str) -> dict:
        count = 1 + len(BRANCH_KEYWORDS.findall(code))
        if count <= 5:
            rating = "Low"
        elif count <= 10:
            rating = "Medium"
        elif count <= 20:
            rating = "High"
        else:
            rating = "Very High"
        return {"complexity": count, "rating": rating}

    async def _arun(self, *args, **kwargs):
        raise NotImplementedError


# ─── TODO/FIXME scanner ───────────────────────────────────────────────────────

TODO_PATTERN = re.compile(
    r"#\s*(TODO|FIXME|HACK|XXX|NOTE|BUG|TEMP)[:\s]*(.*)", re.IGNORECASE
)


class FindTODOsTool(BaseTool):
    name: str = "find_todos"
    description: str = "Find TODO, FIXME, HACK, and similar annotations in code."
    args_schema: Type[BaseModel] = SimpleCodeInput

    def _run(self, code: str) -> list[dict]:
        results = []
        for i, line in enumerate(code.splitlines(), start=1):
            m = TODO_PATTERN.search(line)
            if m:
                results.append({
                    "line": i,
                    "type": m.group(1).upper(),
                    "message": m.group(2).strip(),
                })
        return results

    async def _arun(self, *args, **kwargs):
        raise NotImplementedError


# ─── Secret scanner ───────────────────────────────────────────────────────────

SECRET_PATTERNS = [
    ("AWS Access Key",        re.compile(r"AKIA[0-9A-Z]{16}")),
    ("AWS Secret",            re.compile(r"(?i)aws.{0,20}secret.{0,20}['\"][A-Za-z0-9+/]{40}['\"]")),
    ("Generic API Key",       re.compile(r"(?i)(api_key|apikey|api-key)\s*[=:]\s*['\"][A-Za-z0-9_\-]{16,}['\"]")),
    ("Generic Token",         re.compile(r"(?i)(token|secret|password|passwd|pwd)\s*[=:]\s*['\"][A-Za-z0-9_\-]{8,}['\"]")),
    ("Private Key Header",    re.compile(r"-----BEGIN (RSA |EC )?PRIVATE KEY-----")),
    ("GitHub Token",          re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}")),
    ("Google API Key",        re.compile(r"AIza[0-9A-Za-z\-_]{35}")),
    ("Slack Token",           re.compile(r"xox[baprs]-[0-9A-Za-z]{10,}")),
    ("Stripe Key",            re.compile(r"sk_live_[0-9a-zA-Z]{24,}")),
    ("JWT",                   re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
]


class CheckSecretsTool(BaseTool):
    name: str = "check_secrets"
    description: str = (
        "Scan code for accidentally committed secrets: API keys, tokens, "
        "passwords, private keys. Returns a list of findings."
    )
    args_schema: Type[BaseModel] = CodeInput

    def _run(self, code: str, filename: str = "") -> list[dict]:
        findings = []
        for i, line in enumerate(code.splitlines(), start=1):
            for name, pattern in SECRET_PATTERNS:
                if pattern.search(line):
                    # Redact the matched value for safety
                    redacted = re.sub(r"[A-Za-z0-9+/=]{8,}", "***REDACTED***", line.strip())
                    findings.append({
                        "line": i,
                        "type": name,
                        "file": filename,
                        "snippet": redacted,
                        "severity": "CRITICAL",
                    })
        return findings

    async def _arun(self, *args, **kwargs):
        raise NotImplementedError


# ─── Tool registry ────────────────────────────────────────────────────────────

def get_all_analysis_tools() -> list[BaseTool]:
    return [
        DetectLanguageTool(),
        ExtractFunctionsTool(),
        CountComplexityTool(),
        FindTODOsTool(),
        CheckSecretsTool(),
    ]

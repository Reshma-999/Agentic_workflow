# Agentic AI Workflow Automation

**LLM-powered code review, bug detection, and test generation using LangChain Agents + GPT-4**

| Metric | Value |
|---|---|
| Manual review time reduction | ~30% |
| Chain-of-thought reasoning | ✓ Multi-step |
| GitHub PR auto-comment | ✓ Automatic |
| Agents | Code Review · Bug Detection · Test Generation |

---

## Architecture

```
GitHub PR Event (webhook)
        │
        ▼
 FastAPI Webhook Handler
        │
        ▼
 WorkflowOrchestrator
   │         │         │
   ▼         ▼         ▼
CodeReview  BugDetect  TestGen
 Agent       Agent      Agent
   │         │         │
   └────┬────┘         │
        │  LangChain OpenAI Functions Agent
        │  + Chain-of-Thought Reasoning
        │  + Tool Calls (GitHub API + Static Analysis)
        ▼
 Unified PR Comment  ──►  GitHub API  ──►  Posted on PR
        │
        ▼
 React Dashboard  ◄──  FastAPI REST API
```

**Three specialist LangChain agents:**

| Agent | Responsibility |
|---|---|
| **CodeReview** | Style · quality · performance · security |
| **BugDetection** | Null derefs · injections · race conditions · secrets |
| **TestGeneration** | Missing tests · coverage gaps · edge cases |

**Tools available to agents:**
- `get_pr_diff` — fetch the unified diff
- `get_pr_files` — list changed files
- `get_file_content` — read file at a specific ref
- `post_pr_comment` — post markdown to a PR
- `create_inline_review` — line-level PR comments
- `detect_language` — infer programming language
- `extract_functions` — list function signatures
- `count_complexity` — cyclomatic complexity
- `find_todos` — TODO/FIXME annotations
- `check_secrets` — scan for leaked credentials

---

## Setup

### 1. Clone & install (backend)

```bash
git clone https://github.com/Reshma-999/AgenticAI.git
cd AgenticAI
python -m venv venv && source venv/bin/activate
pip install -r backend/requirements.txt
```

### 2. Install frontend

```bash
cd frontend
npm install
```

### 3. Configure

```bash
cp .env.example .env
# Fill in OPENAI_API_KEY and GITHUB_TOKEN
```

### 4. Run (development)

**Backend:**
```bash
python -m backend.main
# API at http://localhost:8000
# Docs at http://localhost:8000/docs
```

**Frontend:**
```bash
cd frontend && npm run dev
# App at http://localhost:5173
```

---

## Docker (full stack)

```bash
docker-compose up --build
# Backend  → http://localhost:8000
# Frontend → http://localhost:80
```

---

## Usage

### Trigger a review via API

```bash
curl -X POST http://localhost:8000/api/v1/review/owner/repo/42 \
  -H "Content-Type: application/json" \
  -d '{"post_comment": true}'
```

### Set up GitHub webhook (auto-trigger on every PR)

1. Go to your repo → **Settings → Webhooks → Add webhook**
2. Payload URL: `https://your-backend-url/webhook/github`
3. Content type: `application/json`
4. Secret: set `GITHUB_WEBHOOK_SECRET` in `.env` to the same value
5. Events: select **Pull requests**

The agent will now automatically review every opened PR.

---

## Deploy to GCP Cloud Run

```bash
# 1. Authenticate
gcloud auth login
gcloud config set project YOUR_PROJECT_ID

# 2. Store secrets
echo -n "sk-..." | gcloud secrets create OPENAI_API_KEY --data-file=-
echo -n "ghp_..." | gcloud secrets create GITHUB_TOKEN --data-file=-

# 3. Connect a Cloud Build trigger to your repo
#    pointing at deploy/cloudbuild.yaml

# Push to main → Cloud Build auto-deploys both services
git push origin main
```

---

## API Reference

### `POST /api/v1/review/{owner}/{repo}/{pr_number}`

Trigger the full AI review workflow.

**Body:**
```json
{ "post_comment": true }
```

**Response:**
```json
{
  "pr_number": 42,
  "owner": "Reshma-999",
  "repo": "my-repo",
  "review": "## Code Review\n...",
  "bugs": "## Bug Report\n...",
  "tests": "## Generated Tests\n...",
  "comment_url": "https://github.com/Reshma-999/my-repo/pull/42#issuecomment-...",
  "duration_s": 18.4,
  "cot_steps": 14
}
```

### `GET /api/v1/prs/{owner}/{repo}`

List open PRs in a repo.

### `GET /api/v1/stats`

Runtime statistics: reviews completed, average duration, errors.

### `DELETE /api/v1/cache`

*(Reserved for future semantic caching integration.)*

---

## Testing

```bash
pytest tests/ -v
```

---

## Project Structure

```
AgenticAI/
├── backend/
│   ├── agents/
│   │   └── orchestrator.py      # WorkflowOrchestrator + 3 agents
│   ├── api/
│   │   ├── routes.py            # REST API endpoints
│   │   └── webhooks.py          # GitHub webhook handler
│   ├── core/
│   │   ├── config.py            # Pydantic settings
│   │   └── prompts.py           # All LLM prompts + CoT templates
│   ├── tools/
│   │   ├── github_tools.py      # GitHub API LangChain tools
│   │   └── code_analysis_tools.py # Static analysis tools
│   ├── main.py                  # FastAPI app entry point
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Dashboard.jsx    # Main review trigger UI
│   │   │   ├── PRReviewCard.jsx # Tabbed result display
│   │   │   ├── AgentLogs.jsx    # Live terminal-style log stream
│   │   │   ├── StatsPanel.jsx   # Runtime metrics
│   │   │   └── Sidebar.jsx      # Navigation
│   │   ├── api/client.js        # API client
│   │   ├── hooks/useReview.js   # Review state hook
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css            # Terminal dark aesthetic
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── Dockerfile
├── deploy/
│   ├── cloudbuild.yaml          # GCP Cloud Build CI/CD
│   ├── cloudrun-backend.yaml    # Cloud Run service spec
│   └── nginx.conf               # Frontend nginx config
├── tests/
│   └── test_agents.py           # Unit + integration tests
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

## License

MIT

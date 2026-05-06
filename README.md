# Trace-Graph

> **Ask your incident a question. Get a sourced answer in plain English — from every tool your engineers already use.**

A production-grade, agentic RAG platform that fuses Git, Slack, Jira, and telemetry into a single conversational layer. Turns a 2-hour Root-Cause Analysis into a 30-second question.

---

## 1. Problem → Solution → Architecture

### Problem
Engineering teams lose 23–40% of senior-engineer time to "knowledge archaeology" during incidents. The answer is always somewhere — a PR from last Tuesday, a Slack thread, a Jira ticket, a log line — but never in one place. Vector search alone hallucinates because logs use status codes and humans use feelings.

### Solution
A modular agentic pipeline (**Reason → Act → Observe**) backed by a hybrid retrieval stack and a knowledge graph. The agent decomposes incident questions, retrieves grounded evidence from heterogeneous sources, reranks for relevance, and synthesises an answer with **inline citations** to the original PR, message, ticket, or log window.

### Architecture (high level)

```
┌──────────────┐    ┌────────────────────────────────────────────────┐    ┌──────────────┐
│  Next.js UI  │───▶│  FastAPI  ──▶  Agent Loop ──▶  Tools/Skills    │───▶│   Sources    │
│  (Vercel)    │◀───│  (HF Space)    Reason→Act→Obs   (RAG, Graph,   │◀───│ Git/Slack/   │
│   SSE chat   │    │                                  Logs, Eval)   │    │ Jira/Logs    │
└──────────────┘    └────────────────────────┬───────────────────────┘    └──────────────┘
                                             │
                              ┌──────────────┼──────────────┐
                              ▼              ▼              ▼
                        ┌──────────┐  ┌────────────┐  ┌──────────┐
                        │   LLM    │  │  pgvector  │  │  Redis   │
                        │ Adapter  │  │  + BM25    │  │ semantic │
                        │ (Groq /  │  │ (Supabase) │  │   cache  │
                        │  OAI /   │  └────────────┘  └──────────┘
                        │  Gemini) │
                        └──────────┘
```

See [`ARCHITECTURE.md`](./ARCHITECTURE.md) for the full Claude-style agent design (loop, tools, skills, MCP-readiness, memory).

---

## 2. End-to-End Flow

| Stage         | What happens                                                                                  | Surface                       |
| ------------- | --------------------------------------------------------------------------------------------- | ----------------------------- |
| **Design**    | UX prototyped via Claude Design (see [`docs/CLAUDE_DESIGN_PROMPT.md`](./docs/CLAUDE_DESIGN_PROMPT.md)) | Figma-style spec → React      |
| **Backend**   | FastAPI + agent loop + tools, packaged as a Docker Space                                      | `backend/` → HuggingFace Spaces |
| **Frontend**  | Next.js 14 + Tailwind + shadcn/ui, streaming SSE chat with citation chips                     | `frontend/` → Vercel           |
| **Pipeline**  | Ingest connectors → chunk + embed → index in pgvector → graph-link in Postgres FK             | Celery worker (in-process)    |
| **Query**     | Agent: classify → multi-query/HyDE → hybrid retrieve → rerank → ground → cite → stream        | `agents/loop.py`              |
| **Eval**      | Nightly RAGAS run on frozen test set; CI gate blocks regressions >5%                          | `evaluation/`                 |
| **Deploy**    | Push to `main` → GitHub Actions → Vercel (web) + HF Spaces (api)                              | Zero-cost                     |

---

## 3. Agent + RAG Pipeline

The **agent loop** owns control flow; **tools** own external effects; **skills** own reusable prompts/heuristics. This separation is intentional and MCP-ready (every tool exposes a JSON-Schema interface).

```
User query
    │
    ▼
[Guardrails]  ──▶ PII / prompt-injection scan
    │
    ▼
[Semantic Cache]  ──▶ Redis cosine ≥ 0.95 → HIT returns cached answer
    │ MISS
    ▼
┌─────────────────  AGENT LOOP  ─────────────────┐
│  while not done:                               │
│    1. REASON  — LLM plans next step            │
│    2. ACT     — invoke tool (retrieve / graph  │
│                 / rerank / cite / answer)      │
│    3. OBSERVE — capture result, update memory  │
└────────────────────────────────────────────────┘
    │
    ▼
[Grounded Synthesis]  ──▶ refuse if max(rerank) < 0.4
    │
    ▼
[Citation Injection + Stream]
```

**Tools available to the agent** (each is an MCP-style schema):
- `retrieve_hybrid(query, k, filters)` — pgvector + BM25 + RRF
- `rerank(candidates, query)` — BGE-reranker-base, in-process
- `query_graph(entity, relation)` — Postgres FK traversal (Neo4j in v2)
- `summarise_log_window(service, t0, t1)` — anomaly detection + LLM summary
- `cite(answer, sources)` — inline citation chips

**Skills** (prompt strategies the agent composes):
- `multi_query_rewrite` — 3–5 query variants
- `hyde_draft` — hypothetical answer for embedding-space search
- `groundedness_check` — self-critique before final answer

---

## 4. Setup

### Prerequisites
- Python 3.11+
- Node 20+
- A Groq API key (free tier) — or OpenAI / Gemini
- A Supabase project (free) — Postgres + pgvector + Auth
- An Upstash Redis instance (free)

### Local development

```bash
# 1. Clone & install
git clone <your-fork> trace-graph && cd trace-graph
cp .env.example .env  # fill in keys

# 2. Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# 3. Frontend (separate terminal)
cd frontend
npm install
npm run dev    # http://localhost:3000

# 4. Run an eval
cd evaluation
python -m runner --suite smoke
```

### Switching LLM provider
Single env var change — no code edits:
```bash
LLM_PROVIDER=groq      # default — free, fast
LLM_PROVIDER=openai    # quality
LLM_PROVIDER=gemini    # large context, free tier
```
Or programmatically: `from llm import get_client; client = get_client("groq")`.

---

## 5. Deployment (Zero-Cost)

### Backend → HuggingFace Spaces (Docker SDK)
1. Create a new Space → SDK: **Docker** → hardware: **CPU basic (free)**.
2. Push the `backend/` directory; the included `Dockerfile` is HF-ready (binds `0.0.0.0:7860`).
3. In Space settings → Variables & Secrets, add the contents of `.env.example`.
4. The Space exposes `https://<user>-<space>.hf.space` — set this as `NEXT_PUBLIC_API_URL` in Vercel.

### Frontend → Vercel
1. Import the `frontend/` directory as a new Vercel project.
2. Set `NEXT_PUBLIC_API_URL` to your HF Space URL.
3. Push to `main` — Vercel deploys automatically.

### CI/CD
GitHub Actions runs lint → typecheck → unit tests → RAGAS eval gate on every PR. See `.github/workflows/`.

**Total monthly cost:** $0 (Groq free tier) + $12/year domain.

---

## 6. Repository Layout

```
trace-graph/
├── frontend/          Next.js 14 + Tailwind + shadcn/ui  →  Vercel
├── backend/           FastAPI app  →  HuggingFace Spaces
│   ├── app/           Routes, SSE streaming, auth
│   ├── Dockerfile     HF Spaces-ready
│   └── requirements.txt
├── llm/               Provider-agnostic LLM adapters
│   ├── base.py        Unified interface (chat, structured, tool_call)
│   └── providers/     groq.py · openai.py · gemini.py
├── agents/            Claude-style agent runtime
│   ├── loop.py        Reason → Act → Observe
│   ├── orchestrator.py
│   ├── tools/         MCP-style tool schemas + impls
│   ├── skills/        Composable prompt strategies
│   └── memory.py      Short + long-term context
├── shared/            Pydantic schemas, config, utils
├── evaluation/        RAGAS metrics, datasets, CI runner
├── docs/              ARCHITECTURE.md, CLAUDE_DESIGN_PROMPT.md, runbook
├── .env.example
├── .gitignore
├── README.md
└── TASKS.md           Granular execution checklist
```

---

## 7. Documentation

- [`ARCHITECTURE.md`](./ARCHITECTURE.md) — agent loop, tools, skills, MCP design, memory strategy
- [`TASKS.md`](./TASKS.md) — granular execution checklist across all layers
- [`docs/CLAUDE_DESIGN_PROMPT.md`](./docs/CLAUDE_DESIGN_PROMPT.md) — UX prototype prompt for Claude Design
- `TraceGraph_Implementation_Pathway.docx` — full product narrative, personas, cost model

## License
MIT.

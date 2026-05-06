# TASKS.md — Granular Execution Plan

Checklist-style. Tick as you ship. Order is suggested, not strict — parallelise where possible.

Legend: `[P0]` launch blocker · `[P1]` launch desirable · `[P2]` post-launch

---

## 0. Foundation & Repo Hygiene
- [ ] Initialise monorepo structure (`frontend/`, `backend/`, `llm/`, `agents/`, `shared/`, `evaluation/`, `docs/`) `[P0]`
- [ ] Commit `.env.example` with all required keys; never commit `.env` `[P0]`
- [ ] `.gitignore` covers Python, Node, IDE, OS, secrets, model caches `[P0]`
- [ ] `pre-commit` config: `ruff`, `black`, `mypy`, `eslint`, `prettier` `[P1]`
- [ ] GitHub Actions: lint → typecheck → unit tests → eval-gate on PR `[P0]`
- [ ] Conventional Commits + PR template `[P1]`

---

## 1. LLM Abstraction Layer (`llm/`)
- [ ] `llm/base.py` — `BaseLLMClient` ABC with `chat`, `chat_stream`, `structured`, `tool_call` `[P0]`
- [ ] `llm/providers/groq.py` — primary, OpenAI-compatible API `[P0]`
- [ ] `llm/providers/openai.py` `[P0]`
- [ ] `llm/providers/gemini.py` (Google `genai` SDK) `[P0]`
- [ ] `llm/factory.py` — `get_client(provider, model)` reads from env `[P0]`
- [ ] Unified `Message` / `ToolCall` / `StructuredResponse` schemas in `shared/schemas.py` `[P0]`
- [ ] Retry + timeout + exponential backoff wrapper `[P0]`
- [ ] Token + cost accounting hook (writes to `queries` table) `[P1]`
- [ ] Provider-parity contract tests (same prompt, same shape across all 3) `[P1]`

---

## 2. Agent Runtime (`agents/`)
- [ ] `agents/loop.py` — `run(user_query, context) → AnswerWithCitations` (reason→act→observe) `[P0]`
- [ ] `agents/orchestrator.py` — top-level entry, handles guardrails + cache + final assembly `[P0]`
- [ ] `agents/memory.py` — short-term (conversation), long-term (Case File summarisation) `[P1]`
- [ ] `agents/tools/base.py` — `Tool` ABC with `name`, `schema`, `invoke` `[P0]`
- [ ] `agents/tools/retrieve.py` — hybrid retrieval (pgvector + BM25 + RRF) `[P0]`
- [ ] `agents/tools/rerank.py` — BGE-reranker-base, CPU `[P0]`
- [ ] `agents/tools/graph.py` — Postgres FK traversal `[P1]`
- [ ] `agents/tools/log_summary.py` — anomaly window detection + LLM summary `[P1]`
- [ ] `agents/tools/cite.py` — inject inline citation chips `[P0]`
- [ ] `agents/skills/multi_query.py` `[P0]`
- [ ] `agents/skills/hyde.py` `[P0]`
- [ ] `agents/skills/groundedness_check.py` `[P1]`
- [ ] MCP-readiness: tools expose JSON-Schema; orchestrator can mount external MCP servers `[P1]`
- [ ] Trace logging hook (LangSmith Free or local JSONL) `[P0]`

---

## 3. Backend (`backend/`)
- [ ] FastAPI app skeleton with `/healthz`, `/readyz` `[P0]`
- [ ] `POST /chat` — SSE streaming endpoint, accepts `{query, conversation_id, filters}` `[P0]`
- [ ] `POST /ingest/{source}` — webhook receiver for GitHub/Slack/Jira `[P0]`
- [ ] Auth middleware (Supabase JWT verification) `[P0]`
- [ ] RBAC at retrieval layer (filter chunks pre-rerank) `[P1]`
- [ ] Per-IP rate limiting (Upstash token bucket) `[P0]`
- [ ] Daily LLM budget cap (env var, kill-switch) `[P0]`
- [ ] Sentry integration `[P1]`
- [ ] Dockerfile binding `0.0.0.0:7860` for HF Spaces `[P0]`
- [ ] `README.md` in `backend/` with HF Spaces metadata frontmatter `[P0]`

---

## 4. Ingestion Connectors (`backend/app/connectors/`)
- [ ] `github.py` — OAuth, repo picker, webhook, PR + diff backfill `[P0]`
- [ ] `slack.py` — OAuth, channel picker, thread-aware chunker `[P0]`
- [ ] `jira.py` — ticket + comment ingest, link-to-commit `[P1]`
- [ ] `logs.py` — Loki/CloudWatch adapter, anomaly summarisation `[P1]`
- [ ] PII redaction (Microsoft Presidio) before embedding `[P0]`
- [ ] Celery in-process worker with retries + dead-letter queue `[P0]`
- [ ] Resumable backfill checkpoints `[P1]`

---

## 5. Data Layer
- [ ] Alembic migrations for `orgs`, `users`, `connectors`, `documents`, `chunks`, `queries`, `audit_log` `[P0]`
- [ ] pgvector HNSW index on `chunks.embedding` `[P0]`
- [ ] Postgres `tsvector` index for BM25 `[P0]`
- [ ] FK tables for graph relations (`commit_touches_service`, etc.) `[P1]`
- [ ] BGE-small-en-v1.5 embedder loaded at startup `[P0]`
- [ ] Semantic cache (Upstash Redis, cosine ≥ 0.95) `[P0]`

---

## 6. Frontend (`frontend/`)
- [ ] Next.js 14 + App Router + Tailwind + shadcn/ui `[P0]`
- [ ] Streaming chat page with SSE consumer `[P0]`
- [ ] Citation chips with click-to-expand source panel `[P0]`
- [ ] "Waking up" loader for HF Space cold-start (>3s first byte) `[P0]`
- [ ] Connector management screen `[P1]`
- [ ] Conversation history sidebar `[P1]`
- [ ] Quality dashboard (RAGAS trends) `[P1]`
- [ ] Cost dashboard `[P1]`
- [ ] Auth screens (Supabase Auth UI) `[P0]`
- [ ] `vercel.json` with rewrites to backend `[P0]`

---

## 7. Evaluation (`evaluation/`)
- [ ] Frozen test set: 50 hand-curated incident Qs with expected sources `[P0]`
- [ ] `metrics/` — Faithfulness, Answer Relevance, Context Precision (RAGAS) `[P0]`
- [ ] `metrics/hallucination.py` — claim-vs-source NLI check `[P1]`
- [ ] `metrics/latency.py` — first-token + final-token P50/P95 `[P0]`
- [ ] `metrics/cost.py` — per-query token + USD tally `[P0]`
- [ ] `runner.py` — CLI to run a suite against a deployed URL or local `[P0]`
- [ ] CI gate: fail PR if Faithfulness or Context Precision regress >5% `[P0]`
- [ ] Nightly cron run, results charted in admin dashboard `[P1]`

---

## 8. Observability & Trust
- [ ] Structured JSON logging with request IDs propagated through async hops `[P0]`
- [ ] LangSmith trace per query with one-click link from each answer `[P0]`
- [ ] Audit log (immutable, append-only, 90-day retention) `[P0]`
- [ ] Better Stack uptime monitor on `/healthz` `[P1]`
- [ ] SLO doc in README (95% availability, P95 first-token <2s warm) `[P1]`

---

## 9. Infra & Deployment
- [ ] HuggingFace Space (Docker SDK, CPU basic) for backend `[P0]`
- [ ] Vercel project for frontend, env vars wired `[P0]`
- [ ] Cloudflare Free in front of HF Space (DDoS + per-IP throttle) `[P1]`
- [ ] GitHub Actions: deploy on `main` push `[P0]`
- [ ] `RUNBOOK.md` covering 5 most likely demo failures `[P1]`
- [ ] Domain registered (~$12/year) `[P1]`

---

## 10. Launch
- [ ] Public sandbox seeded with synthetic "Tilt-Pay" dataset `[P0]`
- [ ] Landing page above-the-fold tells the 2 AM incident story `[P0]`
- [ ] 90-second narrated demo video `[P0]`
- [ ] LinkedIn + Show HN posts framed around MTTR, not RAG `[P1]`
- [ ] Feedback channel + v1.1 backlog `[P2]`

---

## 11. Post-Launch (Tier 3)
- [ ] Helm chart for self-hosted enterprise deploy `[P2]`
- [ ] Slack `/trace` slash command `[P2]`
- [ ] PagerDuty webhook → auto-triage summary `[P2]`
- [ ] Auto-generated post-mortem export `[P2]`
- [ ] Multi-tenant SaaS billing (Stripe) `[P2]`
- [ ] Confluence / Notion connectors `[P2]`
- [ ] Native MCP server exposing all tools `[P2]`

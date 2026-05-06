---
title: Trace-Graph API
emoji: 🔍
colorFrom: blue
colorTo: red
sdk: docker
app_port: 7860
pinned: false
---

# Trace-Graph Backend

FastAPI service powering the Trace-Graph agent loop. Deployed as a HuggingFace Docker Space.

## Endpoints
- `GET  /healthz` — liveness
- `GET  /readyz` — readiness (respects `KILL_SWITCH`)
- `POST /chat`   — SSE stream when `stream=true` (default), JSON otherwise

## Local
```bash
uvicorn app.main:app --reload --port 8000
```

## HF Spaces
Push this directory's parent (the monorepo root) so the Docker build can `COPY agents/ llm/ shared/`. The Space exposes `https://<user>-<space>.hf.space`. Configure all env vars from `.env.example` as Space Secrets.

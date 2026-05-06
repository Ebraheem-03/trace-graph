"""FastAPI entry point. Deployed as a Docker Space on HuggingFace (binds 0.0.0.0:7860)."""
from __future__ import annotations

import json
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from agents.orchestrator import answer, answer_stream
from shared.config import settings

app = FastAPI(title="Trace-Graph API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    query: str
    conversation_id: str | None = None
    filters: dict | None = None
    stream: bool = True


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "env": settings.env, "provider": settings.llm_provider}


@app.get("/readyz")
def readyz() -> dict:
    return {"ready": not settings.kill_switch}


@app.post("/chat")
async def chat(req: ChatRequest):
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="query is required")

    if not req.stream:
        result = answer(req.query, conversation_id=req.conversation_id)
        return result.model_dump()

    async def event_source() -> AsyncIterator[bytes]:
        for event in answer_stream(req.query, conversation_id=req.conversation_id):
            yield f"data: {json.dumps(event)}\n\n".encode()
        yield b"data: [DONE]\n\n"

    return StreamingResponse(event_source(), media_type="text/event-stream")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.port, log_level=settings.log_level)

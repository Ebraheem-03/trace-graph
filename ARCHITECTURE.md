# Architecture

Claude-style agent design for Trace-Graph. The runtime is built around three principles:

1. **The agent loop owns control flow.** Reason → Act → Observe, until a stop condition fires. No hidden state machines.
2. **Tools and skills are first-class, MCP-ready abstractions.** Tools have side effects + JSON-Schema. Skills are pure prompt strategies.
3. **The model interface is provider-agnostic.** Switching Groq → OpenAI → Gemini is a config change, not a refactor.

---

## 1. Agent Loop (`agents/loop.py`)

```python
def run(query: str, ctx: AgentContext) -> Answer:
    state = AgentState(query=query, memory=ctx.memory)
    for step in range(MAX_STEPS):
        # 1. REASON — model plans the next action
        plan = llm.tool_call(
            messages=state.to_messages(),
            tools=ctx.tools.schemas(),
            system=SYSTEM_PROMPT,
        )
        if plan.is_final:
            return assemble_answer(plan.content, state.observations)

        # 2. ACT — execute the chosen tool
        tool = ctx.tools.get(plan.tool_name)
        observation = tool.invoke(plan.tool_args)

        # 3. OBSERVE — record + update memory
        state.observe(plan, observation)
        ctx.memory.append(plan, observation)

    return assemble_answer(fallback_synthesis(state), state.observations)
```

**Stop conditions:**
- Model returns `final_answer` instead of a tool call
- `MAX_STEPS` (default 8) reached
- All rerank scores < 0.4 → refuse with grounded "insufficient evidence" message
- Budget cap exceeded → kill-switch returns degraded response

---

## 2. Tools (`agents/tools/`)

Every tool subclasses `Tool` and exposes a JSON-Schema. The schema doubles as:
- The function-call definition handed to the LLM
- The validation contract for `invoke`
- The MCP server descriptor when exposed externally

```python
class Tool(ABC):
    name: str
    description: str
    input_schema: dict  # JSON-Schema

    @abstractmethod
    def invoke(self, args: dict) -> ToolResult: ...
```

**Built-in tools:**

| Name                   | Purpose                                                     | Side effects        |
| ---------------------- | ----------------------------------------------------------- | ------------------- |
| `retrieve_hybrid`      | Dense (pgvector) + sparse (BM25) + RRF fusion → top-K       | Read-only           |
| `rerank`               | Cross-encoder (BGE-reranker-base) scoring + filter          | CPU compute         |
| `query_graph`          | Traverse FK relations (commit↔ticket↔thread↔log-window)     | Read-only           |
| `summarise_log_window` | Anomaly detection over time window + LLM summary            | LLM call, cached    |
| `cite`                 | Map answer claims → source IDs, emit citation chips         | Pure                |

**MCP-readiness.** The `ToolRegistry` can mount external MCP servers as additional tools. Adding a Confluence MCP server is one line in `orchestrator.py` — no agent code changes.

---

## 3. Skills (`agents/skills/`)

Skills are **pure prompt strategies** — no I/O. They take input, call the LLM, return structured output. Composable inside tools or directly in the loop.

| Skill                  | Input               | Output                          |
| ---------------------- | ------------------- | ------------------------------- |
| `multi_query_rewrite`  | original query      | 3–5 query variants              |
| `hyde_draft`           | original query      | hypothetical answer (for embed) |
| `groundedness_check`   | answer + sources    | `{is_grounded: bool, gaps: []}` |
| `intent_classify`      | query               | `{type, scope, urgency}`        |

Skills are versioned (`skills/multi_query.v2.py`) so prompt changes can be A/B-tested via the eval harness.

---

## 4. Model Interface (`llm/`)

Every provider implements `BaseLLMClient`:

```python
class BaseLLMClient(ABC):
    def chat(self, messages, **opts) -> ChatResponse: ...
    def chat_stream(self, messages, **opts) -> Iterator[Chunk]: ...
    def structured(self, messages, schema, **opts) -> dict: ...
    def tool_call(self, messages, tools, **opts) -> ToolCallResponse: ...
```

Provider selection is one of:
```python
client = get_client()                       # reads LLM_PROVIDER env var
client = get_client("openai")               # explicit
client = get_client("gemini", model="gemini-2.0-flash")
```

**Provider matrix:**

| Provider | SDK              | Default model            | Tool-calling | Streaming | Cost (portfolio) |
| -------- | ---------------- | ------------------------ | ------------ | --------- | ---------------- |
| Groq     | `groq` (OpenAI-compat) | `llama-3.3-70b-versatile` | ✅           | ✅        | $0 (free tier)   |
| OpenAI   | `openai`         | `gpt-4o-mini`            | ✅           | ✅        | ~$5/mo           |
| Gemini   | `google-genai`   | `gemini-2.0-flash`       | ✅           | ✅        | $0 (free tier)   |

All adapters normalise to the same `Message` / `ToolCall` / `Chunk` schemas in `shared/schemas.py`. Provider-parity is enforced by contract tests.

---

## 5. Memory & Context (`agents/memory.py`)

Two-tier memory, both opt-in per request:

- **Short-term (conversation memory):** Last N turns kept in full. Used for follow-ups like "show me the diff that introduced this."
- **Long-term (Case File):** When a conversation is "saved as a case," the agent runs a summarisation skill and stores the result in Postgres. Future related queries retrieve the case-file summary and link it as evidence.

Context-window management:
- Hard cap on tool-output bytes injected per step (default 8 KB)
- Old observations are summarised into a 200-token recap before the next reason step
- Memory is always retrievable but never auto-injected; the model must `query_memory` explicitly

---

## 6. Separation of Concerns

```
┌──────────────────────────────────────────────────────────┐
│  ORCHESTRATION   (agents/orchestrator.py)                │
│   - Guardrails, cache, RBAC, budget, final assembly      │
├──────────────────────────────────────────────────────────┤
│  AGENT LOOP      (agents/loop.py)                        │
│   - Reason → Act → Observe, stop conditions              │
├──────────────────────────────────────────────────────────┤
│  TOOLS           (agents/tools/)        SKILLS (agents/skills/)│
│   - Side-effectful, schema'd            - Pure prompts   │
├──────────────────────────────────────────────────────────┤
│  MODEL INTERFACE (llm/)                                  │
│   - Provider-agnostic chat / structured / tool_call      │
├──────────────────────────────────────────────────────────┤
│  DATA / RAG      (backend/app/store/, embeddings, graph) │
└──────────────────────────────────────────────────────────┘
```

A change at one layer never reaches across two boundaries. New connector? Touches data + tools only. New provider? Touches `llm/` only. New stop condition? Touches `loop.py` only.

---

## 7. Evaluation Hook

Every agent run emits a `TraceRecord` (query, plan steps, tool I/O, final answer, citations, latency, cost). The eval pipeline (`evaluation/`) consumes these to compute Faithfulness / Answer Relevance / Context Precision (RAGAS). CI fails any PR that regresses these >5% on the frozen test set.

---

## 8. MCP Roadmap

Tier 3 ships an MCP server in front of the tool registry, so external clients (Claude Desktop, IDE plugins) can call Trace-Graph tools directly. Because every internal tool already speaks JSON-Schema, the MCP server is a thin adapter — no business-logic duplication.

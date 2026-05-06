# Claude Design Prompt — Trace-Graph Frontend Prototype

Paste the prompt below into Claude Design (or any high-quality UI generation surface). It is structured for **iterative refinement**, not one-shot generation — start with the prompt, then iterate on individual screens using the suggested follow-ups at the bottom.

---

## The Prompt

> **Build a high-fidelity React + Tailwind prototype for Trace-Graph: a conversational post-mortem engine for SREs and senior engineers.**
>
> ### Product context
> Trace-Graph answers incident questions ("Why is checkout returning 500s in the last hour?") by retrieving evidence from Git, Slack, Jira, and logs, then streaming a sourced answer with inline citations. The user is an on-call SRE at 2 AM — every UI decision must reduce cognitive load and surface trust signals.
>
> ### UX intent
> - **Calm, factual, investigator-grade.** Not playful. Not corporate-bland. Closer to Linear or Vercel than Slack.
> - **Trust over speed-of-typing.** Citations and source provenance are visually equal in weight to the answer text.
> - **Streaming-first.** Every long operation (answer generation, ingestion backfill) shows progressive feedback, never spinners alone.
> - **Density without clutter.** Senior engineers want information density. No oversized hero text, no decorative illustrations.
>
> ### Visual direction
> - **Palette:** Deep Investigator Blue `#1F4E79` (primary), Evidence Red `#C00000` (critical / refusals), Paper White `#FAFAFA` (canvas), Notebook Grey `#595959` (secondary text). Dark mode is the default; light mode is a toggle.
> - **Typography:** Inter for UI, JetBrains Mono for code/log/citation IDs, Source Serif for marketing pages only.
> - **Iconography:** Lucide. Outline weight 1.5. No filled icons except for status pills.
> - **Motion:** Subtle. 150 ms ease-out for hover; 250 ms slide for panels; no bounce, no parallax.
> - **Density:** Default to shadcn/ui `sm` size; tables use 36 px row height.
>
> ### Layout structure (3-column)
>
> ```
> ┌──────────┬─────────────────────────────────┬──────────────────┐
> │ Sidebar  │  Main: Conversation             │ Source panel     │
> │ 240px    │  flex-1                         │ 360px (slide-in) │
> │          │                                 │                  │
> │ Convos   │  ┌─────────────────────────┐    │  PR #4421        │
> │ Sources  │  │ Q: Why is checkout 500? │    │  ─────────────   │
> │ Settings │  └─────────────────────────┘    │  diff preview    │
> │          │                                 │                  │
> │ ─────    │  Answer streams here…           │  Slack thread    │
> │ Quality  │  with [PR #4421] [#incidents]   │  ─────────────   │
> │ Cost     │  inline citation chips that     │  message context │
> │          │  open the right panel           │                  │
> └──────────┴─────────────────────────────────┴──────────────────┘
> ```
>
> ### Components to design
> 1. **Conversation thread** — user message bubble (right-aligned, no chrome), assistant message (full-width, monospace citation chips inline). Stream tokens character-by-character with a 1px blinking caret.
> 2. **Citation chip** — `[PR #4421]`, `[#incidents · May 2]`, `[log:checkout · 02:14]`. Pill shape, monospace, source-type icon prefix. Hover shows a tooltip with first 200 chars; click opens the right panel.
> 3. **Source panel (right)** — slide-in 360 px panel showing the full source. Tabs at top if multiple sources are pinned. Includes "open in Github/Slack/Jira" deep link.
> 4. **Composer** — single textarea with auto-resize, ⌘↵ to send. Below it: filter chips (`env: prod`, `service: checkout`, `since: 1h`) that the user can toggle before sending.
> 5. **Refusal state** — when the agent refuses ("I don't have enough evidence…"), use Evidence Red border-left + a "show me what you found anyway" expandable section.
> 6. **Cold-start loader** — full-screen state for HF Space waking up: "Trace-Graph is waking up — investigators are putting on their coats…" with a progress shimmer. Disappears the moment first byte arrives.
> 7. **Connector setup screen** — list of source types as cards (GitHub, Slack, Jira, Logs). Each card shows status (connected / disconnected / syncing), last sync timestamp, repo/channel count.
> 8. **Quality dashboard** — three sparkline cards (Faithfulness, Answer Relevance, Context Precision) with 30-day trend. Below: a table of the worst-performing recent queries with click-through to their LangSmith trace.
> 9. **Cost dashboard** — stacked bar chart (LLM / embedding / vector / infra) by week. Toggle for "by team" once RBAC is live.
> 10. **Settings → Provider** — radio group for LLM provider (Groq · OpenAI · Gemini) with cost-per-1k-tokens and free-tier limits shown next to each.
>
> ### Interaction patterns
> - **Keyboard-first.** ⌘K opens command palette (jump to conversation, switch source, toggle dark mode). ⌘↵ sends. Esc closes panels.
> - **Optimistic streaming.** As the agent's `act` step runs, surface a small subtle status line ("retrieving from 3 sources…", "reranking 20 candidates…") that disappears once the first answer token arrives.
> - **Citation-first reading.** Hovering any citation chip dims the rest of the answer to 40% opacity, focusing attention on the cited claim. Click pins the source.
> - **No modals for primary flows.** Everything is a panel or inline. Modals only for destructive actions (disconnect source, delete conversation).
> - **Empty states tell the brand story.** Empty conversation list: "No investigations yet. Ask your first question." Empty connectors: "No witnesses interviewed yet."
>
> ### Constraints
> - Use **shadcn/ui** primitives. Don't reinvent buttons, dialogs, or tables.
> - Tailwind only — no styled-components, no emotion.
> - Prefer **Server Components** where possible; only mark `'use client'` for the composer, citation hover, and panel toggle.
> - Streaming uses **EventSource** against `POST /chat` (SSE).
> - Mobile is a **read-only** experience for v1; the composer is desktop-first.
>
> ### Deliverables
> 1. `app/(chat)/page.tsx` — main conversation view (3-column layout)
> 2. `components/citation-chip.tsx`
> 3. `components/source-panel.tsx`
> 4. `components/composer.tsx` with filter chips
> 5. `components/cold-start-loader.tsx`
> 6. `app/connectors/page.tsx`
> 7. `app/dashboard/quality/page.tsx` and `app/dashboard/cost/page.tsx`
> 8. `app/settings/provider/page.tsx`
> 9. A `tokens.css` file capturing the palette + spacing scale as CSS variables
>
> Generate one screen at a time, starting with the main conversation view. Show me the design tokens first so I can lock the palette before we build components.

---

## Iterative Refinement Prompts

After the first pass, refine with these targeted follow-ups (one per turn):

1. *"Tighten the citation chip — it currently looks like a tag. Make it feel like a footnote: smaller, monospaced, with a leading icon for the source type."*
2. *"The streaming caret is too distracting. Use a subtle pulse on the last word instead."*
3. *"The source panel feels disconnected from the answer. Add a thin coloured rail on the left edge of the panel that matches the citation chip's source-type colour."*
4. *"The cold-start loader breaks tone — the copy is too cute. Keep the metaphor but dial it down 50%."*
5. *"Quality dashboard is too marketing-bright. Strip the gradients; use single hairlines for the sparklines."*
6. *"Add a refusal state mock. The agent says: 'I don't have enough evidence to answer confidently — here's what I found.' Then 3 weak-confidence citations below."*

---

## Design Review Checklist

Before promoting any screen to `frontend/`:

- [ ] Renders correctly at 1280, 1440, and 1920 px wide
- [ ] Dark mode and light mode both pass WCAG AA contrast
- [ ] All interactive elements have keyboard equivalents
- [ ] No layout shift during streaming
- [ ] Citation chip → source panel round-trip is < 100 ms
- [ ] Empty states are present for every list view
- [ ] Refusal state is visually distinguishable from a normal answer at a glance

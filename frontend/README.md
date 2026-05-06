# Trace-Graph Frontend

Next.js 14 (App Router) + Tailwind + shadcn/ui. Deployed to **Vercel**.

## Bootstrap

```bash
npx create-next-app@latest . --ts --tailwind --app --src-dir --eslint --import-alias "@/*"
npx shadcn@latest init
npx shadcn@latest add button card input dialog tabs scroll-area
npm install eventsource-parser lucide-react
```

## Env

```bash
NEXT_PUBLIC_API_URL=https://<your-hf-space>.hf.space
NEXT_PUBLIC_SUPABASE_URL=...
NEXT_PUBLIC_SUPABASE_ANON_KEY=...
```

## Designing the UI
The full UX spec + Claude Design prompt lives in [`docs/CLAUDE_DESIGN_PROMPT.md`](../docs/CLAUDE_DESIGN_PROMPT.md). Generate components there iteratively, then drop them into `src/`.

## Streaming consumer (sketch)
```ts
const res = await fetch(`${API}/chat`, {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({ query, stream: true }),
});
const reader = res.body!.getReader();
// parse SSE events: data: {...}\n\n
```

## Deploy
Push to GitHub → import in Vercel → set env vars → done. Vercel auto-deploys on every `main` push.

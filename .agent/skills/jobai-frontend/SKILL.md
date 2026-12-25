---
name: jobai-frontend
description: Engineering and UI craft standards for the JobAI React 18 + TypeScript + Vite frontend (Operate mode, impeccable craft-floor, WCAG AA).
---

# JobAI Frontend Engineering Skill

## Standards
1. **Mode: Operate** — optimize for scanability, restraint, and task speed. No decorative gradients, no eyebrows/kickers above headings, no emoji standing in for icons (`lucide-react` only).
2. **Strict TypeScript:** Zero `any` in public props/API types (`src/lib/types.ts`). Model loading/error/empty/success states explicitly.
3. **States & Recovery:** Use skeleton cards (not centered spinners) for job-list loading; give empty states a clear recovery action (e.g. "Reset filters").
4. **Browser Surface Polish:** Theme `::selection`, `caret-color`, `:focus-visible`, `text-underline-offset`, and `font-variant-numeric: tabular-nums` on stats/scores/dates.
5. **Security & A11y:** Never use `dangerouslySetInnerHTML`; validate external links via `safeHttpUrl()`; keep explicit image dimensions/aspect ratios to prevent CLS; verify `npm run typecheck` and `npm run build` after every edit.

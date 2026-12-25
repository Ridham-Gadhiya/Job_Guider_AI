# DESIGN_SYSTEM.md — UI Visual & Interaction Standards

## Aesthetic Direction
Clean, high-contrast **editorial-dark engineering workspace** (restrained, sharp, zero generic neon rainbow glow or cluttered emojis). Inspired by Linear / Vercel / Raycast developer tools.

## Color Tokens (CSS Custom Properties)
- `--bg-canvas`: `#0B0D10`
- `--bg-surface`: `#12161C`
- `--bg-elevated`: `#181D25`
- `--border-subtle`: `#242B35`
- `--border-strong`: `#323C4A`
- `--text-primary`: `#F1F5F9`
- `--text-secondary`: `#94A3B8`
- `--text-muted`: `#64748B`
- `--accent`: `#3B82F6` (refined engineering blue)
- `--accent-hover`: `#2563EB`
- `--success`: `#10B981`
- `--warning`: `#F59E0B`
- `--danger`: `#EF4444`

## Typography & Spacing
- Font stack: `'Inter', system-ui, -apple-system, sans-serif` (body/UI) + `'JetBrains Mono', ui-monospace, monospace` (metadata/scores).
- Consistent 4px spacing scale (`4, 8, 12, 16, 20, 24, 32, 48`).
- Border radius: `8px` controls, `12px` cards, `999px` badges.

## Component & Accessibility Standards
- Every page supports **loading**, **empty**, **error**, and **success** states.
- Safe DOM rendering (`textContent` / `escapeHTML`) everywhere — zero raw `innerHTML` for untrusted data.
- Responsive breakpoints: mobile (`<640px`), tablet (`640–1024px`), desktop (`>1024px`).
- Accessible keyboard navigation, visible `:focus-visible` outlines, semantic landmarks (`<header>`, `<nav>`, `<main>`, `<section>`), `aria-label` on icon buttons, WCAG AA contrast.
- Zero fake stats or placeholder activity data.

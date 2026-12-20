# W5 ReUI self-check

Changed UI files: `frontend/src/App.tsx`, `frontend/tests/phase2-dashboard.spec.ts`.

- C1 motion scan: no custom transitions, bounce, `will-change`, hover/tap animation, or scale-zero hits.
- C2 motion scale scan: no duration, easing, or stagger hits.
- C3 state-color scan: no raw red/green/etc. palette tokens for state; semantic badges (`secondary`, `warning-light`, `destructive-light`, `outline`).
- C4 structure scan: no hand-built HTML table, native select, fixed modal overlay, `framer-motion`, `Math.random`, `Date.now`, or `asChild` hits. Data grid uses `@reui/data-grid`, panels use `@reui/frame`, stat cards use `@/components/ui/card`.
- Heatmap display precision: cells show 3 visible decimals (`score.toFixed(3)`). The exact 8-decimal value is provided in the native tooltip (`title={score.toFixed(8)}`) and accessible label (`aria-label`).
- Lint: `pnpm --dir frontend run lint` exits successfully with 49 warnings, matching `evidence/sprint2/frontend-lint-baseline.log` exactly. Zero warnings in `src/App.tsx`. The previously reported `react(set-state-in-effect)` warning was resolved by deriving `matrixState` during render and using `useState` without synchronous effect updates.
- Responsive design: The 390px Playwright test passes (`max(document.documentElement.scrollWidth, document.body.scrollWidth) <= 390`). The score matrix and retrieved fixture records tables scroll horizontally inside their respective containers without horizontal document overflow.
- Screenshots: Captured at 1440px (`docs/evidence/phase2-dashboard-1440-three-decimal.png` and `docs/evidence/phase2-dashboard-1440.png`) and 390px (`docs/evidence/phase2-dashboard-390-three-decimal.png` and `docs/evidence/phase2-dashboard-390.png`). Both have been visually inspected.

---
applyTo: "app/**,components/**,lib/**"
---

# Next.js Marketplace Instructions

- Read `DESIGN.md` and `MOTION.md` before changing any layout, color token, typography, card, install tab, copy action, or animation.
- Keep `next.config.mjs` compatible with static export (`output: "export"`, `trailingSlash: true`, `images.unoptimized: true`).
- Derive all skill routes, catalog metadata, and structured JSON-LD data from `lib/skills.js` rather than hard-coding skill names.
- Never introduce `transition: all`, hot-path layout animations, nested scrollbars, or horizontal overflow at `360px`, `390px`, `430px`, tablet, or desktop widths.
- Verify with `npm run build` and inspect generated HTML and JSON-LD output in `out/`.

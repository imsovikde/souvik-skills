# Visual tokens, hallmark alignment, and anti-AI-slop rules

Visual assets represent a repository across README previews, GitHub link unfurls, search social cards, and docs hubs. Every banner, lockup, and `1280x640` Social Preview PNG must lock onto the project's actual design language rather than generating default AI gradients.

## Mandatory Antigravity skill coordination

When running in an environment that has companion UI skills installed (for example under `~/.gemini/config/skills/`, `~/.agents/skills/`, or repository `.agents/skills/`):

1. Read `hallmark/SKILL.md` (and its visual/imagery references) for layout geometry, focal framing, typography contrast, and safe margins.
2. Read `design-taste-frontend/SKILL.md` (or `frontend-design/SKILL.md`) for deliberate spacing, surface restraint, stroke weights, and taste rejection checks.
3. Extract existing colors and type scales first with `python scripts/audit_visual_tokens.py <repo_root> --extract` before choosing any fill color.

## Five-tier design-token extraction order

Pick tokens from the highest tier available in the repository:

1. Explicit design documentation (`DESIGN.md`, `design-tokens.json`, `tokens.json`).
2. CSS or preprocessor custom properties (`:root`, `[data-theme="dark"]`, `@theme`, `globals.css`, `variables.scss`).
3. UI framework theme configuration (`tailwind.config.*`, WordPress `theme.json`, Android `Theme.kt`, Flutter `ThemeData`, SwiftUI `Color` assets).
4. Verified existing project screenshots or marketing graphics already checked into the repo.
5. Neutral monochrome-first fallback paired with one restrained chromatic accent (`--bg: #fafafa` / `--surface: #ffffff` / `--ink: #111318` / `--accent: #0f62fe` on light; `--bg: #0c0f14` / `--surface: #141923` / `--ink: #f1f5f9` / `--accent: #38bdf8` on dark) when the repository is a headless CLI or library with no visual theme.

## Hard AI-slop bans for previews and SVGs

Reject any banner, HTML card, or SVG mockup containing:

- Stock purple/indigo/fuchsia SaaS gradients (`#6366f1`, `#8b5cf6`, `#a855f7`, `#7c3aed`, `#4f46e5`, `#ec4899`) unless explicitly defined in Tier 1-3 project tokens.
- Unrequested warm cream `#f6efe4` paired with brass/gold `#a3843c` templates when the target project uses another palette.
- Fake macOS traffic-light dots (`#ff5f56`, `#ffbd2e`, `#27c93f`) around non-desktop banners unless the repository specifically depicts a native terminal or macOS window mockup.
- Pure `#000000` black or `#ffffff` white body text over flat boxes when project tokens use tinted ink/surface values.
- Unreadable micro-text below `14px` in `1280x640` cards, clipped badges, heavy stacked blurs, or multi-stop neon glows around containers.

## Dual-theme README `<picture>` pattern

Transparent dark-ink SVGs disappear on GitHub dark theme, and transparent white-ink SVGs disappear on GitHub light theme. Always render dedicated light and dark variants (either transparent theme-tuned artwork or card-backed SVGs) and pair them in `README.md`:

```html
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/hero-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/hero-light.svg" />
    <img alt="<Project> banner" src="./assets/hero-light.svg" width="820" />
  </picture>
</p>
```

Keep image sizes responsive (`width="820"` max or `100%` within clean aspect bounds) and render Social Preview PNGs (`social-preview.png` or `public/og-image.png`) at exact `1280x640` pixels (`2:1` aspect ratio, `64px` outer safe padding, `< 1 MB` binary size) using `scripts/build_preview_html.py --render-png` when local headless Chromium or Edge is available, then confirm PNG headers via `scripts/audit_visual_tokens.py --check-assets`.

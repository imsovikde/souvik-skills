---
name: gh-max
description: "Audit and maximize every GitHub repository surface across Code, Issues, Pull requests, Agents, Actions, Projects, Wiki, Discussions, Security and quality, About, Topics, and Companion Gists with AEO-first docs, token-locked anti-slop visuals, and honest checks."
---

# GH Max: Maximize every GitHub repository surface

Configure every GitHub surface (`Code`, `Issues`, `Pull requests`, `Agents`, `Actions`, `Projects`, `Wiki`, `Discussions`, `Security and quality`, `About`, `Topics`, and `Companion Gists`) using verified project facts, AEO-first structure, and token-locked visuals.

Work from verified filesystem and `gh` CLI outputs only. Never fabricate metrics, badges, download counts, citations, stars, or passing checks, and never add hidden text, keyword stuffing, cloaked links, or bot-like gist spam that can trigger GitHub Trust and Safety filters.

## When to invoke companion skills first

Before authoring visual previews, long-form prose, or interactive questions in harnesses that install Antigravity skills, check for and read these `SKILL.md` files on disk first rather than guessing their rules from memory:

1. Visual direction and taste: load `hallmark` and `design-taste-frontend` (or `frontend-design` when `design-taste-frontend` is absent) before generating README Hero banners or the `1280x640` Social Preview PNG.
2. Prose editing: load `humanizer` before drafting `README.md`, `CONTRIBUTING.md`, `Wiki` pages, `Discussions` seeds, `About` text, or pull request descriptions.
3. Discovery and inspection: load `grilling` to resolve ambiguous maintainer preferences cleanly, `reverse-engineer-anything` when studying shipped artifacts or peer layouts, Context7 tools for up-to-date schema syntax, and `second-brain` memory tools when recording or reading repository history.

When a sibling skill is absent in the current agent runtime, follow the distilled contracts in [references/visual-tokens-and-hallmark.md](references/visual-tokens-and-hallmark.md) and validate outputs with the bundled Python scripts under `scripts/`.

## Phase 1: Reconnaissance and adaptive interview

Inspect local and remote state before proposing changes or asking questions.

1. Run the surface audit script against the target repository:
   ```bash
   python scripts/audit_repo_surfaces.py <repo_root> --json
   ```
2. Query live GitHub capabilities when `gh` authentication is available:
   - Account type and repo metadata: `gh api repos/{owner}/{repo} --jq '{owner_type: .owner.type, default_branch, has_wiki, has_discussions, has_projects, homepage, description, topics}'`
   - Token scopes: `gh auth status` (note whether `project` and `read:project` scopes exist before calling `gh project create`)
   - CodeQL Default Setup state: `gh api repos/{owner}/{repo}/code-scanning/default-setup`
   - Wiki git initialization probe: `git ls-remote https://github.com/{owner}/{repo}.wiki.git` (`exit 128` means the Wiki has never had its initial Web UI page created)
3. Ask the maintainer only what cannot be read from the repo (such as funding handles in `.github/FUNDING.yml`, preferred author metadata for `CITATION.cff`, maintainer approval before creating public Gists or seeding Discussions, and whether to configure Projects v2 or Org Custom Properties).

Consult [references/surface-capability-matrix.md](references/surface-capability-matrix.md) whenever an API call returns `403`, `404`, `422`, or `exit 128`.

## Phase 2: Design token lock and anti-slop visuals

Extract the project's actual visual grammar before rendering any banner, diagram, or Social Preview image (`social-preview.png`).

1. Run the token extractor:
   ```bash
   python scripts/audit_visual_tokens.py <repo_root> --extract
   ```
   Follow the five-tier priority order: `DESIGN.md` / token JSON, CSS `:root` + `[data-theme="dark"]`, UI framework themes (`tailwind`, `theme.json`, Jetpack Compose, SwiftUI, Flutter), verified project screenshots, or a restraint-first light/dark neutral fallback.
2. Render token-locked HTML previews (`hero-light.html`, `hero-dark.html`, and `1280x640` `social-preview.html`) and optionally export headless Chromium PNG screenshots:
   ```bash
   python scripts/build_preview_html.py --repo <repo_root> --title "<Name>" --tagline "<One-line answer>" --command "<install command>" --out-dir <output_dir> --render-png
   ```
3. Audit every generated HTML, SVG, CSS, and PNG asset for AI-slop tokens and PNG dimensions:
   ```bash
   python scripts/audit_visual_tokens.py <repo_root> --check-assets <output_dir>
   ```
   Confirm zero unrequested purple/indigo SaaS gradients, zero raw `#000000` / `#ffffff` mismatches when the project uses tinted surfaces, zero unrequested fake macOS traffic-light chrome dots, clean `<= 1 MB` PNG payloads, and dual-theme README `<picture>` pairs (`#gh-dark-mode-only` and `#gh-light-mode-only`).

Detailed rules live in [references/visual-tokens-and-hallmark.md](references/visual-tokens-and-hallmark.md).

## Phase 3: Surface configuration across GitHub tabs

Apply improvements systematically across every repository surface. Templates in `assets/` provide tested starting baselines.

### Code, AEO, SEO, Citations, and Funding

- Lead `README.md` with `<picture>` theme-aware hero artwork, centered H1, clean badge row (capped at 4 to 6 real badges), and an answer-first summary blockquote (`35` to `65` words naming what the project is, who uses it, primary runtime, and license).
- Phrase major README sections as direct user questions (`## Why use ...?`, `## How do I install ...?`) with runnable code blocks and minimal prose. Keep JSON-LD (`<script type="application/ld+json">`) on companion Docs or Pages websites rather than raw `<script>` tags inside GitHub Markdown.
- Publish `llms.txt` (curated Markdown index under `llmstxt.org` rules) and `llms-full.txt` alongside `public/llms*.txt` when a static web app hosts docs.
- Keep `LICENSE` verbatim OSI or FSF text with no custom header lines so GitHub `licensee` avoids `NOASSERTION`.
- Add `CITATION.cff` (`cff-version: 1.2.0` from [assets/CITATION.template.cff](assets/CITATION.template.cff)) so GitHub renders the sidebar `Cite this repository` modal, plus `.github/FUNDING.yml`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `SECURITY.md`, `SUPPORT.md`, and `.github/CODEOWNERS`.

Review [references/aeo-seo-and-discovery.md](references/aeo-seo-and-discovery.md) before finalizing metadata.

### Issues, Pull requests, Agents, Actions, Security and quality

- Add structured YAML Issue Forms (`.github/ISSUE_TEMPLATE/bug_report.yml`, `feature_request.yml`, `config.yml`) and `.github/PULL_REQUEST_TEMPLATE.md`.
- Populate the `Agents` tab: `.github/copilot-instructions.md` ([assets/copilot-instructions.template.md](assets/copilot-instructions.template.md)), file-scoped `.github/instructions/*.instructions.md`, and specialized `.github/agents/*.agent.md` profiles alongside concise `AGENTS.md` / `CLAUDE.md` pointers.
- Pin GitHub Actions by SHA or vetted major version tags, declare top-level least-privilege `permissions:`, include `github/codeql-action@v4`, `actions/dependency-review-action@v4`, `actions/attest@v4` (when publishing artifacts), and `.github/dependabot.yml`.
- Disable conflicting CodeQL Default Setup via `PATCH /repos/{owner}/{repo}/code-scanning/default-setup` (`{"state":"not-configured"}`) before pushing an Advanced `.github/workflows/codeql.yml` workflow. Enable Secret Scanning and Push Protection, and flag `Code quality` and `Custom properties` as Organization-only when running on a personal account.

Review [references/security-copilot-and-actions.md](references/security-copilot-and-actions.md) for starter YAML blocks.

### Wiki, Discussions, Projects, About, Topics, and Companion Gists

- Keep a versioned `docs/wiki/` directory synced cleanly with `Home.md` (including Mermaid architecture diagram) and task-focused pages. Push to `<repo>.wiki.git` only after `git ls-remote` succeeds; otherwise provide the one-click Web UI step to create the initial page.
- Add `.github/DISCUSSION_TEMPLATE/*.yml`, query Discussion category IDs via GraphQL, and seed initial Q&A or Show and Tell posts cleanly. Report pinning and polls as manual Web UI actions since GitHub GraphQL does not expose `pinDiscussion` or `createDiscussionPoll`.
- Create Projects v2 roadmaps only after verifying `project` and `read:project` token scopes.
- With maintainer consent, publish two focused public Companion Gists (Quickstart script and minimal Starter config) linking back to the repository with zero spam cloning.
- Set repository About (`<= 350` characters, direct factual summary), Homepage URL, and up to `20` valid topics matching `^[a-z0-9][a-z0-9-]{0,49}$` via `gh repo edit`.

## Phase 4: Copy linting, verification, and honest handoff

Run all verification scripts before summarizing results:

```bash
python scripts/lint_github_copy.py <repo_root> --about "<about_text>" --topics "<topic1,topic2>"
python scripts/audit_repo_surfaces.py <repo_root>
```

Confirm every file created or modified on disk by reading it back, report exact command exit codes and raw counts, and close with three explicit lists: **Verified**, **Unverified**, and **Manual Web UI Actions** (such as uploading `social-preview.png` under Settings -> General -> Social preview, creating the first Wiki page if `.wiki.git` was empty, or pinning initial Discussions).

## Skill resources

- [references/surface-capability-matrix.md](references/surface-capability-matrix.md): GitHub REST, GraphQL, CLI, and account-type limits
- [references/aeo-seo-and-discovery.md](references/aeo-seo-and-discovery.md): AEO, SEO, `llms.txt`, Citations, Funding, and Companion Gists
- [references/visual-tokens-and-hallmark.md](references/visual-tokens-and-hallmark.md): Token extraction, `hallmark` + `design-taste-frontend` pipeline, and AI-slop bans
- [references/security-copilot-and-actions.md](references/security-copilot-and-actions.md): CodeQL, Push Protection, attestations, and Copilot customization
- [assets/README-structure.template.md](assets/README-structure.template.md): Dual-theme AEO README baseline
- [assets/CITATION.template.cff](assets/CITATION.template.cff): Clean CFF 1.2.0 metadata starter
- [assets/copilot-instructions.template.md](assets/copilot-instructions.template.md): Baseline `.github/copilot-instructions.md`
- `scripts/audit_repo_surfaces.py`, `scripts/audit_visual_tokens.py`, `scripts/build_preview_html.py`, `scripts/lint_github_copy.py`, `scripts/test_gh_max.py`

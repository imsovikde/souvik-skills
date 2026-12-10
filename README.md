# Souvik Skills

Install 33 self-contained AI agent skills across Claude Code, OpenAI Codex, Cursor, Gemini CLI, OpenCode, Antigravity, and GitHub Copilot with one CLI.

[![CI](https://github.com/imsovikde/souvik-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/imsovikde/souvik-skills/actions/workflows/ci.yml)
[![CodeQL](https://github.com/imsovikde/souvik-skills/actions/workflows/codeql.yml/badge.svg)](https://github.com/imsovikde/souvik-skills/actions/workflows/codeql.yml)
[![npm version](https://img.shields.io/npm/v/%40imsovikde%2Fskills)](https://www.npmjs.com/package/@imsovikde/skills)
[![npm downloads](https://img.shields.io/npm/dm/%40imsovikde%2Fskills)](https://www.npmjs.com/package/@imsovikde/skills)
[![GitHub stars](https://img.shields.io/github/stars/imsovikde/souvik-skills?style=social)](https://github.com/imsovikde/souvik-skills/stargazers)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[Website](https://souvik-skills.vercel.app) · [Skills](https://souvik-skills.vercel.app/skills) · [Quickstart](#how-do-i-install-and-run-a-skill-in-under-60-seconds) · [Wiki](https://github.com/imsovikde/souvik-skills/wiki) · [Discussions](https://github.com/imsovikde/souvik-skills/discussions) · [Releases](https://github.com/imsovikde/souvik-skills/releases) · [Sponsor](https://github.com/sponsors/imsovikde) · [Security](SECURITY.md)

## What is Souvik Skills?

Souvik Skills is a public catalog of 33 modular AI agent skills built around the `SKILL.md` standard and maintained by [Souvik Dey](https://github.com/imsovikde). Developers and coding agents install individual skills or the full catalog into Claude Code, OpenAI Codex, Cursor, Gemini CLI, OpenCode, Antigravity, and GitHub Copilot without embedded analytics or tracking beacons. Each skill folder carries its own `SKILL.md` instructions, `agents/openai.yaml` metadata, `.claude-plugin/plugin.json` manifest, independent SemVer history, and optional deterministic scripts or references.

Machine-readable indexes are published at [`llms.txt`](llms.txt) and [`llms-full.txt`](llms-full.txt), and citation metadata lives in [`CITATION.cff`](CITATION.cff).

## How do I install and run a skill in under 60 seconds?

Prerequisites are Node.js `>= 20.9.0` for the CLI and static site, plus Python `3.12+` for Python-backed skills (OCR, PDF processing, music score conversion, exam prediction, PR orchestration, and RTI workflows). Replace `<skill-name>` with any folder under `skills/`, and replace `<agent>` with `claude-code`, `codex`, `cursor`, `gemini-cli`, `opencode`, `antigravity`, or `github-copilot`.

```bash
# 1. List all 33 packaged skills and their independent versions
npx -y @imsovikde/skills list

# 2. Install one skill into the current project (cross-agent CLI)
npx -y skills add imsovikde/souvik-skills --skill gh-ready --agent codex

# 3. Install all 33 skills into Codex (~/.codex/skills or $CODEX_HOME/skills)
npx -y @imsovikde/skills install all
```

Copyable quickstart snippet gist: [souvik-skills-quickstart.sh](https://gist.github.com/imsovikde/ec3045388caec01b6a0a2a42705a6738).

```mermaid
flowchart LR
  S["skills/<name>/ (SKILL.md + agents/openai.yaml + plugin.json)"] --> CLI["@imsovikde/skills & npx skills"]
  S --> MKT["marketplace.json & codex-plugin.json"]
  S --> WEB["Next.js Export (Vercel + Cloudflare Pages)"]
  CLI --> AG["Claude Code · Codex · Cursor · Gemini CLI · Antigravity · OpenCode · Copilot"]
  MKT --> AG
```

> [!IMPORTANT]
> Authorized scope and intended use: Skills that automate browser diagnostics (`browser-triage`), global IDE installs (`agy-skill-installer`), WordPress REST and WP-CLI writes (`wpcraft`), public media probing (`universal-video-downloader`), git history isolation (`delink-github`), exam forecasting (`exam-predictor`, `cbse-exam-predictor`), or Indian statutory drafting (`indian-legal-verification`, `financial-rti-filer`, `cic-second-appeal`, `rti-filer`, `rti-second-appeal`) are intended only for systems, repositories, sites, public streams, and filings you own or are authorized to manage. Respect platform Terms of Service, copyright rules, rate limits, and third-party `LICENSE` or `NOTICE` files; legal and exam skills are drafting and study aids rather than formal legal advice or guaranteed exam predictions. See [`SECURITY.md`](SECURITY.md).

## How does Souvik Skills compare across agent harnesses?

Every skill lives once inside `skills/<skill-name>/` using the shared `SKILL.md` instruction format. Root manifests (`.claude-plugin/marketplace.json` and `codex-plugin.json`) and installer CLIs (`npx skills` and `npx @imsovikde/skills`) map that single directory onto each agent harness's native configuration layout. That avoids maintaining separate skill copies across tools.

| Harness | Discovery File or Carrier | Project Install Command | Global or Marketplace Install |
| --- | --- | --- | --- |
| Claude Code & Cowork | `.claude-plugin/marketplace.json` + `.claude-plugin/plugin.json` | `npx -y skills add imsovikde/souvik-skills --skill <name> --agent claude-code` | `/plugin marketplace add imsovikde/souvik-skills` |
| OpenAI Codex | `agents/openai.yaml` + `codex-plugin.json` | `npx -y skills add imsovikde/souvik-skills --skill <name> --agent codex` | `npx @imsovikde/skills install <name>` |
| Cursor | `SKILL.md` | `npx -y skills add imsovikde/souvik-skills --skill <name> --agent cursor` | `npx -y skills add imsovikde/souvik-skills --skill <name> --agent cursor -g` |
| Gemini CLI | `SKILL.md` | `npx -y skills add imsovikde/souvik-skills --skill <name> --agent gemini-cli` | `npx -y skills add imsovikde/souvik-skills --skill <name> --agent gemini-cli -g` |
| Antigravity | `.agents/skills/` + `SKILL.md` + `plugin.json` | `npx -y skills add imsovikde/souvik-skills --skill <name> --agent antigravity` | Copy to `~/.gemini/antigravity/skills/<name>/` |
| OpenCode | `SKILL.md` | `npx -y skills add imsovikde/souvik-skills --skill <name> --agent opencode` | `npx -y skills add imsovikde/souvik-skills --skill <name> --agent opencode -g` |
| GitHub Copilot | `SKILL.md` + `AGENTS.md` + `.github/agents/` | `npx -y skills add imsovikde/souvik-skills --skill <name> --agent github-copilot` | `npx -y skills add imsovikde/souvik-skills --skill <name> --agent github-copilot -g` |

## Capability overview

| Capability | What it gives users |
| --- | --- |
| Independent per-skill SemVer | `scripts/sync-skill-versions.mjs` hashes each `skills/<name>/` tree against `skill-versions.lock.json` so edits bump only the modified skill. |
| Hygiene and secret scanning | `npm run validate:skills` blocks missing manifests, name drift, leaked tokens, local machine paths, and stale catalog lines. |
| Automated script tests | 27 test and audit scripts run in `npm test`, covering Node.js and Python tooling. |
| Signed and attested delivery | Maintainer commits and default-branch merges use signed verification, and npm releases publish with OIDC provenance and artifact attestations. |
| Static marketplace and AEO feeds | Next.js `output: "export"` builds [`souvik-skills.vercel.app`](https://souvik-skills.vercel.app) and [`souvik-skills.pages.dev`](https://souvik-skills.pages.dev) with `llms.txt`, `sitemap.xml`, and JSON-LD. |

## Marketplace Site

The repository ships a static Next.js 16 marketplace deployed to Vercel and Cloudflare Pages:

- Vercel: [souvik-skills.vercel.app](https://souvik-skills.vercel.app)
- Cloudflare Pages: [souvik-skills.pages.dev](https://souvik-skills.pages.dev)
- `/`: product homepage with live CLI preview and featured skills
- `/skills`: searchable skill marketplace with category filters
- `/skills/<skill-name>`: dedicated detail page, install selector, and source links for each skill
- `/install`: full cross-agent install matrix
- `/docs`: repository standards and live catalog inventory
- `/motion`: motion tokens and interactive copy feedback
- `/llms.txt` and `/llms-full.txt`: machine-readable AEO documentation feeds

Run the site locally:

```bash
npm run dev
```

Build the static export into `out/`:

```bash
npm run build
```

## Configuration

Souvik Skills requires no runtime secrets or `.env` file for local development, validation, or building `out/`. See [`.env.example`](.env.example) for details: optional deployment CLIs (`vercel` and `wrangler`) rely on their own login sessions, and CI npm publishing uses GitHub OIDC trusted publishing.

## Skills

| Skill | Purpose |
| --- | --- |
| `agy-skill-installer` | Install agent skills into Anti-Gravity IDE with YAML frontmatter validation, dual-root provisioning, security scanning, and slash command setup. |
| `apex-bug-hunter` | Run 8-pass differential pull request reviews, AST blast-radius checks, MCP schema audits, and surgical branch fixes. |
| `ars` | Apply classical composition, geometric grids, chiaroscuro value staging, and anti-slop direction to visual and interactive briefs. |
| `brand-naming` | Generate and score brand name candidates using SMILE & SCRATCH, phonosemantics, Naming Matrix, Neumeier, and Catchword frameworks. |
| `browser-triage` | Diagnose and fix Chromium and Brave UI freezes, capture-phase extension listeners, GPU shader cache issues, and LevelDB storage stalls. |
| `cbse-exam-predictor` | Rank predicted CBSE Class 11 and 12 study questions from previous year papers, NCERT textbooks, and blueprints, then build a questions-only PDF. |
| `cic-second-appeal` | Draft and package CIC Second Appeals (Section 19(3)) and Section 18(1) Complaints under Rule 8 on `dss.cic.gov.in` with PDF 1.4 `Sec_Appl.pdf`. |
| `claude-md-init` | Scaffold or update a project's `CLAUDE.md` with a live repo snapshot and rules for owner-only attribution and verified commits. |
| `delink-github` | Isolate copied repositories by stripping inherited Git history, GitHub workflow files, stale metadata, and author contacts before a clean init. |
| `exam-predictor` | Rank candidate study questions from previous year papers, textbooks, and blueprints with SETTER scoring and a questions-only PDF output. |
| `financial-rti-filer` | Draft, format, and compile Initial RTIs (Section 6(1)) and First Appeals (Section 19(1)) for RBI and PSU banks on `rtionline.gov.in` under 1 MB. |
| `gemini-skill-packager` | Transpile, sanitize, validate, and package agent skills into ZIP bundles meeting gemini.google.com upload limits. |
| `gh-max` | Audit and maximize every GitHub repository surface with AEO-first documentation, token-locked anti-slop visuals, Copilot agents, Wiki, Discussions, and security workflows. |
| `gh-ready` | Prepare repositories for GitHub release with README product structure, AEO/SEO metadata, CI, CodeQL, Dependabot, community files, and npm provenance. |
| `indian-legal-verification` | Analyze correspondence histories and draft structured emails, notices, and complaints citing Indian statutory provisions as a drafting aid. |
| `local-systematic-verification-ocr` | Transcribe non-OCR PDFs and mathematical document images with 12-level multi-engine cross-checking (PaddleOCR, RapidOCR, Tesseract). |
| `logocraft` | Design, optimize, and verify minimalist SVG logos, monochrome marks, multi-size favicons, and optional app-icon tiles. |
| `magento-team-lead` | Lead Magento Open Source and Adobe Commerce architecture, code reviews, debugging, delivery planning, and release readiness. |
| `merge-gate` | Execute pre-flight branch audits against `main` with AST blast-radius checks, UI/taste gates, backend security checks, and tri-state verdicts. |
| `motioncraft` | Design, audit, and implement accessible, GPU-composited interface motion systems with motion intent maps, tokens, and reduced-motion variants. |
| `my-ralph-loop` | Run a Second Brain-infused execution loop with silent dictation repair, smart-zone fresh-context handoffs, 3-state circuit breakers, dual exit gates, and verification backpressure. |
| `my-rea` | Run Second Brain-infused reverse engineering across native binaries, Electron ASAR bundles, JS web apps, APKs, and firmware with live REA MCP/CLI or an offline Python workbench and typed obligation ledgers. |
| `my-second-brain` | Operate Second Brain Cloudflare MCP across all 20 tools with 0-to-5 importance gating, lifespan shaping, 1,600-char chunk budgets, indexability repair, 500-char classifier shaping, Gmail/Calendar/Notion lift recall, prompt capsules, bare created-UUID confirmation, and offline Python fallback. |
| `pdf-vector-engine` | Compress vector PDFs into target byte windows, merge documents cleanly, and keep text readable at high zoom levels. |
| `pr-pilot` | Triage PR queues, audit Dependabot and fork diffs, run Safety and Productivity gates with exact headRefOid CI locks, grill conflicts, and Draft blocked PRs. |
| `presscraft` | Convert Markdown, HTML, and code into structured PDFs with macOS code windows, typography control, and page-scaling checks. |
| `readable-pdf` | Build A4 PDFs from Markdown with balanced Bionic reading and semantic highlighting for equations, definitions, key results, and cautions. |
| `rti-filer` | Draft and compile universal Initial RTIs (Section 6(1), including Section 7(1) 48-hour provisos) and First Appeals (Section 19(1)) across Section 2(h) authorities. |
| `rti-second-appeal` | Draft and assemble universal Second Appeals (Section 19(3)) and Complaints (Section 18(1)) for `dss.cic.gov.in` and State Information Commissions. |
| `score2md` | Convert MusicXML, MXL, ABC, MIDI, score PDFs, audio, and video sources into playable Markdown ABC notation with media preflight checks. |
| `skill-ship` | Audit, adopt (stripping telemetry), scaffold, and publish agent skills into `imsovikde/souvik-skills` with verified commits and npm release checks. |
| `universal-video-downloader` | Probe and download public YouTube, Vimeo, Twitch, HLS, and DASH streams with format verification, FFmpeg merging, archive tracking, and 18+ age gating. |
| `wpcraft` | Customize WordPress Full Site Editing block themes (such as Frost) with `theme.json` tokens, canvas motion, and REST/WP-CLI automation. |

## Cross-Agent Install

Use the `skills` CLI when installing directly from GitHub into an agent. Replace `<agent>` with `codex`, `claude-code`, `cursor`, `gemini-cli`, `opencode`, `antigravity`, or `github-copilot`. Replace `<agent-cli>` with the command that launches your agent when trying a skill once.

### Project Only

```bash
npx -y skills add imsovikde/souvik-skills --skill agy-skill-installer --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill ars --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill claude-md-init --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill delink-github --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill gh-max --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill gh-ready --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill magento-team-lead --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill motioncraft --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill pdf-vector-engine --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill score2md --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill skill-ship --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill presscraft --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill browser-triage --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill wpcraft --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill apex-bug-hunter --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill merge-gate --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill local-systematic-verification-ocr --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill gemini-skill-packager --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill indian-legal-verification --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill universal-video-downloader --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill brand-naming --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill readable-pdf --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill logocraft --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill financial-rti-filer --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill cic-second-appeal --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill rti-filer --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill rti-second-appeal --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill exam-predictor --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill cbse-exam-predictor --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill pr-pilot --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill my-ralph-loop --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill my-rea --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill my-second-brain --agent <agent>
```

### Global

```bash
npx -y skills add imsovikde/souvik-skills --skill agy-skill-installer --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill ars --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill claude-md-init --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill delink-github --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill gh-max --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill gh-ready --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill magento-team-lead --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill motioncraft --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill pdf-vector-engine --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill score2md --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill skill-ship --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill presscraft --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill browser-triage --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill wpcraft --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill apex-bug-hunter --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill merge-gate --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill local-systematic-verification-ocr --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill gemini-skill-packager --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill indian-legal-verification --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill universal-video-downloader --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill brand-naming --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill readable-pdf --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill logocraft --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill financial-rti-filer --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill cic-second-appeal --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill rti-filer --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill rti-second-appeal --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill exam-predictor --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill cbse-exam-predictor --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill pr-pilot --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill my-ralph-loop --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill my-rea --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill my-second-brain --agent <agent> -g
```

### Try Once

```bash
npx -y skills use imsovikde/souvik-skills@agy-skill-installer | <agent-cli>
npx -y skills use imsovikde/souvik-skills@ars | <agent-cli>
npx -y skills use imsovikde/souvik-skills@claude-md-init | <agent-cli>
npx -y skills use imsovikde/souvik-skills@delink-github | <agent-cli>
npx -y skills use imsovikde/souvik-skills@gh-max | <agent-cli>
npx -y skills use imsovikde/souvik-skills@gh-ready | <agent-cli>
npx -y skills use imsovikde/souvik-skills@magento-team-lead | <agent-cli>
npx -y skills use imsovikde/souvik-skills@motioncraft | <agent-cli>
npx -y skills use imsovikde/souvik-skills@pdf-vector-engine | <agent-cli>
npx -y skills use imsovikde/souvik-skills@score2md | <agent-cli>
npx -y skills use imsovikde/souvik-skills@skill-ship | <agent-cli>
npx -y skills use imsovikde/souvik-skills@presscraft | <agent-cli>
npx -y skills use imsovikde/souvik-skills@browser-triage | <agent-cli>
npx -y skills use imsovikde/souvik-skills@wpcraft | <agent-cli>
npx -y skills use imsovikde/souvik-skills@apex-bug-hunter | <agent-cli>
npx -y skills use imsovikde/souvik-skills@merge-gate | <agent-cli>
npx -y skills use imsovikde/souvik-skills@local-systematic-verification-ocr | <agent-cli>
npx -y skills use imsovikde/souvik-skills@gemini-skill-packager | <agent-cli>
npx -y skills use imsovikde/souvik-skills@indian-legal-verification | <agent-cli>
npx -y skills use imsovikde/souvik-skills@universal-video-downloader | <agent-cli>
npx -y skills use imsovikde/souvik-skills@brand-naming | <agent-cli>
npx -y skills use imsovikde/souvik-skills@readable-pdf | <agent-cli>
npx -y skills use imsovikde/souvik-skills@logocraft | <agent-cli>
npx -y skills use imsovikde/souvik-skills@financial-rti-filer | <agent-cli>
npx -y skills use imsovikde/souvik-skills@cic-second-appeal | <agent-cli>
npx -y skills use imsovikde/souvik-skills@rti-filer | <agent-cli>
npx -y skills use imsovikde/souvik-skills@rti-second-appeal | <agent-cli>
npx -y skills use imsovikde/souvik-skills@exam-predictor | <agent-cli>
npx -y skills use imsovikde/souvik-skills@cbse-exam-predictor | <agent-cli>
npx -y skills use imsovikde/souvik-skills@pr-pilot | <agent-cli>
npx -y skills use imsovikde/souvik-skills@my-ralph-loop | <agent-cli>
npx -y skills use imsovikde/souvik-skills@my-rea | <agent-cli>
npx -y skills use imsovikde/souvik-skills@my-second-brain | <agent-cli>
```

## Claude Code Marketplace

Install these skills directly inside Claude Code or Claude Cowork as a plugin marketplace. Add the marketplace once:

```text
/plugin marketplace add imsovikde/souvik-skills
```

Then install any skill you want:

```text
/plugin install agy-skill-installer@souvik-skills
/plugin install ars@souvik-skills
/plugin install claude-md-init@souvik-skills
/plugin install delink-github@souvik-skills
/plugin install gh-max@souvik-skills
/plugin install gh-ready@souvik-skills
/plugin install magento-team-lead@souvik-skills
/plugin install motioncraft@souvik-skills
/plugin install pdf-vector-engine@souvik-skills
/plugin install score2md@souvik-skills
/plugin install skill-ship@souvik-skills
/plugin install presscraft@souvik-skills
/plugin install browser-triage@souvik-skills
/plugin install wpcraft@souvik-skills
/plugin install apex-bug-hunter@souvik-skills
/plugin install merge-gate@souvik-skills
/plugin install local-systematic-verification-ocr@souvik-skills
/plugin install gemini-skill-packager@souvik-skills
/plugin install indian-legal-verification@souvik-skills
/plugin install universal-video-downloader@souvik-skills
/plugin install brand-naming@souvik-skills
/plugin install readable-pdf@souvik-skills
/plugin install logocraft@souvik-skills
/plugin install financial-rti-filer@souvik-skills
/plugin install cic-second-appeal@souvik-skills
/plugin install rti-filer@souvik-skills
/plugin install rti-second-appeal@souvik-skills
/plugin install exam-predictor@souvik-skills
/plugin install cbse-exam-predictor@souvik-skills
/plugin install pr-pilot@souvik-skills
/plugin install my-ralph-loop@souvik-skills
/plugin install my-rea@souvik-skills
/plugin install my-second-brain@souvik-skills
```

Refresh to the latest catalog after new skills ship:

```text
/plugin marketplace update souvik-skills
```

The marketplace catalog is defined in `.claude-plugin/marketplace.json`. Each entry sources its own `skills/<skill-name>` folder, and each folder carries its own `.claude-plugin/plugin.json` manifest. The OpenAI Codex discovery manifest is `codex-plugin.json`.

## Antigravity

Antigravity uses the same `SKILL.md` standard as Claude Code, Codex, and Cursor, so every skill works in Antigravity with no rewrite. Install one into the current workspace:

```bash
npx -y skills add imsovikde/souvik-skills --skill <skill-name> --agent antigravity
```

Antigravity discovers workspace skills in `.agents/skills/<skill-name>/` and global skills in `~/.gemini/antigravity/skills/<skill-name>/`, so copying a skill folder to either location also works.

## Codex Package Install

Install one skill into Codex from the npm package:

```bash
npx @imsovikde/skills install agy-skill-installer
npx @imsovikde/skills install ars
npx @imsovikde/skills install claude-md-init
npx @imsovikde/skills install delink-github
npx @imsovikde/skills install gh-max
npx @imsovikde/skills install gh-ready
npx @imsovikde/skills install magento-team-lead
npx @imsovikde/skills install motioncraft
npx @imsovikde/skills install pdf-vector-engine
npx @imsovikde/skills install score2md
npx @imsovikde/skills install skill-ship
npx @imsovikde/skills install presscraft
npx @imsovikde/skills install browser-triage
npx @imsovikde/skills install wpcraft
npx @imsovikde/skills install apex-bug-hunter
npx @imsovikde/skills install merge-gate
npx @imsovikde/skills install local-systematic-verification-ocr
npx @imsovikde/skills install gemini-skill-packager
npx @imsovikde/skills install indian-legal-verification
npx @imsovikde/skills install universal-video-downloader
npx @imsovikde/skills install brand-naming
npx @imsovikde/skills install readable-pdf
npx @imsovikde/skills install logocraft
npx @imsovikde/skills install financial-rti-filer
npx @imsovikde/skills install cic-second-appeal
npx @imsovikde/skills install rti-filer
npx @imsovikde/skills install rti-second-appeal
npx @imsovikde/skills install exam-predictor
npx @imsovikde/skills install cbse-exam-predictor
npx @imsovikde/skills install pr-pilot
npx @imsovikde/skills install my-ralph-loop
npx @imsovikde/skills install my-rea
npx @imsovikde/skills install my-second-brain
```

Install every skill:

```bash
npx @imsovikde/skills install all
```

List available skills:

```bash
npx @imsovikde/skills list
```

By default the installer copies skills into `%USERPROFILE%\.codex\skills` on Windows or `~/.codex/skills` on macOS and Linux. Set `CODEX_HOME` or pass `--dest <path>` to install elsewhere.

## Use

After installation, restart Codex so the new skill metadata is loaded.

Example prompts:

```text
Use $ars to review this interface with geometric grid alignment, value staging, and clear visual hierarchy.
Use $agy-skill-installer to validate YAML frontmatter, run security checks, and install this skill into Anti-Gravity IDE.
Use $claude-md-init to create or update this project's CLAUDE.md with a repo snapshot and owner-only, verified-commit rules.
Use $delink-github to preview and isolate a copied repository by removing inherited Git history, GitHub workflows, and stale metadata before adding a fresh license.
Use $gh-max to audit and maximize this repository across AEO/SEO discovery, token-locked Hero and Social Preview assets, Wiki, Discussions, Copilot agents, security workflows, and metadata.
Use $gh-ready to add AEO metadata, community files, CI checks, and release automation to this GitHub repository.
Use $magento-team-lead to lead this Adobe Commerce implementation review.
Use $motioncraft to design an accessible motion system for this interface with a motion intent map, CSS tokens, and reduced-motion variants.
Use $pdf-vector-engine to compress, merge, or calibrate this PDF document into the required target size window while keeping vector text crisp.
Use $score2md to convert this MusicXML score into a verified playable Markdown ABC file.
Use $score2md to convert this piano YouTube link only if the media preflight approves it, or explain how to override with --skip-preflight.
Use $skill-ship to audit this skill, make it marketplace-compliant, and publish it to imsovikde/souvik-skills with a verified commit.
Use $presscraft to convert this Markdown document into a formatted PDF with code windows, custom typography, and line-wrap checks.
Use $browser-triage to diagnose and fix Chromium or Brave UI freezes, extension event hijacking, and storage stalls without deleting user data.
Use $wpcraft to customize this WordPress FSE block theme with theme.json tokens and canvas motion while keeping Site Editor compatibility.
Use $apex-bug-hunter to audit this pull request against main, detect latent bugs, verify external protocol schemas, and prepare targeted fixes.
Use $merge-gate to evaluate this pull request against main, verify full-stack invariants, and determine the pre-merge verdict.
Use $local-systematic-verification-ocr to transcribe this scanned PDF into verified Markdown with multi-engine OCR cross-checking and formula checks.
Use $gemini-skill-packager to transpile, validate, and package this skill into a compliant ZIP archive for gemini.google.com.
Use $indian-legal-verification to analyze correspondence and draft a formal notice or complaint under Indian law for review before filing.
Use $universal-video-downloader to inspect, probe, and download this public media stream in the selected quality.
Use $brand-naming to generate strategic name candidates from a brief or evaluate and score existing names for this brand.
Use $readable-pdf to turn this Markdown document into an A4 PDF with Bionic reading and semantic highlighting.
Use $logocraft to design, optimize, and verify a minimalist SVG logo, favicon bundle, and monochrome variants for this brand.
Use $financial-rti-filer to draft a portal-ready Initial RTI or First Appeal within 2,750 to 2,980 characters and compile a signed under-1-MB PDF.
Use $cic-second-appeal with the Disposed First Appeal Registration Number to audit prior RTI stages, verify 460-to-490-word NIC-safe copy, build PDF 1.4 Sec_Appl.pdf, and draft the Rule 8 advance-service email.
Use $rti-filer to research the competent public authority under Section 2(h), draft an Initial RTI or First Appeal within 2,750 to 2,980 characters, and compile an under-1-MB PDF.
Use $rti-second-appeal with the Disposed First Appeal Registration Number to verify auto-fetch scope on dss.cic.gov.in, draft a 460-to-490-word summary, build PDF 1.4 Sec_Appl.pdf, and prepare the Regulation 10 email.
Use $exam-predictor to rank candidate study questions for this exam from previous year papers, textbook, and blueprint as a questions-only PDF.
Use $cbse-exam-predictor to rank candidate CBSE Class 11 or 12 study questions from previous year papers, NCERT textbook, and blueprint as a questions-only PDF.
Use $pr-pilot to audit all open pull requests (or PR #N), run the Dual Safety and Productivity gate with exact headRefOid CI checks, convert blocked PRs to Draft instead of closing them, and merge verified clean PRs into main.
Use $my-ralph-loop to recall Second Brain context, deduce the full goal from my prompt and repo files, plan atomic tasks, and run an iterative verification loop until all checks pass.
Use $my-rea to recall Second Brain context, inspect the target artifact with live REA tools or the offline workbench, track typed obligations and unknowns, and enforce closed-loop behavioral verification.
Use $my-second-brain to check project rules first, gate writes on a 0-to-5 importance scale within 1,600-char chunks, pair lifespan and causal links, repair unindexed entries, check Gmail/Calendar/Notion sources, and emit only newly created UUIDs on one bare trailing line.
```

## Frequently Asked Questions

### How does Souvik Skills keep per-skill versions isolated?

`scripts/sync-skill-versions.mjs` computes a SHA-256 content hash of each `skills/<skill-name>/` directory (excluding `CHANGELOG.md` and self-referential version fields) and stores the baseline in `skill-versions.lock.json`. Editing a single skill bumps only that skill's `plugin.json`, `CHANGELOG.md`, and catalog entry while leaving the other 32 skills unchanged.

### How can I author a compliant skill for this repository?

Start from the [compliant SKILL.md starter template gist](https://gist.github.com/imsovikde/09e7d7fcd0796539f58749e3e534d22a) and review [`guidance.md`](guidance.md) and [`NAMING.md`](NAMING.md). Each skill needs a lowercase kebab-case folder name matching its `SKILL.md` frontmatter `name`, a `description` of at least 40 characters, `agents/openai.yaml` with `$<skill-name>` in `default_prompt`, and `.claude-plugin/plugin.json`.

### Do skills send telemetry or phone home?

No. Skills do not embed analytics SDKs or background telemetry beacons, and `skills/skill-ship/scripts/preflight.cjs` flags tracking indicators during skill audits. Skills execute inside your agent environment, and tools that require network access (such as `universal-video-downloader`, `wpcraft`, `exam-predictor`, `cbse-exam-predictor`, `agy-skill-installer`, `score2md`, and Indian RTI/legal skills) perform outbound requests only when you invoke them.

### Where can I inspect the full AI-readable corpus?

Read [`llms.txt`](llms.txt) for the curated index or [`llms-full.txt`](llms-full.txt) for the concatenated skill specification corpus. Both files are also served at `https://souvik-skills.vercel.app/llms.txt` and `https://souvik-skills.vercel.app/llms-full.txt`.

## Repository Standard

This repository follows the Souvik Skills standard:

- [`guidance.md`](guidance.md) defines the skill directory and installer rules.
- [`AGENTS.md`](AGENTS.md) tells coding agents how to create, verify, and ship skills.
- [`NAMING.md`](NAMING.md) explains how skill and repository names are chosen.
- [`DESIGN.md`](DESIGN.md) and [`MOTION.md`](MOTION.md) govern the static marketplace UI and motion system.
- [`LICENSE`](LICENSE) grants MIT usage rights.

Do not create `context.md`.

## Development

Install dependencies, validate all skills, run all test suites, and build the static marketplace:

```bash
npm install
npm run validate:skills
npm run skills:check
npm test
npm run build
npm pack --dry-run
```

Smoke-test the installer locally:

```bash
node bin/souvik-skills.cjs list
node bin/souvik-skills.cjs install all --dest ./tmp/codex-skills --force
npm run audit:gh-ready
npm run audit:motioncraft
```

## Deployment

See [`docs/deployment.md`](docs/deployment.md) for Vercel, Cloudflare Pages, and npm OIDC trusted publishing release commands, and [`docs/local-commit-setup.md`](docs/local-commit-setup.md) for local commit signing.

## Contributing and Support

Browse open [`good first issue`](https://github.com/imsovikde/souvik-skills/labels/good%20first%20issue) and [`help wanted`](https://github.com/imsovikde/souvik-skills/labels/help%20wanted) tickets or read [`CONTRIBUTING.md`](CONTRIBUTING.md) before opening a pull request. Ask usage questions in [GitHub Discussions](https://github.com/imsovikde/souvik-skills/discussions) or follow [`SUPPORT.md`](SUPPORT.md).

## Sponsor

Support ongoing maintenance and new open-source skills through [GitHub Sponsors](https://github.com/sponsors/imsovikde).

## Security

Report vulnerabilities privately through [GitHub Security Advisories](https://github.com/imsovikde/souvik-skills/security/advisories/new) or follow [`SECURITY.md`](SECURITY.md) instead of opening a public issue.

## Citation

If you reference Souvik Skills in documentation or research, use the GitHub Cite this repository sidebar entry or [`CITATION.cff`](CITATION.cff).

## License

MIT. See [`LICENSE`](LICENSE).

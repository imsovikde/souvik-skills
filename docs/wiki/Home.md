# Souvik Skills Wiki

Souvik Skills (`@imsovikde/skills`) is a public catalog of 29 self-contained AI agent skills built around the `SKILL.md` specification and maintained by [Souvik Dey](https://github.com/imsovikde) under the MIT license. Using Node.js (`>= 20.9.0`) and optional Python (`3.12+`) scripts, developers install individual skills or the entire catalog across Claude Code, OpenAI Codex, Cursor, Gemini CLI, Antigravity, OpenCode, and GitHub Copilot without embedded analytics or tracking beacons. The same repository also builds a static Next.js 16 web marketplace deployed to Vercel and Cloudflare Pages.

> [!IMPORTANT]
> Authorized scope and intended use: Skills that automate browser diagnostics (`browser-triage`), global IDE installs (`agy-skill-installer`), WordPress REST and WP-CLI writes (`wpcraft`), public media probing (`universal-video-downloader`), repository git history isolation (`delink-github`), exam question ranking (`exam-predictor`, `cbse-exam-predictor`), or Indian statutory drafting (`indian-legal-verification`, `financial-rti-filer`, `cic-second-appeal`, `rti-filer`, `rti-second-appeal`) belong strictly on systems, repositories, sites, public streams, and personal or authorized filings you own or are permitted to manage. Follow platform Terms of Service, copyright restrictions, rate limits, and third-party `LICENSE` or `NOTICE` terms; legal and exam skills act as drafting and study aids rather than formal legal counsel or guaranteed exam predictions. Read [`SECURITY.md`](https://github.com/imsovikde/souvik-skills/blob/main/SECURITY.md) before automating external targets.

## How does Souvik Skills organize skills and distribution?

Every skill lives once inside [`skills/<skill-name>/`](https://github.com/imsovikde/souvik-skills/tree/main/skills) as its single source of truth containing `SKILL.md`, `agents/openai.yaml`, `.claude-plugin/plugin.json`, `CHANGELOG.md`, and optional `scripts/`, `references/`, `assets/`, or `examples/`. Synchronization scripts (`scripts/sync-skill-versions.mjs` and `scripts/validate-skills.cjs`) derive root plugin manifests, hash locks, CLI listings, and static web routes directly from those folders so zero skill copies drift apart.

```mermaid
flowchart LR
  S["skills/<skill-name>/ (SKILL.md + plugin.json + openai.yaml)"] --> V["scripts/validate-skills.cjs & sync-skill-versions.mjs"]
  V --> M["Root manifests (.claude-plugin/marketplace.json, codex-plugin.json, skill-versions.lock.json)"]
  V --> CLI["@imsovikde/skills CLI (bin/souvik-skills.cjs)"]
  V --> WEB["Next.js 16 static export (out/ on Vercel & Cloudflare Pages)"]
  CLI --> AGENTS["Codex, Claude Code, Cursor, Gemini CLI, Antigravity, OpenCode, Copilot"]
  M --> AGENTS
```

## Which agent harnesses and platforms are supported?

All 29 skills share the portable `SKILL.md` format, while root manifests and the cross-agent `skills` CLI map each folder onto native agent directories declared in [`lib/agents.js`](https://github.com/imsovikde/souvik-skills/blob/main/lib/agents.js). Node.js runs the CLI installer and Next.js build across Linux, macOS, and Windows; Python `3.12+` runs only when executing Python-backed skill scripts.

| Harness | Project Directory | CLI Identifier | Global or Marketplace Path |
| --- | --- | --- | --- |
| Claude Code & Cowork | `.claude/skills` | `claude-code` | `/plugin marketplace add imsovikde/souvik-skills` |
| OpenAI Codex | `.codex/skills` | `codex` | `npx -y @imsovikde/skills install <skill-name>` |
| Cursor | `.cursor/skills` | `cursor` | `npx -y skills add imsovikde/souvik-skills --skill <name> --agent cursor -g` |
| Gemini CLI | `.gemini/skills` | `gemini-cli` | `npx -y skills add imsovikde/souvik-skills --skill <name> --agent gemini-cli -g` |
| Antigravity | `.agents/skills` | `antigravity` | Copy folder to `~/.gemini/antigravity/skills/<skill-name>/` |
| OpenCode | `.opencode/skills` | `opencode` | `npx -y skills add imsovikde/souvik-skills --skill <name> --agent opencode -g` |
| GitHub Copilot | `.github/copilot/skills` | `github-copilot` | `npx -y skills add imsovikde/souvik-skills --skill <name> --agent github-copilot -g` |

## Which page should you read next?

Choose a starting page based on your role and task. Beginners installing a single workflow start in Getting Started, while maintainers working on hash locks, CI security, or pull requests jump straight to the Architecture or Security pages.

| Reader Role | Recommended Page | What You Will Learn |
| --- | --- | --- |
| First-time user or coding-agent operator | [Getting Started](Getting-Started.md) | Prerequisites, 60-second installation commands, and how to run skills locally without secrets. |
| Developer picking a workflow | [Skill Catalog and Capabilities](Skill-Catalog-and-Capabilities.md) | Complete breakdown of all 29 skills, live versions, runtime engines, and resource layouts. |
| CLI automator or multi-agent integrator | [CLI and Cross-Agent Install Reference](CLI-and-Cross-Agent-Install-Reference.md) | Exact flags (`--dest`, `--force`, `--json`), `CODEX_HOME` resolution, and per-agent install templates. |
| Systems or release engineer | [Architecture and Versioning Engine](Architecture-and-Versioning-Engine.md) | SHA-256 tree hashing in `skill-versions.lock.json`, isolated per-skill SemVer bumps, and Next.js `lib/skills.js`. |
| Security auditor or skill author | [Security, Privacy, and Authoring Contract](Security-Privacy-and-Authoring-Contract.md) | Frontmatter rules, PII regex blocks, CodeQL matrix, artifact attestations, and signed commits. |
| DevOps or web maintainer | [Configuration, CI, and Deployment](Configuration-CI-and-Deployment.md) | Workflow triggers, Release Please separation, npm scripts, Vercel config, and Cloudflare Pages deployment. |
| Anyone hitting an error or contributor onboarding | [FAQ and Troubleshooting](FAQ-and-Troubleshooting.md) & [Roadmap and Governance](Roadmap-and-Governance.md) | Solutions for Python dependencies, `--force` overwrites, Windows commit signing, and open starter issues. |

# CLAUDE.md

Concise guide for Claude and other AI coding agents working in this repository. Defer to the files named below instead of duplicating detailed standards here.

## Repository Snapshot

- Brand: Souvik Skills. Owner: Souvik Dey (GitHub `imsovikde`).
- Repository: `imsovikde/souvik-skills`. NPM package: `@imsovikde/skills`. License: MIT.
- Marketplace sites: `https://souvik-skills.vercel.app` (mirror: `https://souvik-skills.pages.dev`).
- Skills: 32 self-contained skill folders under `skills/<name>/` (each containing `SKILL.md`, `agents/openai.yaml`, `.claude-plugin/plugin.json`, `CHANGELOG.md`, and optional `references/`, `scripts/`, and `assets/`). Run `node bin/souvik-skills.cjs list` or inspect `skills/` rather than hard-coding skill names.
- Static Next.js (`output: "export"`) marketplace built from `skills/` at build time via `lib/skills.js`.
- Automation: `skill-version-sync.yml` (independent per-skill SemVer tags and releases), `release-please.yml` (root bundle versioning and changelog), `npm-publish.yml` (npm and GitHub Packages publishing with provenance and artifact attestations), `ci.yml`, `codeql.yml`, `dependency-review.yml`, and `dependabot.yml`.

## Read Before Working

Load these files as they apply to your change:

- `AGENTS.md`: rules for creating or updating skills, Copilot agent setup, GitHub/NPM sync, and release readiness.
- `guidance.md`: skill directory structure and install standards.
- `NAMING.md`: skill and repository naming rules.
- `DESIGN.md` and `MOTION.md`: frontend and motion contracts (required before any site change).

Do not create `context.md`.

## Commit Identity And Attribution (Hard Rule)

Every commit in this repository from any environment (cloud, local, or CI) must satisfy all of the following:

1. **Author is only Souvik Dey**: Use `Souvik Dey <imsovikde@gmail.com>` (the GitHub-verified email):

   ```bash
   git config user.name "Souvik Dey"
   git config user.email "imsovikde@gmail.com"
   ```

2. **No AI attribution**: Never add `Co-Authored-By:` trailers or assistant-identity trailers (`Claude-Session:`, `Generated with`, etc.) to commit messages. Only Souvik Dey's identity may appear on the GitHub contribution graph.

## Verified Commits (Hard Rule)

Every commit landing on `main` must carry GitHub's Verified signature status.

- **From cloud**: Commit to a feature branch with Souvik Dey's identity and a clean message, push, and squash-merge through the GitHub PR UI or API so GitHub signs the landed commit.
- **From local**: Sign with Souvik Dey's configured OpenPGP or SSH signing key (`git config commit.gpgsign true`), verify locally with `git log -1 --show-signature`, and confirm the GitHub commit page shows Verified after push. See `docs/local-commit-setup.md`.
- Never pass `--no-gpg-sign` and never substitute an unsigned direct commit on `main`.
- To apply this pattern to another project, use the `claude-md-init` skill.

## Marketplace Surfaces (Keep In Sync When Skills Change)

- **Claude Code and Cowork**: `.claude-plugin/marketplace.json` holds one entry per skill sourced at `./skills/<skill-name>`, and each skill folder carries its own `.claude-plugin/plugin.json`. Install with `/plugin marketplace add imsovikde/souvik-skills` then `/plugin install <skill>@souvik-skills`. Never point a marketplace entry at `"./"` and never add a root `.claude-plugin/plugin.json`.
- **OpenAI Codex**: per-skill `agents/openai.yaml` and root `codex-plugin.json`. Install with `npx @imsovikde/skills install <skill-name>`.
- **Cross-agent CLI**: `npx -y skills add imsovikde/souvik-skills --skill <skill-name> --agent <agent>`.
- **NPM and NPX**: `@imsovikde/skills` published with OIDC provenance via GitHub Actions.
- **Web and AEO**: static Next.js marketplace derived from `skills/` via `lib/skills.js`, paired with `llms.txt` and `llms-full.txt`.

When a skill is added, modified, removed, or renamed, run `npm run skills:sync` (or rely on `.githooks/pre-commit`) so only the changed skill's independent SemVer (`skills/<name>/.claude-plugin/plugin.json`, `skills/<name>/CHANGELOG.md`, `skill-versions.lock.json`, `.claude-plugin/marketplace.json`, and `codex-plugin.json`) updates cleanly. Root `package.json`, `marketplace.json metadata.version`, and `codex-plugin.json` root version track `@imsovikde/skills` through Release Please.

## Before Finishing

Run all repository checks after the final edit:

```bash
npm run validate:skills
npm run skills:check
npm test
npm run build
npm pack --dry-run
```

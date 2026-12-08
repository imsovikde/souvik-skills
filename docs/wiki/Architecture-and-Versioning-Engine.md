# Architecture and Versioning Engine

Souvik Skills compiles CLI listings, cross-agent manifests, SHA-256 content locks, and a 44-route static Next.js site from a single folder layout under `skills/`. Rather than maintaining separate documentation trees or manual version tables, scripts derive and verify downstream files automatically.

## How does the single-source folder structure work?

Each skill lives in `skills/<skill-name>/` with a strict three-file minimum (`SKILL.md`, `agents/openai.yaml`, and `.claude-plugin/plugin.json`) plus `CHANGELOG.md` generated during version sync. Bundled domain material splits by role so agents load `SKILL.md` first and read scripts or references on demand.

```text
skills/<skill-name>/
|-- SKILL.md                   # Procedural instructions + YAML frontmatter ("name" and "description" only)
|-- CHANGELOG.md               # Per-skill release notes maintained by scripts/sync-skill-versions.mjs
|-- .claude-plugin/plugin.json # Skill manifest holding independent SemVer version
|-- agents/openai.yaml         # Codex metadata: display_name, short_description, default_prompt ($<skill-name>)
|-- scripts/                   # Optional deterministic Node.js or Python utilities & test suites
|-- references/                # Optional domain rules read lazily during execution
|-- assets/                    # Optional templates, fonts, HTML blueprints, or static media
`-- examples/                  # Optional sample fixtures
```

| Downstream Artifact | Derivation Source | Synchronized By |
| --- | --- | --- |
| `.claude-plugin/marketplace.json` | Every `skills/*/SKILL.md` & `plugin.json` entry (`metadata.version` matches root `package.json`) | `scripts/sync-skill-versions.mjs` & Release Please |
| `codex-plugin.json` | Skill names & versions from `plugin.json` (`version` matches root `package.json`) | `scripts/sync-skill-versions.mjs` & Release Please |
| `skill-versions.lock.json` | Normalized SHA-256 hash and file count per `skills/<skill-name>/` | `scripts/sync-skill-versions.mjs` |
| Static site routes (`out/`) | Filesystem scan in `lib/skills.js` & `app/skills/[skillName]/page.jsx` | `next build` (`output: "export"`) |
| Root AEO feeds (`llms.txt`, `llms-full.txt`, `public/llms*.txt`) | Root docs and skill catalog specifications | Maintainer sync + release checks |

## How does isolated per-skill SHA-256 versioning work?

In plain terms, editing one skill updates only that skill's version number while keeping every untouched skill frozen at its current SemVer tag. Internally, [`scripts/sync-skill-versions.mjs`](https://github.com/imsovikde/souvik-skills/blob/main/scripts/sync-skill-versions.mjs) calculates a canonical SHA-256 digest (`computeSkillDigest`) over all files in a skill folder, compares against `skill-versions.lock.json`, bumps modified skills independently, prepends `CHANGELOG.md`, and propagates those versions into `marketplace.json` and `codex-plugin.json`.

```mermaid
sequenceDiagram
  participant Dev as Contributor Branch
  participant Hook as "sync-skill-versions.mjs"
  participant CI as "PR Workflows (CI & Skill Sync)"
  participant Main as "Main Branch (Skill Release Job)"

  Dev->>Hook: Edit files inside skills/foo/ and run npm run skills:sync
  Hook-->>Dev: Compute SHA-256 (version normalized), bump foo only, update lockfile & CHANGELOG.md
  Dev->>CI: Open Pull Request
  CI->>CI: Run sync-skill-versions.mjs --check --base origin/main
  CI-->>Main: Squash merge after Validate and build passes
  Main->>Main: Tag foo/vX.Y.Z and publish GitHub Release for foo
```

Senior engineers modifying the versioning pipeline should note five implementation details directly in `scripts/sync-skill-versions.mjs`:
- `IGNORED_DIRS` skips `.git`, `node_modules`, `__pycache__`, and `.pytest_cache`.
- `IGNORED_FILES` skips `.DS_Store`, `Thumbs.db`, `CHANGELOG.md`, and `SKILL_MANIFEST.json`; `IGNORED_EXTS` skips `.pyc` and `.pyo`.
- `computeSkillDigest` normalizes line endings (`\r\n` to `\n`) across `TEXT_EXTS` (`.md`, `.txt`, `.json`, `.yaml`, `.yml`, `.js`, `.cjs`, `.mjs`, `.ts`, `.py`, `.sh`, `.html`, `.css`, `.svg`, `.csv`, `.musicxml`, `.toml`) so Windows CRLF checkouts and Linux CI runners produce identical SHA-256 hashes.
- Inside `.claude-plugin/plugin.json` (and optional per-skill `package.json`), keys are sorted lexicographically (`canonicalizeJson`) and `version` is replaced with `"__VERSION__"` prior to hashing so bumping `version` never causes recursive hash drift.
- When no `--skill <name>=<level>` override is passed, `inferBumpFromGitCommits(baseRef, skillName)` reads commit headers matching `skills/<skill-name>`: commits containing `BREAKING CHANGE` or `<type>!:` select `major`, `feat` selects `minor`, and all other edits select `patch`.

## Why are skill releases separated from root `@imsovikde/skills` package releases?

Editing one skill creates an annotated git tag (`<skill-name>/v<version>`) and a dedicated GitHub Release via [`.github/workflows/skill-version-sync.yml`](https://github.com/imsovikde/souvik-skills/blob/main/.github/workflows/skill-version-sync.yml) without forcing an unnecessary root npm meta-package publish. Meanwhile, [`release-please-config.json`](https://github.com/imsovikde/souvik-skills/blob/main/release-please-config.json) manages the root `@imsovikde/skills` npm package (`package.json`, `CHANGELOG.md`, `marketplace.json` `$.metadata.version`, and `codex-plugin.json` `$.version`) and explicitly forbids coupling individual `skills/` manifests into `extra-files` (enforced by `scripts/validate-skills.cjs`).

## How does the Next.js marketplace derive pages at build time?

The web application (`app/`) uses [`next.config.mjs`](https://github.com/imsovikde/souvik-skills/blob/main/next.config.mjs) with `output: "export"`, `trailingSlash: true`, and `images: { unoptimized: true }`. During `npm run build`, [`lib/skills.js`](https://github.com/imsovikde/souvik-skills/blob/main/lib/skills.js) walks `skills/` dynamically, parses `SKILL.md` frontmatter and `##` headings, reads `agents/openai.yaml`, pulls `updatedAt` timestamps from `skill-versions.lock.json`, counts bundled resource files (`references` + `scripts` + `assets`), and assigns one of nine UI filter categories via `inferCategory`.

| Static Build Artifact | Source Module | Output Behavior |
| --- | --- | --- |
| Home (`/`), JSON-LD (`SoftwareSourceCode` + `FAQPage`) | `app/page.jsx` | Ranks top 3 featured skills by `resourceCount` dynamically from `getSkills()` |
| Catalog (`/skills`) & Per-Skill (`/skills/<skill-name>`) | `app/skills/page.jsx`, `app/skills/[skillName]/page.jsx` | Emits 32 static detail routes (`generateStaticParams`) with full Markdown sections and source URLs |
| Install Matrix (`/install`), Docs (`/docs`), Motion (`/motion`) | `app/install/page.jsx`, `app/docs/page.jsx`, `app/motion/page.jsx` | Cross-agent interactive command builders, AEO feed links, and CSS motion feedback tokens |
| Search & AEO Exports (`/robots.txt`, `/sitemap.xml`, `/llms*.txt`, `/og-image.png`) | `app/robots.js`, `app/sitemap.js`, `public/` | Exposes crawl rules, exact skill `lastModified` dates from `updatedAt`, `1280x640` OpenGraph card, and AEO markdown indexes |

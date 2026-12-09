# Configuration, CI, and Deployment

Souvik Skills needs no `.env` files, API tokens, or external databases for local CLI usage, testing, or static builds. Optional environment variables control destination directories for local installs or CLI deployment authentication on Vercel and Cloudflare Pages.

## What configuration files and environment variables exist?

The only installer runtime environment variable is `CODEX_HOME`, documented alongside CLI flags in [CLI and Cross-Agent Install Reference](CLI-and-Cross-Agent-Install-Reference.md). As noted in [`.env.example`](https://github.com/imsovikde/souvik-skills/blob/main/.env.example), optional hosting CLIs (`vercel` and `wrangler`) rely on interactive `login` credentials outside the repository.

| File | Scope | Key Settings |
| --- | --- | --- |
| `.env.example` | Local dev & deploy | Confirms zero runtime secrets needed locally; reminds never to commit NPM, GitHub, Vercel, or Cloudflare tokens |
| `next.config.mjs` | Next.js 16 build | Sets `output: "export"`, `trailingSlash: true`, and `images: { unoptimized: true }` for `out/` static hosting |
| `vercel.json` | Vercel build | Sets `buildCommand: "npm run build"` and `outputDirectory: "out"` |
| `release-please-config.json` | Root npm release PRs | Updates `@imsovikde/skills` version across `package.json`, `CHANGELOG.md`, `marketplace.json` (`$.metadata.version`), and `codex-plugin.json` (`$.version`) |
| `.gitattributes` | Linguist & line endings | Enforces LF line endings globally; marks lockfiles/JSON manifests `linguist-generated=true`, `*.md` & `docs/**` `linguist-documentation`, and bundled examples/assets `linguist-vendored` |
| `.github/copilot-instructions.md`, `.github/instructions/*.instructions.md`, `.github/agents/*.agent.md`, `.github/workflows/copilot-setup-steps.yml` | GitHub Copilot & `Agents` tab | Provides repository-wide rules, path-scoped conventions (`skills`, `frontend`, `workflows`), three custom agents (`docs-aeo-sync`, `skill-hygiene-auditor`, `release-parity-reviewer`), and a pre-installed Node 22 + Python 3.12 test environment |
| `.github/FUNDING.yml` | GitHub Sponsors sidebar | Configures `github: [imsovikde]` for the repository Sponsor button |
| `.github/release.yml` | Release notes generator | Groups auto-generated release notes under `New Skills & Features`, `Bug Fixes`, `Documentation & AEO`, `Dependencies & Automation`, and `Other Changes` |

## What npm scripts validate, test, and build the project?

`package.json` defines root development scripts alongside isolated unit test and audit runners across every code-backed skill.

| Script | Underlying Command | Purpose |
| --- | --- | --- |
| `npm run dev` | `next dev` | Runs the interactive marketplace locally during UI work |
| `npm run build` | `next build` | Generates all 45 static routes, `robots.txt`, and `sitemap.xml` inside `out/` |
| `npm run validate:skills` | `node scripts/validate-skills.cjs` | Verifies skill schemas, `openai.yaml`, PII/path hygiene, and README/manifest parity |
| `npm run skills:sync` | `node scripts/sync-skill-versions.mjs` | Computes SHA-256 skill hashes, bumps modified skills, updates lockfile & catalogs |
| `npm run skills:check` | `node scripts/sync-skill-versions.mjs --check` | Verifies lockfile hashes and manifest version alignment cleanly |
| `npm run skills:versions` | `node scripts/sync-skill-versions.mjs --list` | Prints all tracked skill versions from disk |
| `npm test` | Chained Node.js + Python suite | Runs `validate:skills`, `test:versioning`, and 26 skill test/audit scripts across the catalog |
| `npm run audit:gh-ready` | `node skills/gh-ready/scripts/audit-gh-ready.cjs .` | Scores repository documentation, CI, security, package metadata, and AEO readiness out of 50 |
| `npm pack --dry-run` | npm CLI pack check | Lists the exact file set included in the `@imsovikde/skills` tarball |

Additional skill-specific test scripts in `package.json`: `test:versioning`, `test:delink-github`, `test:score2md`, `test:claude-md-init`, `test:skill-ship`, `test:pdf-vector-engine`, `test:local-systematic-verification-ocr`, `test:gemini-skill-packager`, `test:indian-legal-verification`, `test:readable-pdf`, `test:logocraft`, `test:exam-predictor`, `test:cbse-exam-predictor`, `test:financial-rti-filer`, `test:cic-second-appeal`, `test:rti-filer`, `test:rti-second-appeal`, `test:gh-max`, `test:pr-pilot`, `test:my-ralph-loop`, `test:my-rea`, `test:my-second-brain`, plus structural audits `audit:motioncraft`, `audit:presscraft`, `audit:ars`, `audit:wpcraft`, `audit:apex-bug-hunter`, and `audit:merge-gate`.

## How are GitHub Actions workflows structured?

| Workflow File | Trigger | Permissions & Guardrails |
| --- | --- | --- |
| `.github/workflows/ci.yml` | `pull_request`, `push` (`main`) | `contents: read`; `timeout-minutes: 25`; bounded pip install (`pypdf>=7.0,<8`, `pillow>=11.0,<14`, `pypdfium2>=5.0,<6`); runs `validate:skills`, `audit:gh-ready`, token/PEM scan, `sync-skill-versions.mjs --check --base`, `npm test`, `npm run build`, and `npm pack --dry-run` |
| `.github/workflows/codeql.yml` | `pull_request`, `push` (`main`), weekly cron | Scoped `security-events: write` on analysis job; scans `javascript-typescript`, `python`, `actions` |
| `.github/workflows/dependency-review.yml` | `pull_request` | `contents: read`; `timeout-minutes: 10`; fails on `high` severity advisories |
| `.github/workflows/skill-version-sync.yml` | `pull_request`/`push` touching `skills/**` | Auto-syncs only modified skills on PR branches (`head.repo.full_name == github.repository`) and tags/releases `<skill-name>/v<version>` on `main` pushes |
| `.github/workflows/release-please.yml` & `npm-publish.yml` | Push to `main` / Release published | Creates root `@imsovikde/skills` release PRs; publishes attested npm tarballs (`id-token: write`, `attestations: write`, `actions/attest@v4`, `--provenance`) and GitHub Packages |

## How do static deployments ship to Vercel and Cloudflare Pages?

Per [`docs/deployment.md`](https://github.com/imsovikde/souvik-skills/blob/main/docs/deployment.md), maintainers run full validation (`npm run validate:skills`, `npm test`, `npm run build`) before deploying identical static `out/` directories to both production hosts:

```bash
# Deploy to Vercel production
vercel --prod

# Deploy pre-built static out/ to Cloudflare Pages
npx wrangler pages deploy out --project-name souvik-skills --branch main
```

After deploying, verify HTTP `200` and updated catalog state across `/`, `/skills`, `/skills/<skill-name>`, `/install`, `/docs`, `/llms.txt`, `/llms-full.txt`, `/robots.txt`, `/sitemap.xml`, and `/og-image.png` on both `https://souvik-skills.vercel.app` and `https://souvik-skills.pages.dev`. Note on OIDC publishing (`docs/deployment.md`): both release workflows run `npm install -g npm@latest` before `npm publish` because older bundled npm CLI versions silently skip OIDC trusted publishing tokens.

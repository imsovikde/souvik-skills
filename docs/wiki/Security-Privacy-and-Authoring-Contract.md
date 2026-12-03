# Security, Privacy, and Authoring Contract

Souvik Skills enforces static hygiene checks, zero-telemetry rules, signed commits, multi-language CodeQL scans, and provenance attestations across both source code and published npm artifacts. Contributors authoring new skills or modifying existing workflows must pass every local check and branch rule before merging to `main`.

## How does the repository prevent leaked secrets and personal data?

Every pull request and `npm test` run executes [`scripts/validate-skills.cjs`](https://github.com/imsovikde/souvik-skills/blob/main/scripts/validate-skills.cjs) and `.github/workflows/ci.yml` secret scans before changes can merge. Both checks run completely offline and block tokens, private keys, or personal filesystem paths from entering public history.

| Guardrail Layer | Enforced By | Exact Patterns Blocked |
| --- | --- | --- |
| Skill PII scanner | `scripts/validate-skills.cjs` (`validateSkillPiiHygiene`) | Local Windows/POSIX user home paths (`C:\Users\<user>`, `/home/<user>/`, `/Users/<user>/`), private site handles, nicknames, and author email/name outside manifest metadata or repo-governance skills (`skill-ship`, `delink-github`, `claude-md-init`) |
| Root secret hygiene scan | `.github/workflows/ci.yml` | `npm_` tokens, `ghp_`/`gho_`/`ghu_`/`ghs_`/`ghr_` GitHub tokens, `AKIA` AWS keys, and multi-line PEM private key headers (`-----BEGIN ... PRIVATE KEY-----` followed by key body lines) across all tracked files |
| Telemetry & malware audit | `skills/skill-ship/scripts/preflight.cjs` | Analytics SDKs, background tracking calls, and missing required manifests when adopting skills |
| URL hostname parsing | `skills/delink-github/scripts/delink.py` (`is_github_url`) | Uses `urllib.parse.urlparse` on HTTP/HTTPS hostnames (`github.com` and `*.github.com`) rather than unanchored substring checks |

Skills do not embed analytics SDKs or background telemetry beacons. Skills that touch external endpoints (such as WordPress REST in `wpcraft`, public media probing in `universal-video-downloader`, `agy-skill-installer`, `score2md`, exam paper lookups, or RTI portal lookups) perform outbound requests only when directly invoked by the operator.

## What author rules govern every new or updated skill?

All 29 skill folders follow a unified structural contract verified by `npm run validate:skills`. Review [`guidance.md`](https://github.com/imsovikde/souvik-skills/blob/main/guidance.md) and [`NAMING.md`](https://github.com/imsovikde/souvik-skills/blob/main/NAMING.md) before scaffolding a folder, or copy the starter layout from [skill-md-starter.md](https://gist.github.com/imsovikde/09e7d7fcd0796539f58749e3e534d22a).

| Rule | Exact Specification Verified by `validate-skills.cjs` |
| --- | --- |
| Folder naming | Lowercase kebab-case (`^[a-z0-9]+(?:-[a-z0-9]+)*$`), under 64 characters |
| `SKILL.md` frontmatter | YAML frontmatter containing strictly two keys: `name` (exact folder match) and `description` (`>= 40` chars) |
| `agents/openai.yaml` | Requires `interface.display_name`, `interface.short_description`, and `interface.default_prompt` mentioning `$<skill-name>` |
| `.claude-plugin/plugin.json` | Valid SemVer `X.Y.Z`, matching `name`, aligned with `.claude-plugin/marketplace.json` (`source: "./skills/<name>"`) and `codex-plugin.json` |
| Root isolation rules | Root `.claude-plugin/plugin.json` is banned, `release-please-config.json` must never list `skills/*` entries, and `context.md` files anywhere in the repo fail validation |
| Documentation matrix | Every skill slug, Project/Global/Try-Once install commands, and `$<skill-name>` prompt example must exist in `README.md` |

## What GitHub security workflows and branch rules protect `main`?

The repository combines repository security toggles, automated workflow scanners, and an active branch Ruleset (`Main branch protection`, ID `28631773`) enforcing commit signatures and required CI status checks before code enters `main`.

| Control | Configuration Location | Behavior Enforced |
| --- | --- | --- |
| CodeQL SAST | [`.github/workflows/codeql.yml`](https://github.com/imsovikde/souvik-skills/blob/main/.github/workflows/codeql.yml) | Runs `github/codeql-action/init@v4` and `analyze@v4` matrix across `javascript-typescript`, `python`, and `actions` on PRs, pushes to `main`, and weekly cron (`24 4 * * 1`), scoping `security-events: write` strictly to the `analyze` job |
| Dependency Review & Updates | [`.github/workflows/dependency-review.yml`](https://github.com/imsovikde/souvik-skills/blob/main/.github/workflows/dependency-review.yml), [`.github/dependabot.yml`](https://github.com/imsovikde/souvik-skills/blob/main/.github/dependabot.yml) | Fails PRs on `high` severity dependency additions via `actions/dependency-review-action@v4` and schedules grouped weekly npm + GitHub Actions updates |
| Secret Scanning & Advisories | Live GitHub security settings + [`SECURITY.md`](https://github.com/imsovikde/souvik-skills/blob/main/SECURITY.md) | Secret Scanning, Push Protection, Dependabot alerts/security updates, and Private Vulnerability Reporting active (`imsovikde@gmail.com` fallback, 72-hour ack SLA) |
| Provenance & Attestations | `.github/workflows/release-please.yml`, `.github/workflows/npm-publish.yml` | Runs `actions/attest@v4` (`id-token: write`, `attestations: write`) on packed tarballs and publishes to npm with `--provenance` via OIDC trusted publishing |
| Branch Ruleset (`28631773`) | Repository Rulesets on `~DEFAULT_BRANCH` | Blocks branch deletions and non-fast-forward pushes; enforces signed commits, squash-only PR merges, and passing `Validate and build` check (admin role PR bypass) |

For setting up local SSH or GPG commit signing (`docs/local-commit-setup.md`), configure Git author identity (`user.name`, `user.email`) and enable SSH key signing (`gpg.format ssh`) so every local commit passes GitHub signature verification cleanly without UI merge workarounds.

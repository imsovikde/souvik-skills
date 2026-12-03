# Security Policy

Report security issues privately to the maintainer before public disclosure. Do not open public issues for exposed secrets, credential leaks, path traversal, or script execution risks.

## Supported versions

| Surface | Supported target | Notes |
| --- | --- | --- |
| `@imsovikde/skills` CLI | `0.22.x` (latest on npm) | Security fixes ship on `main` and publish through automated Release Please workflows. |
| Individual skills | Latest per-skill versions on `main` | Tracked via `skills/<skill-name>/.claude-plugin/plugin.json` and `skill-versions.lock.json`. |

## Reporting a vulnerability

1. Preferred channel: Open a private report through [GitHub Security Advisories](https://github.com/imsovikde/souvik-skills/security/advisories/new).
2. Fallback contact: Email `imsovikde@gmail.com` with steps to reproduce, the affected skill or CLI command, and impact details.
3. Expected response timeline: Initial acknowledgment within 72 hours, triage assessment within 7 days, and a coordinated fix or advisory after verification.

## Authorized scope and intended use

Several skills in this catalog automate local environment modifications, repository resets, media probing, remote CMS writes, or public portal lookups.

Browser diagnostics (`browser-triage`) and IDE installation (`agy-skill-installer`) belong only on machines and user profiles you own or administer. Inspect third-party Git repositories before installing external skills into global IDE directories.

WordPress automation (`wpcraft`) performs authenticated REST API and WP-CLI template writes, deletions, and cache purges. Use it only on WordPress sites you own or administer, and verify that any design work respects third-party intellectual property.

Public media tools (`universal-video-downloader`) inspect and download only publicly accessible streams you are authorized to access under platform Terms of Service, copyright law, and age policies (the skill enforces an 18+ confirmation gate for age-restricted media). Do not bypass authentication, DRM, access controls, anti-bot gates, or rate limits.

Repository isolation (`delink-github`) removes inherited Git history and metadata. Run it only on copied repositories you are authorized to reinitialize, and preserve required third-party open-source `LICENSE` and `NOTICE` files.

Exam forecasting (`exam-predictor` and `cbse-exam-predictor`) ranks candidate study topics from past papers and blueprints without guaranteeing exam questions. Respect portal terms and rate limits when fetching public educational documents.

Indian legal and RTI drafting skills (`indian-legal-verification`, `financial-rti-filer`, `cic-second-appeal`, `rti-filer`, `rti-second-appeal`) are automated drafting and formatting aids, not formal legal counsel. Verify all statutory references, facts, and filings yourself before submitting to any authority or court.

## Security scope

Security reports are most helpful when they cover:

- Installer behavior in `bin/souvik-skills.cjs` that writes outside the target `--dest`, `CODEX_HOME/skills`, or `~/.codex/skills` directory.
- Accidental inclusion of tokens, credentials, private traces, or unredacted local machine paths inside `skills/`, `docs/`, `.github/`, or `public/`.
- Unsafe shell, Node.js, or Python execution inside skill scripts.
- Instructions that trigger destructive git, filesystem, browser profile, or remote CMS mutations without confirmation.

## Maintainer handling

Maintainers review each report, rotate or purge exposed artifacts when needed, add regression checks to `scripts/validate-skills.cjs` or skill test suites, and publish a patched release or GitHub Security Advisory.

# Security, Actions, Provenance, and Copilot Agents

Hardening CI, dependency monitoring, and repository AI instructions increases contributor trust while preventing credential leaks and broken workflow alerts.

## Actions and workflow security baseline

- Declare top-level least-privilege `permissions:` (`contents: read` by default; elevate only inside release or security jobs that explicitly need `security-events: write`, `id-token: write`, or `attestations: write`).
- Keep third-party actions pinned cleanly (`actions/checkout@v4`, `actions/setup-node@v4`, `github/codeql-action@v4`, `actions/dependency-review-action@v4`, `actions/attest@v4`), and avoid passing untrusted pull request inputs (`github.event.issue.title`, PR body, branch names) directly into unquoted `run:` shell commands.
- Check CodeQL state via `gh api repos/{owner}/{repo}/code-scanning/default-setup` before adding `.github/workflows/codeql.yml`. Disable Default Setup (`-X PATCH -f state=not-configured`) so GitHub code scanning does not clash between Default and Advanced workflows.
- Add `.github/dependabot.yml` covering every active package ecosystem (`npm`, `pip`, `github-actions`, `cargo`, `gomod`) on a clean weekly cadence with grouped minor/patch updates to prevent Dependabot PR noise.
- Include `actions/dependency-review-action@v4` on `pull_request` workflows to catch vulnerable transitive packages before merge, and attach `actions/attest@v4` (`id-token: write`, `attestations: write`) when publishing release tarballs or binaries.

## Community health and ownership files

Keep these files concise, project-specific, and free of placeholder `<INSERT>` gaps:

- `SECURITY.md`: supported versions, private vulnerability reporting link (`/security/advisories/new`), response expectations, and explicit authorized-use boundaries when tools automate external systems.
- `CODE_OF_CONDUCT.md`: standard Contributor Covenant 2.1 with a working contact channel.
- `CONTRIBUTING.md`: exact local dev setup, test/lint commands, commit signing/attribution expectations, and branch rules.
- `SUPPORT.md`: routes usage questions to GitHub Discussions, reproducible bugs to Issue Forms, and vulnerabilities to private Security Advisories.
- `.github/CODEOWNERS`: default owner rule (`* @<owner>`) matching maintainers who actually review changes.

## Populating the GitHub Agents tab

1. `.github/copilot-instructions.md`: short architectural map, exact build/test commands, commit rules, and links to authoritative project docs rather than repeating them.
2. `.github/instructions/<area>.instructions.md`: YAML frontmatter with `applyTo:` path globs for tests, workflows, scripts, or docs.
3. `.github/agents/<role>.agent.md`: specialized agent profiles (such as release audit or docs-AEO sync roles) surfaced directly inside GitHub Copilot Workspace and coding-agent pickers.
4. Pair with root `AGENTS.md` / `CLAUDE.md` pointers cleanly without duplicating overlapping policy walls.

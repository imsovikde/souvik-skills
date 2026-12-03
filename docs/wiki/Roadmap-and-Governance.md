# Roadmap and Governance

This page outlines open contributor priorities, communication channels, citation standards, licensing rules, and repository governance for Souvik Skills.

## How can contributors join the roadmap?

Contributors can propose new self-contained skills or pick up scoped tooling improvements via open starter issues tagged `good first issue` and `help wanted`. Browse active priorities in [Ideas Discussion #87](https://github.com/imsovikde/souvik-skills/discussions/87) before opening a large pull request so work aligns with repository conventions.

| Area | Open Tracking Ticket | Scope |
| --- | --- | --- |
| AEO feed validation | [Issue #88](https://github.com/imsovikde/souvik-skills/issues/88) | Verify `llms.txt` / `public/llms.txt` parity and full skill coverage inside `scripts/validate-skills.cjs` |
| CLI installer tests | [Issue #89](https://github.com/imsovikde/souvik-skills/issues/89) | Add automated Node.js unit tests covering `bin/souvik-skills.cjs` flags (`list --json`, `--dest`, `--force`) |
| Static build QA | [Issue #90](https://github.com/imsovikde/souvik-skills/issues/90) | Add a post-build check validating exported HTML/JSON-LD and internal links inside `out/` |

## Where should questions, bugs, and security reports go?

Route each request to the right channel per [`SUPPORT.md`](https://github.com/imsovikde/souvik-skills/blob/main/SUPPORT.md) so maintainers triage fixes cleanly without disclosing sensitive details publicly:

| Need | Target Channel |
| --- | --- |
| General questions and setup snippets | [Q&A FAQ Hub #86](https://github.com/imsovikde/souvik-skills/discussions/86) or [Discussions](https://github.com/imsovikde/souvik-skills/discussions) |
| Bug reports or new skill proposals | [GitHub Issues](https://github.com/imsovikde/souvik-skills/issues/new/choose) (`bug_report.yml` or `feature_request.yml`) |
| Workflow demos and examples | [Show and tell](https://github.com/imsovikde/souvik-skills/discussions/categories/show-and-tell) |
| Security flaws, token exposure, or command execution risks | Private [GitHub Security Advisories](https://github.com/imsovikde/souvik-skills/security/advisories/new) or `imsovikde@gmail.com` per `SECURITY.md` |

## What governance, attribution, and sponsorship rules apply?

All repository pull requests follow [`CONTRIBUTING.md`](https://github.com/imsovikde/souvik-skills/blob/main/CONTRIBUTING.md), [`CODE_OF_CONDUCT.md`](https://github.com/imsovikde/souvik-skills/blob/main/CODE_OF_CONDUCT.md), and [`AGENTS.md`](https://github.com/imsovikde/souvik-skills/blob/main/AGENTS.md):
- Commits belong cleanly to human authors (`Souvik Dey <imsovikde@gmail.com>` for maintainer commits) without `Co-Authored-By` AI trailers or unsigned direct pushes to `main`.
- Repository-wide code follows the MIT License in [`LICENSE`](https://github.com/imsovikde/souvik-skills/blob/main/LICENSE) unless an individual skill folder includes explicit upstream notices.
- Technical and academic references can cite [`CITATION.cff`](https://github.com/imsovikde/souvik-skills/blob/main/CITATION.cff) (`cff-version: 1.2.0`) directly from GitHub's **Cite this repository** sidebar widget.
- Ongoing open-source maintenance can be supported through [GitHub Sponsors](https://github.com/sponsors/imsovikde) (`.github/FUNDING.yml`).

# Getting Started

This guide walks new users through installing skills in under 60 seconds and helps developers clone, test, and build the Souvik Skills repository cleanly on Windows, macOS, or Linux.

## What prerequisites do you need?

Node.js `>= 20.9.0` (`engines.node` in [`package.json`](https://github.com/imsovikde/souvik-skills/blob/main/package.json)) is required to run the `@imsovikde/skills` CLI, run validation checks, and build the static Next.js marketplace. Python `3.12+` is required only if you run the 20 skills backed by `.py` scripts (such as PDF compression, OCR, music conversion, exam prediction, browser storage triage, GitHub surface auditing, PR orchestration, autonomous loop state tracking, reverse-engineering workbench analysis, or Indian RTI workflows) or run the full local `npm test` suite, which expects `pypdf`, `pillow`, and `pypdfium2`.

| Workload | Required Runtime | Extra Packages | Secrets Needed |
| --- | --- | --- | --- |
| Installing skills with CLI (`npx @imsovikde/skills` / `npx skills`) | Node.js `>= 20.9.0` | None | None |
| Building static web marketplace (`npm run build`) | Node.js `>= 20.9.0` | `npm install` devDependencies | None |
| Running full `npm test` suite locally | Node.js `>= 20.9.0` + Python `3.12+` | `pypdf>=7.0,<8`, `pillow>=11.0,<14`, `pypdfium2>=5.0,<6` | None |
| Deploying static `out/` bundles | Node.js `>= 20.9.0` | `vercel` or `wrangler` CLI | Interactive CLI login session |

## How do I install a skill in under 60 seconds?

First-time users can list every skill, install one skill for their coding agent, or install all 32 skills for OpenAI Codex in three commands without cloning the repository. Wait until Codex restarts after installing skills so it reloads `SKILL.md` frontmatter and `agents/openai.yaml` metadata.

```bash
# 1. Inspect available skill names and current versions
npx -y @imsovikde/skills list

# 2. Install one skill into a project directory (replace <agent> with codex, claude-code, cursor, gemini-cli, opencode, antigravity, or github-copilot)
npx -y skills add imsovikde/souvik-skills --skill gh-ready --agent codex

# 3. Install all 32 skills globally into Codex (~/.codex/skills or %USERPROFILE%\.codex\skills)
npx -y @imsovikde/skills install all --force
```

For Claude Code and Claude Cowork, register the repository once as a plugin marketplace and install individual entries by name:

```text
/plugin marketplace add imsovikde/souvik-skills
/plugin install gh-ready@souvik-skills
```

To stream a skill prompt ephemerally into an interactive agent CLI without writing files into your workspace:

```bash
npx -y skills use imsovikde/souvik-skills@gh-ready | codex
```

Copyable quickstart script gist: [souvik-skills-quickstart.sh](https://gist.github.com/imsovikde/ec3045388caec01b6a0a2a42705a6738).

## How do I clone, test, and build the repository locally?

Maintainers and contributors run all offline validation, unit test, and Next.js static export checks without setting any environment variables or API keys.

```bash
git clone https://github.com/imsovikde/souvik-skills.git
cd souvik-skills
npm install

# Install Python test dependencies used by PDF/RTI/OCR test suites
python -m pip install --upgrade pip "pypdf>=7.0,<8" "pillow>=11.0,<14" "pypdfium2>=5.0,<6"

# Run full validation, version lock checks, test suites, static export, and package dry run
npm run validate:skills
npm run skills:check
npm test
npm run build
npm pack --dry-run
npm run audit:gh-ready
```

Look closely at what each command covers in practice:
- `npm run validate:skills` checks frontmatter syntax, `openai.yaml`, PII leaks, and README/manifest parity.
- `npm run skills:check` compares computed SHA-256 folder digests against `skill-versions.lock.json`.
- `npm test` chains `validate:skills`, `test:versioning`, and 24 skill-specific Node.js and Python test/audit scripts.
- `npm run build` outputs the 44 static routes plus XML, text, and image files into `out/`.
- `npm pack --dry-run` verifies the exact tarball payload (`package.json` `files` array) before any release.

## How does the local web marketplace run without secrets?

Souvik Skills reads all skill metadata directly from disk inside `lib/skills.js` at build time rather than querying a remote API or database. Running `npm run dev` starts the interactive Next.js App Router catalog (`/` homepage, `/skills` searchable directory, `/skills/<skill-name>` detail pages, `/install` command generator, `/docs` repository overview, and `/motion` motion tokens and interactive copy feedback) with zero `.env` configuration required. See [`README.md`](https://github.com/imsovikde/souvik-skills/blob/main/README.md) and [Configuration, CI, and Deployment](Configuration-CI-and-Deployment.md) for live hosting targets.

# Contributing to Souvik Skills

Contributions that fix bugs, improve documentation, harden validation scripts, or add clean, self-contained agent skills are welcome.

## Standards

- Read [`guidance.md`](guidance.md) and [`NAMING.md`](NAMING.md) before creating or renaming a skill.
- Read [`AGENTS.md`](AGENTS.md) and [`CLAUDE.md`](CLAUDE.md) for commit attribution, verification, and release workflow rules.
- Keep each skill self-contained under `skills/<skill-name>/` with only `name` and `description` in `SKILL.md` YAML frontmatter.
- Keep `agents/openai.yaml` (`display_name`, `short_description`, `default_prompt` mentioning `$<skill-name>`) and `.claude-plugin/plugin.json` synchronized using `npm run skills:sync`.
- Never commit secrets, tokens, `.env` files, personal traces, local machine paths, or generated caches (`__pycache__/`, `.pytest_cache/`, `out/`, `.next/`).

## Local setup and verification

Install dependencies and run every check before opening a pull request:

```bash
npm install
npm run validate:skills
npm run skills:check
npm test
npm run build
npm pack --dry-run
```

Smoke-test the CLI installer locally:

```bash
node bin/souvik-skills.cjs list
node bin/souvik-skills.cjs install all --dest ./tmp/codex-skills --force
```

## Frontend and motion rules

Before modifying `app/`, `components/`, `lib/`, or `public/`, read [`DESIGN.md`](DESIGN.md) and [`MOTION.md`](MOTION.md). Keep skill routes derived dynamically from `skills/` via `lib/skills.js`, and verify desktop, tablet, and mobile (`360px`, `390px`, `430px`) viewports have zero horizontal overflow.

## Pull request workflow

1. Work on a descriptive feature or fix branch (`feat/...`, `fix/...`, `docs/...`) rather than committing directly to `main`.
2. Ensure commits are authored cleanly without `Co-Authored-By` trailers and pass CI (`Validate and build`, `CodeQL`, and `Dependency Review`).
3. Browse open [`good first issue`](https://github.com/imsovikde/souvik-skills/labels/good%20first%20issue) and [`help wanted`](https://github.com/imsovikde/souvik-skills/labels/help%20wanted) tickets or propose new ideas in [GitHub Discussions](https://github.com/imsovikde/souvik-skills/discussions).

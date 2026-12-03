# Repository Custom Instructions for GitHub Copilot

Souvik Skills is a public AI agent skills directory (`skills/<skill-name>/`), npm CLI installer (`bin/souvik-skills.cjs` for `@imsovikde/skills`), and static Next.js 16 App Router marketplace (`app/`, `components/`, `lib/`, `public/`) owned by Souvik Dey (`imsovikde`).

## Non-Negotiable Repository Rules

1. Read `AGENTS.md`, `guidance.md`, and `NAMING.md` before changing skills or docs, and read `DESIGN.md` and `MOTION.md` before changing frontend UI or animations.
2. Keep every skill self-contained under `skills/<skill-name>/`. `SKILL.md` frontmatter must contain only `name` and `description`, matching the kebab-case folder name.
3. Never hard-code skill lists into the Next.js site (`lib/skills.js` derives pages dynamically from `skills/`).
4. Never commit secrets, tokens, `.env` files, personal traces, local Windows/Unix user paths, or `context.md`.
5. Use plain, direct prose without em dashes, en dashes, or marketing filler in documentation and deliverables.
6. Run `npm run validate:skills`, `npm run skills:check`, `npm test`, and `npm run build` after changes, and report only observed commands and exit codes.
7. Commits must be authored by `Souvik Dey <imsovikde@gmail.com>` with zero AI co-author trailers.

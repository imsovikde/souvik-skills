# FAQ and Troubleshooting

This page answers common installation, Python runtime, lockfile synchronization, commit signing, and security questions for `@imsovikde/skills` users and contributors.

## Why did `souvik-skills install` say a skill already exists?

By default `bin/souvik-skills.cjs install <skill-name>` refuses to overwrite an existing destination folder so custom local edits are never silently destroyed. Pass `--force` to replace the target folder cleanly, or pass `--dest <path>` to unpack into a scratch directory instead.

```bash
npx -y @imsovikde/skills install gh-ready --force
```

## Why didn't Codex load a newly installed skill right away?

OpenAI Codex indexes `SKILL.md` frontmatter and `agents/openai.yaml` metadata at session startup rather than hot-reloading new directories mid-chat. After running `npx @imsovikde/skills install <skill-name>` or updating a skill, restart Codex completely before invoking `$<skill-name>`.

## Why do PDF, OCR, music, exam, or RTI skills ask for Python packages?

Core CLI commands and the static Next.js site require only Node.js `>= 20.9.0`, while domain utilities inside 18 skills execute Python `3.12+` scripts. When running local test suites or calling Python-backed skills directly, install the exact bounded CI packages (`pypdf>=7.0,<8`, `pillow>=11.0,<14`, `pypdfium2>=5.0,<6`) and check the target skill's `references/` folder for specialized optional dependencies (such as OCR engines or FFmpeg).

## Why did pull request CI fail on `sync-skill-versions.mjs --check`?

Any edit under `skills/<skill-name>/` changes that skill's computed SHA-256 content hash inside `skill-versions.lock.json` (`scripts/sync-skill-versions.mjs`). If `.claude-plugin/plugin.json` and `CHANGELOG.md` were not bumped above `origin/main` before pushing, CI rejects the pull request to protect independent per-skill versions. Run `npm run skills:sync` locally (or let `.githooks/pre-commit` sync staged changes after running `npm run hooks:install`), commit the five synchronized manifest/lock files, and push again.

## Why does editing root docs or `app/` files not bump skill versions?

Version isolation (`scripts/sync-skill-versions.mjs`) hashes files strictly inside `skills/<skill-name>/` and ignores top-level documentation, workflows, CLI binaries, and `app/` UI modules. Root changes flow through Conventional Commits into root `@imsovikde/skills` releases managed by Release Please rather than bumping all 30 skills needlessly.

## Why does GitHub commit signing stall on Windows terminals?

When `git` defaults to OpenPGP signing (`gpg.format=openpgp`) inside non-interactive Windows shells or background terminals, `pinentry-w32` can block waiting for a GUI passphrase dialog. Configuring SSH signing with a registered Signing Key (`gpg.format ssh` and `user.signingkey ~/.ssh/id_ed25519_signing.pub`, documented in `docs/local-commit-setup.md`) signs commits non-interactively and earns GitHub's green **Verified** status required by `Main branch protection`.

## Why does `github-copilot` show a different Try Once command?

Unlike `claude-code`, `codex`, `cursor`, `gemini-cli`, `antigravity`, and `opencode`, `github-copilot` configures `cli: null` inside `lib/agents.js`. Calling `commandFor(skillName, "try", "github-copilot")` therefore renders `npx -y skills use imsovikde/souvik-skills@<skill-name> --agent github-copilot` instead of piping stdout into a shell binary.

## Do skills transmit analytics, telemetry, or hidden network requests?

No. Skills never bundle analytics SDKs, usage counters, or background network calls, and `skills/skill-ship/scripts/preflight.cjs` blocks tracking indicators during skill adoption audits. Network calls happen solely when an operator explicitly triggers a skill whose stated workflow queries a remote service (such as WordPress REST in `wpcraft`, public media probing in `universal-video-downloader`, `score2md`, exam paper lookups, or RTI portal checks).

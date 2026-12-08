# CLI and Cross-Agent Install Reference

Souvik Skills distributes skills through two complementary command-line paths: the repository's own `@imsovikde/skills` npm CLI (`bin/souvik-skills.cjs`) for listing skills and installing directly into Codex, and the cross-agent `npx skills` CLI driven by `lib/agents.js`.

## What commands and flags does `bin/souvik-skills.cjs` expose?

The npm binary (`"bin": { "souvik-skills": "bin/souvik-skills.cjs" }` in `package.json`) supports listing available skills, printing JSON metadata, and installing one or all skills into a destination directory while filtering out Python bytecode caches (`__pycache__`, `.pytest_cache`, `.pyc`, `.pyo`). Running an unrecognized subcommand or missing required values throws an error and exits with status code `1`.

| Command | Flags | Behavior |
| --- | --- | --- |
| `souvik-skills` / `help` / `--help` / `-h` | None | Prints usage examples for `list` and `install`. |
| `souvik-skills list` | `--json` | Without `--json`, prints sorted `- <name> (v<version>)` lines. With `--json`, prints `[{"name": "...", "version": "..."}]`. |
| `souvik-skills install <skill-name\|all>` | `--dest <path>`, `--force` | Copies `skills/<skill-name>/` into the resolved destination. Fails if target exists unless `--force` is passed. |

Destination directory precedence in [`bin/souvik-skills.cjs`](https://github.com/imsovikde/souvik-skills/blob/main/bin/souvik-skills.cjs):
1. Explicit `--dest <path>` argument (resolved with `path.resolve(value)`).
2. `$CODEX_HOME/skills` when the `CODEX_HOME` environment variable is set.
3. Default fallback `path.join(os.homedir(), ".codex", "skills")` (`%USERPROFILE%\.codex\skills` on Windows, `~/.codex/skills` on macOS and Linux).

```bash
# Machine-readable catalog output
npx -y @imsovikde/skills list --json

# Install a single skill into a custom directory and replace any prior copy
npx -y @imsovikde/skills install gh-ready --dest ./tmp/skills --force

# Install all 32 skills into the active Codex home directory
npx -y @imsovikde/skills install all --force
```

After running `install`, `bin/souvik-skills.cjs` prints `Installed <skill-name> (v<version>) to <destination>` for each folder and reminds you: `Restart Codex to pick up newly installed skills.`

## How do cross-agent installs work across all 7 harnesses?

Every skill uses the shared `SKILL.md` frontmatter and `agents/openai.yaml` structure, so [`lib/agents.js`](https://github.com/imsovikde/souvik-skills/blob/main/lib/agents.js) maps three standard installation modes (`project`, `global`, and `try`) across seven supported agent tools.

| Agent (`--agent` ID) | Binary (`agent.cli`) | Project Destination (`lib/agents.js`) | Try-Once Behavior (`commandFor`) |
| --- | --- | --- | --- |
| `claude-code` | `claude` | `.claude/skills` | `npx -y skills use imsovikde/souvik-skills@<skill> \| claude` |
| `codex` | `codex` | `.codex/skills` | `npx -y skills use imsovikde/souvik-skills@<skill> \| codex` |
| `cursor` | `cursor` | `.cursor/skills` | `npx -y skills use imsovikde/souvik-skills@<skill> \| cursor` |
| `gemini-cli` | `gemini` | `.gemini/skills` | `npx -y skills use imsovikde/souvik-skills@<skill> \| gemini` |
| `antigravity` | `antigravity` | `.agents/skills` | `npx -y skills use imsovikde/souvik-skills@<skill> \| antigravity` |
| `opencode` | `opencode` | `.opencode/skills` | `npx -y skills use imsovikde/souvik-skills@<skill> \| opencode` |
| `github-copilot` | `null` | `.github/copilot/skills` | `npx -y skills use imsovikde/souvik-skills@<skill> --agent github-copilot` |

Notice the `github-copilot` detail in `lib/agents.js`: because `github-copilot` sets `cli: null`, the Try Once command omits shell piping (`| <cli>`) and appends `--agent github-copilot` instead. For Claude Code plugin installs, add the marketplace once (`/plugin marketplace add imsovikde/souvik-skills`), install plugins (`/plugin install <skill-name>@souvik-skills`), and refresh future updates with `/plugin marketplace update souvik-skills`.

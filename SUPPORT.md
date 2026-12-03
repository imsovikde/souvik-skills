# Support

This page routes usage questions, bug reports, feature requests, and security issues to the right channel.

## Channel routing

| Need | Where to go |
| --- | --- |
| Usage questions, setup help, and workflow ideas | [GitHub Discussions](https://github.com/imsovikde/souvik-skills/discussions) |
| Reproducible bugs in skills, CLI, or site routes | [Bug Report Form](https://github.com/imsovikde/souvik-skills/issues/new?template=bug_report.yml) |
| New skill proposals or feature enhancements | [Feature Request Form](https://github.com/imsovikde/souvik-skills/issues/new?template=feature_request.yml) |
| Security vulnerabilities or exposed secrets | [`SECURITY.md`](SECURITY.md) / [Private Security Advisories](https://github.com/imsovikde/souvik-skills/security/advisories/new) |

## Before opening a thread

1. Check that you are running the latest published CLI release (`npm view @imsovikde/skills version`) and inspect available skills (`npx @imsovikde/skills list`).
2. Confirm your Node.js version is `>= 20.9.0` (and Python 3.12+ for Python-backed skills).
3. Include your operating system, target agent (`claude-code`, `codex`, `cursor`, `gemini-cli`, `opencode`, `antigravity`, or `github-copilot`), exact command run, and terminal output with personal paths redacted.

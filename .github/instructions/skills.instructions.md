---
applyTo: "skills/**"
---

# Skill Folder Authoring Instructions

- Maintain exact parity across `skills/<name>/SKILL.md`, `skills/<name>/agents/openai.yaml`, `skills/<name>/.claude-plugin/plugin.json`, `skills/<name>/CHANGELOG.md`, `skill-versions.lock.json`, `.claude-plugin/marketplace.json`, and `codex-plugin.json`.
- Run `npm run skills:sync` after modifying any file inside `skills/<name>/` so only the edited skill's independent SemVer version bumps.
- Keep `SKILL.md` YAML frontmatter restricted to `name` and `description` (`description.length >= 40`), and ensure `agents/openai.yaml` `default_prompt` mentions `$<name>`.
- Never include telemetry SDKs, tracking beacons, hardcoded credentials, personal identifiers, or local user paths (`C:\Users\<user>`, `/Users/<user>`, `/home/<user>`).
- When updating or adding skills, verify `README.md`, `llms.txt`, `llms-full.txt`, and `scripts/validate-skills.cjs` pass (`npm run validate:skills` and `node skills/skill-ship/scripts/preflight.cjs skills/<name>`).

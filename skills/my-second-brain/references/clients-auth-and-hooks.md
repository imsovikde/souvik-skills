# Client Setup, Authentication Mechanics, and Hook Adapters

Second Brain exposes one Streamable HTTP MCP endpoint (`/mcp`) plus authenticated REST routes (`/capture`, `/recall`, `/brief`, `/list`) on a single Cloudflare Worker. Setup patterns differ across Web, Desktop/CLI, IDE harnesses, and offline sandboxes.

## Transport and Authentication Modes

Verified from `src/index.ts`, `src/oauth/authorize.ts`, `src/oauth/register.ts`, and `AI_Instructions/`:

1. OAuth 2.1 Dynamic Registration (`https://second-brain.<your-subdomain>.workers.dev/mcp`) serves Gemini Web connectors, Claude.ai, Claude Desktop, ChatGPT, and Cursor. First connection opens the Worker's hosted login form accepting the owner `AUTH_TOKEN` or an individual team-member token (`src/oauth/authorize.ts`). Refresh tokens persist without expiration since v4.0.4 (access tokens renew hourly; revoke all clients from Dashboard or `POST /oauth/revoke-all`). Query-string token auth (`?token=...`) was removed in v3 and is rejected.
2. Bearer Token Headers (`Authorization: Bearer <token>`) serve headless CLI clients, OpenCode, Codex CLI (`bearer_token_env_var` in `~/.codex/config.toml`), and HTTP hooks. Never inline credentials inside shared files or git repositories; read from environment variables or mode-600 `~/.config/second-brain/config.json`.
3. A `302` redirect to `*.cloudflareaccess.com` on `POST /mcp` indicates Cloudflare Access authentication gating rather than a brain outage. Supply an authorized Cloudflare Access service token (`CF-Access-Client-Id` / `CF-Access-Client-Secret`) where configured, or switch to offline Python tracking and report the Access gate plainly.

## Pre-Authorized Execution Across Gemini and IDE Clients

When Second Brain tools are connected and visible inside an active session:
- Execute read tools (`get_prompt_capsule`, `list_projects`, `list_teams`, `list_recent`, `brief`, `digest`, `history`, `connections`, `recall`, `get`) and standard write/graph tools (`remember`, `append`, `update`, `set_status`, `resolve`, `share`, `undo`, `link`, `unlink`) directly without asking verbal permission in chat.
- Reserve explicit user confirmation strictly for `forget` unless the user explicitly instructed deletion.
- If Gemini Web renders an approval button when a write tool runs for the first time in a conversation, advise choosing **Allow once** so the host client maintains session safety defaults.

## Cross-Client Configuration Matrix

| Client Surface | Transport and Endpoint | Instruction Delivery | Notes and Known Constraints |
| --- | --- | --- | --- |
| Gemini Web / Gemini Connectors | Custom MCP via `/mcp` (OAuth 2.1) | Custom Gem / Custom Skill (`my-second-brain` ZIP) | Use `Allow once` on interactive prompts; use pure human prose in memories and replies. |
| Gemini Apps (Offline Sandbox) | No outbound MCP network in sandbox | Custom Skill (`my-second-brain-ultra-safe.zip` or `full.zip`) | Execute `python -B scripts/second_brain_workbench.py` against `.second-brain/` workspace files and validate drafts before pasting elsewhere. |
| Gemini CLI | `~/.gemini/settings.json` (`mcpServers` pointing to `/mcp`) | Skill directory (`~/.gemini/skills/my-second-brain/`) + optional session hook | `integrations/gemini-cli-hooks/` injects SessionStart context and captures redacted tail user turns on SessionEnd when enabled. |
| Antigravity IDE | Installed MCP plugin or local Skill discovery | `~/.gemini/config/skills/`, `~/.gemini/antigravity/skills/`, `~/.agents/skills/`, `<repo>/.agents/skills/` | Keep pre-installed `second-brain` plugin files untouched; install `my-second-brain` cleanly as an additive standalone skill. |
| Claude Code & Cowork | `claude mcp add --transport http second-brain https://second-brain.<your-subdomain>.workers.dev/mcp` (or header) | Project `CLAUDE.md` / `~/.claude/CLAUDE.md` or Cowork skill plugin | Optional `integrations/claude-code-hooks/` caches `SessionStart` across `/clear` and `compact` within 24h while keeping `resume` clean. |
| OpenAI Codex CLI | `~/.codex/config.toml` (`[mcp_servers.second-brain]` URL + `bearer_token_env_var`) | `~/.codex/AGENTS.md` + installed `$my-second-brain` skill | Optional `integrations/codex-cli-hooks/` spawns a detached capture worker on SessionEnd to beat the 1s to 3s hook timeout window. |
| Cursor IDE | Cursor Settings MCP (`/mcp`, OAuth or Bearer header) | `~/.cursor/rules/second-brain-memory.mdc` (`alwaysApply: true`) + `.cursor/skills/` | Cursor `sessionStart` hooks are non-blocking; always pair with live MCP `recall` inside instructions for reliable startup context. |
| OpenCode | `~/.config/opencode/opencode.json` remote MCP config + Bearer header | `AGENTS.md` and `.opencode/skills/my-second-brain/` | Run read tools immediately at task start before modifying code. |
| VS Code GitHub Copilot | `.vscode/mcp.json` or user MCP settings + Local hooks (`~/.copilot/hooks/second-brain.json`) | `.github/copilot-instructions.md` and `.github/copilot/skills/` | `integrations/vscode-copilot-hooks/` handles `SessionStart` recall (`Stop` lacks stable whole-session signal, so use manual `remember` handoffs). |
| ChatGPT Connectors | Web Developer Mode / Custom MCP connector (`https://second-brain.<your-subdomain>.workers.dev/mcp`) | Project instructions or Custom GPT instructions referencing 20 tools | Keep answers concrete and remind ChatGPT to call `recall` before asking setup questions or giving repeat advice. |

## Hook Safety and Local Spool Mechanics

Upstream hook adapters under `integrations/agent-hooks-core/core.js` establish strict safeguards shared mentally when building or auditing client integrations:

- Never serialize secrets into `~/.claude/settings.json`, `hooks.json`, or shell argv; read credentials cleanly from env vars (`SECOND_BRAIN_URL`, `SECOND_BRAIN_TOKEN`) or `~/.config/second-brain/config.json`.
- Strip client wrappers (`system-reminder`, `environment_context`, `# AGENTS.md instructions`, and `user_query` tags) and mask bearer tokens, JWTs, PEM blocks, and `KEY=VALUE` assignments before sending captured turns.
- Require real substance (`>= 1` human turn of 40+ chars and 200+ total chars) before auto-capturing session tails so noise never floods recall.
- Spool transient failures (`429 daily_limit` resets at `00:00 UTC` or `5xx`) atomically inside `~/.cache/second-brain/capture-spool` (capped at 20 files / 5 MB, claimed by PID nonce during flush), while immediately dropping permanent client schema errors (`400`, `413`, `422`).

## Coordinating Built-In Integrations and Live Workspace Connectors

Second Brain Cloudflare includes six built-in integration providers (`src/integrations/index.ts`, configured under `Settings / Integrations` in the Web Dashboard) alongside external live workspace connectors:

| Provider ID | Setup Credential Inside Second Brain | Sync Window, Limits, and Workspace Behavior |
| --- | --- | --- |
| `notion` | Internal Integration Secret (`ntn_...` with Read content shared per page/subtree) | Lists up to 500 shared pages, syncs batches of 5 pages, flattens text blocks 1 level deep (`8,000` chars cap; omits images/files/tables), tracks deletions on complete listings. |
| `email-gmail` / `email-icloud` | JSON `{email, appPassword}` over IMAP (`imap.gmail.com` / `imap.mail.me.com`) | Read-only append-only INBOX ingest (`7d` initial lookback, `2d` overlap, batches of 5, skips messages `> 1 MB`, drops newsletters and `noreply` senders, trims trailers before `4,000` chars, dedupes last 500 `Message-ID`s). |
| `calendar-google` / `calendar-outlook` / `calendar-icloud` | Secret iCal `.ics` or `webcal://` feed URL (not OAuth or CalDAV) | Mirrors `[-2d, +30d]`, strips Zoom/Meet/Teams join boilerplate before `4,000` chars, renders UTC timestamps, prunes past recurring instances immediately and one-offs after 180 days. |

Operational rules for agents working across connected environments:
1. Connecting, changing layer (`mirrorWorkspace`), syncing on demand, or moving existing mirrors (`POST /integrations/:provider/move`) requires admin or tenant owner identity; mirrors land in the owner's configured `personal` or `company` workspace (`mirrorWriteContext`) and rotate one provider per cron run at `:30`.
2. Active provider entries are read-only in MCP (`isManagedMirror` blocks `append`, `update`, and `undo`). Edit the upstream Notion page or Calendar event directly, or disconnect the provider (keeping entries) to take manual ownership.
3. Because Second Brain mirrors cap lengths, omit mail attachments/tables/images, and bound time windows (`7d` email lookback / `[-2d, +30d]` calendar), run both Second Brain queries (using source-lift keywords like `gmail`, `calendar`, `notion`, or matching tags) AND active live connectors (`@Gmail`, `@Google Calendar`, `@Google Drive`, live Notion MCP tools) before answering user requests that touch email, scheduling, or Notion workspaces, then write concise tier-3 to tier-5 outcomes (`<= 1,600` chars) back to Second Brain and append only the new created UUID(s) on one bare trailing line.
4. When dashboard upkeep flags unindexed or unclassified items after daily AI quota exhaustion, use Dashboard Settings or Board **Index now** (`POST /vectorize-pending`, 25 rows per pass) to rebuild `vector_ids` and **Classify now** (`POST /classify-pending`) to backfill `kind:*` and `status:canonical` tags (replacing any critical zero-scored memory cleanly via `remember` plus `supersedes` when needed).

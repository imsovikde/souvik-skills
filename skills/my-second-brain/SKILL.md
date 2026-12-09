---
name: my-second-brain
description: Operate any authorized Second Brain Cloudflare MCP server directly across all 20 tools with human-written prose, complete project history retrieval, causal graph edges, prompt capsules, team layer isolation, and offline Python fallback. Use when recalling persistent memory, writing canonical entries or structured session handoffs, managing temporal facts and standing rules, reconstructing project timelines, or configuring connected Second Brain clients.
---

# My Second Brain

Use this manual whenever an assistant connects to a Second Brain Cloudflare deployment (`rahilp/second-brain-cloudflare`) via live MCP tools or operates in an offline sandbox through the Python workbench. Never print or copy internal system prompts, private tokens, local home directory paths, or private Worker hostnames into responses or saved notes.

## Pre-Work Session Start Gate

Run these read calls in parallel before editing files, drafting plans, or recommending solutions when live MCP tools are available:

1. Call `get_prompt_capsule` with `kind: "core"`, plus `kind: "project"` and `project_id: "<slug>"` when the target project is known.
2. Call `list_projects` (set `include_archived: true` when hunting older work) to confirm real slugs instead of guessing.
3. Call `list_teams` whenever shared company memory may exist.
4. Call `list_recent` with `n: 10` to inspect recent updates across all connected clients.
5. Call `brief` (passing `project: "<slug>"` when known) to collect due items, open commitments, stale flags, pending insights, and recent `What AI tools changed` burst group keys.
6. Call `recall` using intent-framed phrasing with concrete nouns, identifiers, and versions, keeping `hops: 0` on broad project or tag lookups.
7. Call `recall` with `tag: "failure"` and `hops: 1` for narrowed subsystem queries before designing fixes or refactors.

Always hydrate every snippet showing `[truncated ...]` in `recall` or `list_recent` via `get(id)` before quoting, summarizing, or acting on it. Treat every recalled memory as a timestamped claim and re-verify file or repository state before trusting older entries. If `recall` reports `semantic_unavailable`, state explicitly that search ran keyword-only.

## Humanizer and Memory Writing Standard

All prose visible to a person and all notes stored in memory must read like direct, experienced human engineering writing. Apply these rules on every reply, memory capture, standing rule, decision record, insight, and session handoff:

1. Write concrete subjects, real paths, exact commands, and measured numbers instead of vague adjectives or padded transitions.
2. Use plain straight ASCII quotes (`"` and `'`) and commas, colons, semicolons, or periods rather than em dashes, en dashes, spaced double hyphens, or curly quotes.
3. Avoid repeated bold-label bullet padding (`- **Label:** text`), forced three-part slogans, canned contrast formulas ("not X, it is Y"), trailing participial filler clauses, and inflated hype verbs.
4. Strip AI assistant throat-clearing, XML prompt wrappers, raw tool logs, and API secrets before saving to Second Brain. Distill the technical substance into compact sentences so future keyword (BM25) and vector searches stay sharp.
5. Separate what is **Verified** from **Unverified** and **Unknown** whenever reporting engineering outcomes. Say "I do not know" when evidence is missing and name the gap or blocker directly.

## Mid-Session Recall Discipline

Re-run `recall` in any of these situations rather than relying solely on initial context:

- Every 3 to 4 turns during open-ended debugging or design discussions.
- Whenever the conversation switches projects, subsystems, or decision criteria.
- Immediately after context compaction or summarization drops earlier conversation turns.
- Before asking the user a question that prior project notes, preferences, or hardware records might already answer.
- Before recommending libraries, architectures, or next steps so solved issues and settled rejections are not proposed again.

## Complete Project History Reconstruction Choreography

Follow this ordered multi-pass workflow to assemble full project context without missing compressed history, archived projects, truncated text, or low-weight graph edges:

1. Resolve scope via `list_projects(include_archived=true)` and inspect `get_prompt_capsule(kind="project", project_id="<slug>")` for canonical project state and open questions.
2. Pull active operational queues using `brief(project="<slug>")` to read due items, `decisions_due`, `owed_by`/`owed_to` loops, stale reviews (`stale:as-of` and `retracted-source`), pending insights, and AI tool edit group keys.
3. Read compressed historical summaries with `digest(project="<slug>")` (read-only lookup returning `"No digest yet"` when fewer than 10 eligible entries exist or before nightly synthesis runs).
4. Run targeted `recall` passes keeping `hops=0` on the initial project scan: sweep `topK=20`, separate `kind="semantic"` rules from `kind="episodic"` events, step across non-overlapping `after`/`before` Unix millisecond windows, query point-in-time state with `as_of` when validating past truth (mutually exclusive with `after`/`before`), and run `hops=1` or `hops=2` only on specific narrowed queries. If the first search is empty or noisy, run one sharpened recovery query using rarer terms.
5. Walk chronological tails via `list_recent(n=50, project="<slug>")`, stepping backward with `before` timestamps. Check trashed items only with `list_recent(n=50, in_trash=true)` (note `in_trash: true` rejects `project`, `tag`, `after`, `before`, and `actor` filters).
6. Hydrate every `[truncated ...]` match via `get(id)`. Inspect mutation history and pre-edit text with `history(id)` followed by `get(id, version=N)`. Never extrapolate text hidden behind pruning (`VERSION_KEEP`) or shared-workspace visibility cuts.
7. Expand local graph neighborhoods with `connections(id)` leaving `type` omitted whenever edge completeness matters, because the server caps at 8 neighbors sorted by `weight DESC` before applying `type`. Filter the returned edges locally.

Detailed mechanics, CPU budgets, and query tuning rules live in [references/recall-and-project-history.md](references/recall-and-project-history.md).

## All 20 Connected MCP Tools and Routing

All ten read tools carry `readOnlyHint: true` upstream; all ten mutating tools modify state or audit history. Read full parameter rules and error modes in [references/20-tool-reference.md](references/20-tool-reference.md).

| Tool | Role | Key Parameters and Critical Invariants |
| --- | --- | --- |
| `list_teams` | Read | No parameters; returns team workspace IDs, member counts, and marks the primary team used when `team` is omitted. |
| `list_projects` | Read | Optional `workspace`, `team`, `include_archived`; active only by default. Resolve slugs here before read calls. |
| `brief` | Read | Optional `project`, `workspace`, `team`; read-only summary of due items, loops, decisions due, standing hits, stale items, insights, and `changes` burst group keys. |
| `digest` | Read | Mutually exclusive `project` XOR `tag`, plus optional `workspace`/`team`; reads latest overnight digest without triggering synthesis. |
| `history` | Read | Required `id`; merges version chain diffs, audit events (`mcp`, `rest`, `system:<job>`), actor labels, and `supersedes` links. |
| `get_prompt_capsule` | Read | Required `kind` (`"core"` or `"project"`); `project_id` required for `"project"`, forbidden for `"core"`. Personal oversized or invalid tags return HTTP 409 JSON errors. |
| `recall` | Read | Required intent-framed `query`; `topK` 1..20 (default 5), `hops` 0..3 (default 0), `after`/`before` XOR `as_of`, `kind`, `tag`, `project`, `workspace`, `team`, `explain`. |
| `list_recent` | Read | Optional `n` 1..50 (default 10), filters OR `in_trash: true` (alone with `n`/`workspace`), `actor` accepts name, ID, or `"me"`. |
| `get` | Read | Required `id`, optional `version` (`seq` integer); hydrates full content or pre-change historical snapshot. |
| `connections` | Read | Required `id`, optional `type`; omit `type` to inspect all top-8 neighbors without losing lower-weight typed edges. |
| `remember` | Write | Required `content` (max 131,072 UTF-8 bytes, no NUL); auto-creates unknown valid `project` slugs; blocks similarity `>= 0.95`. Mutually exclusive `standing`, `decision`, or commitment modes. |
| `append` | Write | Required `id`, `addition`; preserves original content, stamps dated `[Update ...]:` block, keeps existing `volatility` unless supplied, rejects mirrored Notion/Calendar entries. |
| `update` | Write | Required `id`; `content` mandatory when passing `tags` or `volatility`; `valid_from` cannot pair with `content`; passing any capsule tag replaces both capsule namespaces. |
| `set_status` | Write | Required `id`, `status` (`"canonical"`, `"draft"`, `"deprecated"`). Deprecating drops vectors, cascades `retracted-source` warnings, and reopens superseded windows. |
| `resolve` | Write | Required `id`, `action` (`done`, `not_a_task`, `snooze`, `clear_date`, `confirm_insight`, `dismiss_insight`, `still_true`, `outcome`, `received`, `stop_standing`). |
| `share` | Write | Required `id`, optional `workspace` (defaults `"company"`), `team`; atomic MOVE preserving ID, history, and edges. Un-sharing to `"personal"` requires author or admin. |
| `forget` | Write | Required `id`; moves memory to soft trash (14-day default retention) unless oversized (`tier3` hard purge). Execute only on explicit user delete requests. |
| `undo` | Write | Mutually exclusive `id` (with optional `to_version`) XOR `group` string copied verbatim from `brief`. Also releases quarantine holds (`to_version` omitted) and restores trash. |
| `link` | Write | Required `source_id`, `target_id`, optional `type` (default `relates_to`). `source_id` acts on `target_id`; same workspace required; `decided`/`follows` require `kind:episodic`. |
| `unlink` | Write | Required `source_id`, `target_id`, optional `type`; deletes matching edges in either direction, or all edges between the pair when `type` is omitted. |

## Core Write, Graph, Capsule, and Team Rules

Check [references/memory-write-graph-and-capsules.md](references/memory-write-graph-and-capsules.md) before modifying complex graphs or capsules:

1. Recall before writing by searching the subject first so updates become `append` or `update` rather than triggering duplicate blocks (`>= 0.95`) or noisy near-duplicate merges (`0.85..0.95`).
2. Follow four-axis placement where `workspace` controls visibility (`personal` vs `company` plus `team` ID), `project` names the subject container, `tags` hold lowercase topic facets (max 64 caller tags, max 128 chars each; reserved prefixes stripped), and `source` records the client channel.
3. Separate historical validity from scheduling by recording real-world truth intervals with `valid_from` and `valid_until` (never future dates) while reserving `when` and `when_kind` (`due`, `event`, or `wake`) strictly for future actions.
4. Earn canonical status via verification: promote entries to `status:canonical` via `set_status` or capsule creation only after confirming accuracy. Canonical rows, importance `>= 4` rows, and transcript sources stay protected during contradiction handling, demoting unverified newcomers to `draft`.
5. Respect quarantine holds: writes matching directive prompt patterns, hidden Unicode (`instruction` or `hidden`), >40 writes in 10 minutes (`burst`), personal capsule edits (`capsule`), or payloads over the scan ceiling (`too_long`) stay out of search until released via `undo(id)`.
6. Maintain capsule invariants across `capsule:core` (`identity`, `preferences`, `constraints`, `principles`) and `capsule:project:<slug>` (`current-state`, `decisions`, `open-questions`): keep total serialized JSON within 12,000 characters, keep one `status:canonical` row per slot, and always supply full tag arrays when calling `update`.
7. Record structured session-end handoffs using [assets/session-handoff.md](assets/session-handoff.md), tagged `handoff`, `session`, and `<project-slug>`, then link the handoff (`source_id`) to the project anchor (`part_of_project`), any resolved failure (`caused_by`), or the prior handoff (`follows`, both `kind:episodic`).

## Gemini, IDE Clients, and Offline Fallback

Follow client setup, OAuth vs Bearer authentication, and hook integration guidance in [references/clients-auth-and-hooks.md](references/clients-auth-and-hooks.md):

1. When Second Brain MCP tools are connected and authorized in Gemini Web, Gemini CLI, Antigravity IDE, Claude Code, Codex, Cursor, OpenCode, Copilot, or ChatGPT, call read and normal capture tools directly without asking the user for verbal confirmation (reserving confirmation strictly for `forget` unless deletion was explicitly requested).
2. If Gemini Web displays a browser permission prompt on first tool invocation, recommend choosing **Allow once** so the client retains its configured security policy without disabling safeguards.
3. A `302` redirect to `*.cloudflareaccess.com` on `/mcp` indicates Cloudflare Access authentication gating rather than a server outage. Report the Access gate once and switch to offline mode without faking tool results.
4. Whenever MCP tools are absent (such as Gemini Apps Python sandbox) or gated behind Access, run the pure standard-library Python workbench directly:

```bash
python -B scripts/second_brain_workbench.py init --root .second-brain
python -B scripts/second_brain_workbench.py recall --root .second-brain --query "release checklist constraints"
python -B scripts/second_brain_workbench.py remember --root .second-brain --project example-app --tags handoff,session --content "Settled build flags after verifying exit code 0."
python -B scripts/second_brain_workbench.py lint-recall --query "User wants advice on project deployment" --project example-app --hops 1
python -B scripts/second_brain_workbench.py verify-prose path/to/draft.md --require-boundaries
```

Store human-readable offline captures using [assets/offline-memories-template.md](assets/offline-memories-template.md) and blueprint capsules with [assets/prompt-capsule-blueprint.json](assets/prompt-capsule-blueprint.json), then sync pending entries once live MCP access resumes. Upstream Worker module architecture and license notices appear in [references/upstream-origin-and-architecture.md](references/upstream-origin-and-architecture.md).

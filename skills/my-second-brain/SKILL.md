---
name: my-second-brain
description: Operate any authorized Second Brain Cloudflare MCP server across all 20 tools with 0-to-5 importance admission gating, lifespan shaping, 1,600-char neuron-budget chunking, indexability repair, token-light rule lookup, focused replies, 500-char classifier text shaping, Gmail/Calendar/Notion mirror source-lift recall, prompt capsules, bare trailing created-UUID confirmation, and offline Python fallback. Use when recalling project rules, gating or classifying memories, troubleshooting unindexed or zero-importance entries, connecting Gmail/Calendar/Notion sources, writing handoffs, maintaining capsules, or configuring Second Brain clients.
---

# My Second Brain

Use this runbook when connected to `rahilp/second-brain-cloudflare` via live MCP tools or an offline Python sandbox. Keep saved notes and local logs free of wrapper tags, credentials, local home paths, and private Worker hostnames.

## Concise Reply and Bare Created-ID Format

Keep replies direct and centered on the user's request without internal search narration:

1. Answer directly and omit routine Second Brain search logs, tool recaps, or lookup summaries unless relevant or explicitly requested.
2. Omit read, consulted, hydrated, capsule, updated, appended, linked, and resolved memory IDs unless the user asks for sources or an audit trace.
3. When this turn creates new entries via `remember`, append one bare trailing line with only the new UUID(s), zero labels or prose (`<uuid>` or `<uuid1>, <uuid2>`). Omit that line when zero new entries were created.

## Token-Light Startup and History Reconstruction

- Session start (once per chat): call `get_prompt_capsule` (`kind: "core"`, plus `kind: "project"` and `project_id: "<slug>"` when known) and one focused rule or failure `recall` (`hops: 0`; use narrow `hops: 1` only for specific failure chains).
- Conditional expansion: run `list_projects` (`include_archived: true` when missing), `list_teams`, `list_recent`, `brief`, or `digest` only when slugs are unknown, shared workspaces exist, queues matter, or full history is requested. Avoid re-fetching capsules on routine follow-ups unless context compacts or the project changes; call `get(id)` only on `[truncated ...]` hits you rely on.
- Free-plan CPU guard: never combine `hops > 0` with broad `project` or `tag` sweeps (`O(N^3)` MMR CPU ceiling); inspect neighbors via `connections(id)` omitting `type` (`fanoutCap = 8` caps before type filtering). Watch first reads for missing `kind:*` tags or `semantic_unavailable` warnings. Full retrieval details live in [references/recall-and-project-history.md](references/recall-and-project-history.md).

## Zero-to-Five Importance Gate and Neuron Budget

MCP tools accept no numeric `importance` field. Every `remember` inserts `importance_score = 0` and `vector_ids = '[]'`, then triggers asynchronous Llama scoring (`content.slice(0, 500)`) and Vectorize embedding (`CHUNK_MAX_CHARS = 1,600` chars per chunk, 200-char overlap, against Cloudflare's `10,000` neurons/day free cap). Burying key context past char 500 or dumping uncondensed logs exhausts quota and leaves rows unindexed at zero stars.

- Tier `0` (trivial chatter, duplicate, raw stdout, uncondensed log): skip `remember` completely to save daily quota for durable work.
- Tiers `1 to 2` (minor scratch note or temporary reference): save sparingly within `<= 1,600` chars (`1` chunk) with `volatility: "volatile"` or `"state"`.
- Tier `3` (useful working context, fix note, campaign status): single concise `remember` (`<= 1,600` chars) naming project slug, `YYYY-MM-DD`, and outcome inside chars `0..500`, paired with `volatility: "state"`.
- Tiers `4 to 5` (critical decision, goal, durable rule, architecture invariant, root cause): open chars `0..500` with `Decision:`, `Durable rule:`, `Goal:`, or `Root cause:`, avoid hedging (`maybe`, `tentative`, `draft`) in confirmed captures, pair `volatility: "durable"` or `decision: true`, stay within `<= 1,600` chars by default, and wire causal `link` calls.
- Keep MCP writes below burst limits (`<= 40` per 10 min) and scan caps (`<= 32 KB`).

## Lifespan, Causal Links, and Indexability Repair

- Lifespan (`volatility`): set `"durable"` for unchanging rules, goals, and settled decisions (`0.9` recall floor when paired with `importance_score >= 4` or `status:canonical`); set `"state"` for current branches, deployments, or open work; set `"volatile"` for temporary notes (`0.15` floor).
- Causal links (`link` asserts `source_id` toward `target_id` inside one workspace): attach `part_of_project` to project anchors, `caused_by` to upstream root causes, `supersedes` when replacing outdated guidance, and `decided` or `follows` strictly between `kind:episodic` rows.
- Diagnosing and repairing zero-star or unindexed rows: missing `kind:*` tags on recent entries or `semantic_unavailable` during `recall` indicate exhausted Workers AI quota or skipped background jobs (`Recalled: 1` can come from FTS5 keyword fallback even when `vector_ids = '[]'`). Note that `update`, `append`, `undo` quarantine release, and `POST /classify-pending` never write `importance_score`. When `semantic_unavailable` fires, halt bulk MCP writes, log pending notes to `.second-brain/` (keep gitignored), and warn the user. Once quota resets, fix missing vectors via `update` or Dashboard **Index now** (`POST /vectorize-pending`); for critical zero-scored entries, save a concise reframed tier-5 replacement via `remember` plus `supersedes` when distinct, or if `remember` hits a duplicate block (`>= 0.95`), link any unlinked replacement ID via `supersedes` or run `set_status` to `"canonical"` on the original so the `0.9` recall floor holds even though `importance_score` stays `0`.

## Classifier-Ready Text and Connected Integrations

- Mirror connections (`email-gmail`, `email-icloud`, `calendar-google`, `calendar-outlook`, `calendar-icloud`, `notion`, `git-hook`, `obsidian`): recall demotes mirrors and collapses templates unless `query` contains `SOURCE_LIFT_WORDS` (`gmail`, `email`, `calendar`, `meeting`, `notion`, etc.) or matching `tag` (`project` alone never lifts); add `all`, `every`, or `list` to disable template collapse (`recall` remains bounded by `topK <= 20`, so larger sets require `list_recent` pagination or live connectors).
- Mirror limits and live tools: active managed mirrors block `append`, `update`, and `undo`, cap bodies (`4,000` or `8,000` chars), drop attachments and Notion tables/images, and bound sync ranges (`7d` mail, `[-2d, +30d]` calendar). Query live connectors (`@Gmail`, `@Google Calendar`, `@Google Drive`, Notion) alongside Second Brain when gaps matter, then save concise outcomes via `remember`. Full details live in [references/memory-write-graph-and-capsules.md](references/memory-write-graph-and-capsules.md).

## 20 MCP Tools Routing Summary

Full schemas live in [references/20-tool-reference.md](references/20-tool-reference.md):

- Read (`readOnlyHint: true`): `list_teams`, `list_projects` (`include_archived`), `brief`, `digest` (`project` XOR `tag`, needs `>= 10` eligible), `history`, `get_prompt_capsule` (`core` vs `project`, `12 KB` cap), `recall` (`topK` `1..20`, `as_of` XOR `after`/`before`), `list_recent` (`n` `1..50`), `get`, `connections` (omit `type`).
- Write: `remember` (`128 KB` max, check `recall` first to avoid `>= 0.95` dup block, `standing`/`decision`/commitment mutually exclusive), `append`, `update` (`content` required with `tags`/`volatility`; `valid_from` forbids `content`; passing any capsule tag replaces both capsule namespaces), `set_status` (`canonical`/`draft`/`deprecated`), `resolve` (`done`, `not_a_task`, `snooze`, `clear_date`, `confirm_insight`, `dismiss_insight`, `still_true`, `outcome`, `received`, `stop_standing`), `share` (atomic ID-preserving move), `forget` (explicit user request only), `undo`, `link`, `unlink`.
- Author session handoffs with [assets/session-handoff.md](assets/session-handoff.md) and link `follows`, `part_of_project`, and `caused_by`.

## Clients and Offline Python Fallback

Run authorized reads and standard writes directly (asking explicit confirmation only for `forget`, recommending **Allow once** in Gemini Web, and falling back cleanly on Access `302` redirects without fabricating tool calls). Keep `.second-brain/` gitignored when storing local notes. See [references/clients-auth-and-hooks.md](references/clients-auth-and-hooks.md) and [references/upstream-origin-and-architecture.md](references/upstream-origin-and-architecture.md).

```bash
python -B scripts/second_brain_workbench.py init --root .second-brain
python -B scripts/second_brain_workbench.py lint-write --mode remember --expected-kind semantic --expected-importance 5 --json-file payload.json
python -B scripts/second_brain_workbench.py remember --root .second-brain --content "Decision: keep chunks within 1,600 chars." --project core-api --volatility durable
python -B scripts/second_brain_workbench.py check-disclosures --text-file reply.md --expect-zero
```

Pass `--quota-exhausted` on `remember` only when simulating zero-importance / unindexed Cloudflare quota depletion. Store offline captures using [assets/offline-memories-template.md](assets/offline-memories-template.md) and [assets/prompt-capsule-blueprint.json](assets/prompt-capsule-blueprint.json).

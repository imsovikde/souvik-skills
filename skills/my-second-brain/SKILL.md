---
name: my-second-brain
description: Operate any authorized Second Brain Cloudflare MCP server across all 20 tools with token-light rule lookup, focused replies without lookup chatter, 500-char classifier text shaping, Gmail/Calendar/Notion mirror source-lift recall, prompt capsules, bare trailing created-UUID confirmation, and offline Python fallback. Use when recalling project rules, connecting Gmail/Calendar/Notion sources, shaping capture text for background classification, writing handoffs, maintaining capsules, or configuring Second Brain clients.
---

# My Second Brain

Use this runbook when connected to `rahilp/second-brain-cloudflare` via live MCP tools or an offline Python sandbox. Keep saved memory notes free of boilerplate wrapper tags, credentials, local home paths, and private Worker hostnames.

## Concise Reply and Bare Created-ID Format

Keep chat replies brief and centered on the user's task without extra status chatter:

1. Answer the user directly and omit routine Second Brain search logs, tool recaps, or lookup summaries unless relevant or explicitly requested.
2. Omit read, consulted, hydrated, capsule, updated, appended, linked, and resolved memory IDs from replies unless the user asks for sources or an audit trace.
3. When this turn creates new memories via `remember`, append one trailing bare line containing only the new UUID(s), zero labels or prose (`<uuid>` or `<uuid1>, <uuid2>`). Append no extra line when zero new memories were created.

## Token-Light Startup and History Reconstruction

- Session start (once per chat): call `get_prompt_capsule` (`kind: "core"`, plus `kind: "project"` and `project_id: "<slug>"` when known) and one focused rule or failure `recall` (`hops: 0`; use narrow `hops: 1` only for specific bug chains).
- Conditional expansion: run `list_projects` (`include_archived: true` only when missing), `list_teams`, `list_recent`, `brief`, or `digest` only when slugs are unknown, shared workspaces exist, queues matter, or full history was requested. Never re-fetch capsules or `list_recent` on routine follow-up turns unless context compacts or the project switches; call `get(id)` only on `[truncated ...]` hits you act on.
- Free-plan CPU guard: never combine `hops > 0` with broad `project` or `tag` sweeps (`O(N^3)` MMR timeout risk); inspect explicit neighbors via `connections(id)` omitting `type` (since `fanoutCap = 8` caps before type filtering). Full 7-stage timeline steps live in [references/recall-and-project-history.md](references/recall-and-project-history.md).

## Classifier-Ready Text and Connected Integrations

- Classifier window (`src/capture/classify.ts`): background AI inspects only `content.slice(0, 500)` to set `importance` (`1..5`, where `>= 4` prevents auto-overwrite), `kind` (`episodic` or `semantic`, gating `decided` and `follows` links), and `canonical`. Put subject, project slug, dated event or declarative rule, and outcome inside characters `0..500`, omit AI slop, hedging (`maybe`, `draft`, `tentative`), em/en/spaced dashes, curly quotes, XML wrappers, and raw logs, and separate Verified, Unverified, and Unknown boundaries in final prose. Keep unambiguous future dates whitespace-isolated (`2026-12-31`).
- Mirror connections (`email-gmail`, `email-icloud`, `calendar-google`, `calendar-outlook`, `calendar-icloud`, `notion`, `git-hook`, `obsidian`): recall demotes and caps mirrors (`ceil(share * p)`) and collapses similar notices unless `query` contains `SOURCE_LIFT_WORDS` (`gmail`, `email`, `calendar`, `meeting`, `notion`, etc.) or matching `tag` (`project` alone never lifts); add `all`, `every`, or `list` to inspect full sets.
- Mirror limits and live tools: active managed mirrors reject `append`, `update`, and `undo` (`isManagedMirror`), cap bodies (`4,000`/`8,000` chars), drop big mail attachments and Notion tables/images, and bound sync ranges (`7d` mail lookback, `[-2d, +30d]` calendar). Query both Second Brain and live client connectors (`@Gmail`, `@Google Calendar`, `@Google Drive`, Notion) whenever missing ranges or files matter, then save distilled outcomes via `remember`. See [references/memory-write-graph-and-capsules.md](references/memory-write-graph-and-capsules.md).

## 20 MCP Tools Routing Summary

Full parameter rules and error contracts live in [references/20-tool-reference.md](references/20-tool-reference.md):

- Read (`readOnlyHint: true`): `list_teams` (shared IDs), `list_projects` (`include_archived`), `brief` (queues and `undo` group keys), `digest` (`project` XOR `tag`, needs >=10 eligible), `history` (diffs and audit), `get_prompt_capsule` (`core` vs `project`, 12 KB cap), `recall` (`topK` 1..20, `as_of` XOR `after`/`before`, query-profile intent words), `list_recent` (`n` 1..50, `in_trash` alone with `n`/`workspace`), `get` (full body or `version`), `connections` (omit `type`).
- Write: `remember` (128 KB max, recall first to avoid `>= 0.95` dup block, `standing`/`decision`/commitment mutually exclusive, auto-creates valid `project` slugs), `append` (rejects active managed mirrors), `update` (`content` required with `tags`/`volatility`, `valid_from` forbids `content`, passing any capsule tag replaces both namespaces), `set_status` (`canonical`/`draft`/`deprecated`), `resolve` (`done`, `not_a_task`, `snooze`, `clear_date`, `confirm_insight`, `dismiss_insight`, `still_true`, `outcome`, `received`, `stop_standing`), `share` (atomic ID-preserving move), `forget` (confirm explicit delete request first), `undo` (releases quarantine holds, restores trash, reverts versions or `group`, rejects live mirrors), `link` (`source_id` acts on `target_id`, same workspace, `decided`/`follows` require `kind:episodic`), `unlink` (either direction).
- Record handoffs concisely using [assets/session-handoff.md](assets/session-handoff.md) and link `follows` or `caused_by` as needed.

## Clients and Offline Python Fallback

Run authorized read and normal write tools directly (reserving chat confirmation for `forget`, recommending **Allow once** in Gemini Web, and switching cleanly on Access `302` redirects without faking calls). Client setup and Worker architecture live in [references/clients-auth-and-hooks.md](references/clients-auth-and-hooks.md) and [references/upstream-origin-and-architecture.md](references/upstream-origin-and-architecture.md).

```bash
python -B scripts/second_brain_workbench.py init --root .second-brain
python -B scripts/second_brain_workbench.py recall --root .second-brain --query "gmail calendar notion sync rules" --tag notion
python -B scripts/second_brain_workbench.py lint-write --mode remember --expected-kind episodic --json-file payload.json
python -B scripts/second_brain_workbench.py check-disclosures --text-file reply.md --expect-zero
```

Store offline captures using [assets/offline-memories-template.md](assets/offline-memories-template.md) and [assets/prompt-capsule-blueprint.json](assets/prompt-capsule-blueprint.json).

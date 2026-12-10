# Hybrid Recall and Complete Project History Retrieval

Understanding how Second Brain Worker executes `recall`, routes keywords vs vectors, respects point-in-time `as_of` semantics, and protects Cloudflare Free-plan CPU limits makes project retrieval fast, complete, and deterministic.

## Hybrid Retrieval Pipeline Internals

Verified from `src/recall/search.ts`, `src/recall/distill.ts`, `src/recall/fts.ts`, `src/recall/query-profile.ts`, and `src/recall/model-reranker.ts`:

1. Query profiling (`src/recall/query-profile.ts`) strips `QUERY_FRAME_WORDS` (`user`, `wants`, `want`, `should`, `know`, `tried`, `tell`, `show`, `find`, `help`, `remind`, `recommended`, `please`, `have`, `has`, `had`, `done`) for lexical matching when concrete subject tokens exist (`src/constants.ts`), while keeping full phrasing for dense embeddings and reranking. It also detects query intent (`causal` from `why`/`reason`/`decide`/`chose`/`changed`/`switched`, `chronology` from `before`/`after`/`history`/`evolution`/`became`, `current` from `current`/`now`/`still`/`latest`, else `direct`), weighting matching `decided`, `caused_by`, `follows`, and `supersedes` edges via `edgeIntentCompatibility`. Always pair intent-framed questions with specific entity names, slugs, IDs, or versions so both arms score accurately.
2. The dense vector arm embeds queries with `@cf/baai/bge-small-en-v1.5` (384 dimensions, cosine distance), querying a primary pool (`pool=15`) and widening to `pool=50` when top scores fall below threshold. It applies `workspace_id` filtering when the Vectorize metadata index exists and degrades gracefully to scoped D1 hydration otherwise.
3. The keyword arm routes tokens of length >= 3 without NUL characters through `entries_fts` (`bm25`) when FTS liveness and document-frequency budgets fit (`planFtsMatch`), falling back cleanly to bounded `AND` + `OR` tiers or `LIKE` scans for short tokens (`k8`, `io`, 2-char CJK).
4. Fusion combines dense and keyword hits via Reciprocal Rank Fusion (RRF), applies recency decay floors (`RECENCY_FLOOR_DURABLE = 0.9` for canonical, importance >= 4, or `volatility:durable`; `0.6` default; `0.15` for `volatility:volatile` or tasks), boosts `tag`, `importance_score` (`0.8 + (effectiveImp / 5) * 0.4`, where graph neighbors propagate `maxConnectedImp - 1`), penalizes `rolled-up` summaries and stale entries under `current` query intent, runs `@cf/baai/bge-reranker-base` cross-encoding when `RERANK_MODE` (`auto` default) sees ambiguous non-ID leaders, applies Maximal Marginal Relevance (`MMR_LAMBDA = 0.7`), collapses mirror near-duplicates, and reserves slots for graph-linked evidence. Unindexed entries (`vector_ids = '[]'`) miss dense vector recall completely while keyword hits still increment `recall_count`, and exhausted Workers AI quotas emit `semantic_unavailable` warnings with missing `kind:*` tags on recent entries.
5. Standing instructions run live by comparing query embeddings against per-workspace `standing:active` vector caches (scoped to matching `project` aliases when set) and appending matched rules cleanly.
6. Output stays inside `RECALL_OUTPUT_BUDGET = 12000`. Up to 2 top matches scoring `>= 0.75` (`STRONG_MATCH_RATIO`) of the top match return up to 4,000 characters (`FULL_MATCH_MAX_CHARS`); remaining matches clip at 400 characters (`SNIPPET_MAX_CHARS`) and display `[truncated ...]` when over 90 extra characters remain. Call `get(id)` whenever a clipped entry matters.

## Connected Source Recall (`Gmail`, `Calendar`, `Notion`, `Obsidian`, `Git`)

Verified from `src/recall/source-trust.ts`, `src/capture/store.ts`, `src/constants.ts`, and `src/integrations/`:

1. Source-trust demotion, occupancy cap, and template collapse protect direct personal notes from flooding out under noisy external mirrors:
   - `MIRRORED_SOURCES` (`calendar-google`, `calendar-outlook`, `calendar-icloud`, `email-gmail`, `email-icloud`, `notion`, `git-hook`, `obsidian`) receives demoted weight (`SOURCE_WEIGHT_MIRROR`), caps combined mirror plus transcript occupancy per prefix (`ceil(share * position)` via `applyOccupancyCap`), and collapses multiple notices sharing a subject/template signature (`collapseNearDuplicates`, storing up to 5 `similar` collapsed IDs).
   - Mirrors index chunk 1 only (`CHUNK_MAX_CHARS = 1600`) so trailing boilerplate never pollutes vector matches (`src/capture/store.ts`), and score under `system:mirror` quarantine at `1.25x` without meta-discussion damping (`src/integrations/mirror.ts`).
2. Trigger source lifts deliberately when querying Gmail, Calendar, Notion, Obsidian, or Git entries:
   - `sourceWordLift` activates when `query` contains any word in `SOURCE_LIFT_WORDS` (`email`, `e-mail`, `mail`, `inbox`, `gmail`, `outlook`, `icloud`, `calendar`, `meeting`, `invite`, `event`, `notion`, `obsidian`, `commit`, `git`, `transcript`, `session`, `conversation`, `chat`, `codex`, `cursor`, `claude code`).
   - `tagLift` activates when `tag` matches `SOURCE_LIFT_WORDS` or `MIRROR_WRITTEN_TAGS` (`"email"`, `"calendar"`, `"notion"`), or exact provider tags (`"email-gmail"`, `"calendar-google"`).
   - Passing `project` alone NEVER disables the occupancy cap or near-duplicate collapse (`liftFor` excludes `project`). When enumerating statements, invoices, confirmations, or meetings from connected sources, include an `ENUMERATE_RE` word (`all`, `every`, `each`, `list`, `show`, `how many`, `history of`) alongside a source word so `collapseLift` disables template collapsing.
3. Combine Second Brain mirror hits with live client connectors whenever upstream bounds could omit needed detail: `email-gmail` only fetches initial `7d` INBOX mail under `1 MB` and filters newsletters/auto-mail (`4,000` chars cap); `calendar-*` mirrors `[-2d, +30d]` (`RECURRING_RETENTION_MS = 0` drops past recurring series right after ending); `notion` mirrors text blocks 1 level deep up to `8,000` chars and omits tables, images, and attachments. Read Second Brain first, then verify missing ranges or files with live `@Gmail`, `@Google Calendar`, `@Google Drive`, or live Notion MCP tools before writing distilled summaries back into Second Brain.

## Free-Plan V8 CPU Trap on `hops > 0`

Inspecting `src/recall/search.ts` (`memberFirst`) and `src/recall/root-selector.ts` reveals a critical Worker resource bound:

- Filtering `recall` by `project` or `tag` switches candidate selection into `memberFirst`, loading matching workspace entries and batching vector fetches across the filtered set.
- Passing `hops > 0` alongside a large `project` or broad `tag` triggers root selection across the full dense candidate set inside `mmrRerank`, performing `O(N^3)` 384-dimensional cosine comparisons inside one 10 ms to 30 s Worker isolate CPU slice. On Cloudflare Free-tier deployments, broad `project + hops > 0` queries can fail with HTTP 503 / Worker CPU Limit Exceeded (`Error 1102`).

Defensive operating rule:
- Always set `hops: 0` on initial project or tag sweeps (`list_recent`, broad `recall`).
- Restrict `hops: 1` or `hops: 2` to narrow, high-specificity queries after isolating key IDs or short date bounds (`after`/`before`).
- Prefer calling `connections(id)` (omitting `type`) directly on discovered key entries rather than wide multi-hop expansions.

## Point-in-Time (`as_of`) Truth Reconstruction

When auditing what was true on a historical date `T`:

1. Pass `as_of: <unix_ms>` to `recall` without `after` or `before` (mutually exclusive).
2. The Worker evaluates `asOfPredicateSql` against `valid_from <= T` and open `valid_until > T`, excludes currently held rows (`NOT_HELD_SQL`), and runs `resolveAtT` across `entry_versions` to reconstruct exact text and status at timestamp `T`.
3. Entries marked wrong/deprecated later (`valid_until == valid_from` or closed on retraction) are never ranked above valid matches; up to 3 (`AS_OF_BELIEFS_MAX = 3`) appear separately below actually-true results flagged with retraction dates so analysts distinguish true past state from mistaken historical beliefs.
4. Any historical version that was under quarantine hold at `T` (unless its exact text was later approved and released) is automatically redacted (`asOfHeld`). If `T` predates `versionsSince` or `VERSION_KEEP` pruned intermediate versions, inspect `notRecordedBefore` and `pruned` markers honestly without filling missing intervals by guessing.

## Token-Light Startup vs Full Project History Reconstruction

Avoid wasting prompt tokens by matching read depth cleanly to the task:

- Normal session start runs once per chat: call `get_prompt_capsule` (`core`, plus `project` when the slug is known) and one focused rule/failure `recall` (`hops: 0`), hydrating `[truncated ...]` hits with `get(id)` only when relied upon and keeping replies focused on the user's request without narrating lookups.
- Do not repeat capsule, `list_projects`, or `list_recent` calls on follow-up turns unless context compacts or the topic switches projects.
- Run the full seven-stage reconstruction below strictly when onboarding an unfamiliar project, auditing historical decisions, or explicitly asked for complete project history:

1. Resolve scope by running `list_projects(include_archived=true)` and `list_teams()`. Confirm the exact `project` slug, check whether personal and company layers both hold records for that slug, and check whether `get_prompt_capsule(kind="project", project_id="<slug>")` already maintains `current-state`, `decisions`, and `open-questions`.
2. Pull live operational queues with `brief(project="<slug>")` to read immediate due dates, `decisions_due`, `owed_by`/`owed_to` commitments, stale claims, pending insights, and recent AI tool edit group keys.
3. Check the compressed archive using `digest(project="<slug>")` to recover rolled-up older low-signal work once the project crosses the 10-entry eligibility threshold.
4. Sweep thematic and causal `recall(project="<slug>", topK=20, hops=0)` passes partitioned by intent:
   - Architecture, invariants, and constraints (`kind: "semantic"`).
   - Decisions, bug investigations, postmortems, and milestone events (`kind: "episodic"`).
   - Failure lessons (`tag: "failure"`, narrow subsystem terms, `hops: 1`).
   - Temporal slices (`after` / `before` windows across project quarters) or historical audits (`as_of`).
   - Run one sharpened recovery query with rarer identifiers whenever a pass returns empty or noisy hits.
5. Walk the chronological tail via `list_recent(n=50, project="<slug>", before=<oldest_seen_ms>)` to confirm no un-vectorized or recently saved entries sit outside dense hits. Only when auditing accidental deletions, call `list_recent(n=50, in_trash=true)` without `project`, `tag`, `after`, `before`, or `actor` flags.
6. Hydrate full content and mutation lineages: call `get(id)` on every `[truncated ...]` match you rely on, call `history(id)` on key decisions or superseded claims, and fetch `get(id, version=N)` for pre-edit versions when tracing how a specification evolved.
7. Walk graph neighbors without type blind spots: call `connections(id)` with `type` omitted on core anchor, handoff, decision, and failure entries. Filter edges locally by direction (`source_id` relative to `target_id`) across `part_of_project`, `supersedes`, `caused_by`, `decided`, `follows`, `drawn_from`, `about_person`, and `relates_to`.

# Second Brain 20-Tool MCP Reference

This reference documents every MCP tool registered in upstream `src/mcp/server.ts`, covering exact parameter constraints, return markers, read/write annotations, and paired call sequences. Read the matching runtime files or `recall-and-project-history.md` for ranking and graph traversal mechanics.

## Read Tools (`readOnlyHint: true`)

All ten read tools carry `readOnlyHint: true` in their MCP annotations so approval-gating clients can execute them automatically. Remember that `recall` increments internal `recall_count` counters asynchronously for ranking telemetry without changing stored content.

### 1. `list_teams`

Takes no arguments (`{}`). Lists shared company workspaces the caller belongs to, returning workspace `id`, `name`, `memberCount`, and marking the primary team (`[primary, used when team is omitted]`). Call before reading or writing with `workspace: "company"` whenever a multi-team account might be active.

### 2. `list_projects`

Arguments: `workspace?` (`"personal"` | `"company"`), `team?` (workspace ID), `include_archived?` (boolean, default `false`). Returns registered project rows formatted as `<slug> | <name> (<layer>) | <first description line>`. Always call this before passing `project` to `recall`, `list_recent`, `brief`, or `digest`, since reads reject unknown slugs whereas writes auto-create them.

### 3. `brief`

Arguments: `project?`, `workspace?`, `team?`. Returns an operational snapshot without modifying resurface state:

- Overdue and next-48h `due` items (excluding ledger decisions).
- `decisions_due` entries waiting for outcome review, plus calibration statistics once resolved decisions reach `CALIBRATION_MIN_N`.
- `loops` separated into `"You owe"` (`owed_by`) and `"Owed to you"` (`owed_to` / `owed-to-me`).
- Up to 3 standing instructions when scoped by `project`.
- Up to 2 stale items (`stale:as-of` or `retracted-source`) and up to 1 pending insight.
- `What AI tools changed` lines with exact `group` strings usable verbatim in `undo(group=...)`.

### 4. `digest`

Arguments: mutually exclusive `project?` OR `tag?` (passing both or neither returns an error), plus `workspace?` and `team?`. Reads the newest existing overnight compressed summary entry (`synthesized`). Never triggers a model call and returns `"No digest yet"` when fewer than 10 eligible entries exist or before nightly compression runs.

### 5. `history`

Arguments: required `id`. Combines D1 `entry_versions` diffs, `entry_events` audit trails (recording `mcp`, `rest`, or `system:<job>`, client name, and actor label), and readable `supersedes` edges. When reading another author's shared memory or old records beyond `VERSION_KEEP` (default 20, range 10/20/50), the server truncates history at the share timestamp or retention floor and emits an explicit notice footer rather than exposing pre-share private edits.

### 6. `get_prompt_capsule`

Arguments: required `kind` (`"core"` | `"project"`), conditional `project_id?` (required when `kind="project"`, forbidden when `kind="core"`), optional `workspace?` (`"personal"` | `"company"`, default `"personal"`), `team?`. Returns deterministic JSON text (`prompt-capsule.v1`) containing canonical sections in fixed order (`identity`, `preferences`, `constraints`, `principles` for `core`; `current-state`, `decisions`, `open-questions` for `project`), character budget state (`budget`, `charCount`, `complete`, `omittedSlots`), strong ETag (`pcv1-<sha256>`), and diagnostics (`duplicateSlots`, `invalidEntries`).

Failure behavior: unauthenticated callers or personal capsules with invalid tags, duplicate slots, NUL bytes, or empty canonical bodies receive `isError: true` structured JSON (status 401 or 409). On `workspace: "company"`, malformed entries are skipped and listed in `invalidEntries`.

### 7. `recall`

Arguments: required `query`; optional `topK` (integer `1..20`, default `5`), `tag?`, `after?` (Unix ms), `before?` (Unix ms), `kind?` (`"episodic"` | `"semantic"`), `hops` (integer `0..3`, default `0`), `workspace?`, `team?`, `project?`, `explain?` (boolean, default `false`), `as_of?` (Unix ms).

Key invariants:
- `as_of` is mutually exclusive with `after` and `before`.
- An unknown `project` returns an error listing up to 10 known active slugs rather than returning empty results without notice.
- Output hits carry `[truncated ...]` when clipped at `FULL_MATCH_MAX_CHARS` (4,000 chars for up to top 2 hits scoring `>= 0.75` of the leader) or `SNIPPET_MAX_CHARS` (400 chars), plus a response total budget cap around 12,000 characters.
- Every reply ends with a `receipt` string for audit tracing, plus per-result `why:` lines when `explain: true` and an explicit notice when `semantic_unavailable` degraded Vectorize to keyword-only matching.

### 8. `list_recent`

Arguments: optional `n` (`1..50`, default `10`), `tag?`, `after?`, `before?`, `workspace?`, `team?`, `actor?` (display name, user ID, or `"me"`), `project?`, `in_trash?` (boolean).

Key invariants:
- Setting `in_trash: true` requires an authenticated identity and allows ONLY `n` and `workspace` (`"personal"` | `"company"`). Combining `in_trash: true` with `tag`, `after`, `before`, `actor`, or `project` is rejected.
- Trash items output per-row `Nonce:` tokens needed for safe identification alongside masked previews for held items.
- Live results truncate long content at 400 characters and stop at the 12,000-character total output budget, reporting how many matches were omitted.

### 9. `get`

Arguments: required `id`, optional `version?` (positive integer `seq`). Fetches the full unclipped entry body, layer/author header, validity bracket, tags, and quarantine hold warning when live. With `version`, reconstructs the exact content prior to mutation `seq` when still within `VERSION_KEEP` and workspace visibility rules.

### 10. `connections`

Arguments: required `id`, optional `type?` (`relates_to`, `supersedes`, `caused_by`, `decided`, `about_person`, `part_of_project`, `follows`, `drawn_from`). Calls `expandGraph` at `hops: 1` including deprecated and superseded neighbors.

Critical quirk: upstream sorts all neighbors by `weight DESC` and applies `fanoutCap = 8` BEFORE filtering by `type`. Whenever edge completeness matters, omit `type` and filter the returned list locally so high-weight inferred edges never hide explicit links of another type.

## Write Tools (`readOnlyHint` Absent)

Write tools mutate D1 state, audit logs, or Vectorize embeddings and require an authorized connection.

### 11. `remember`

Arguments: required `content` (non-empty string, hard cap `131,072` UTF-8 bytes, no NUL bytes); optional `tags` (max 64 strings, max 128 chars each, no NUL), `project` (slug `^[a-z0-9][a-z0-9_-]{0,63}$`, auto-created when unknown), `source` (defaults `"claude"` on MCP), `volatility` (`durable`, `state`, `volatile`), `workspace`, `team`, `when` (ISO/date string or ms, default `when_kind: "wake"`), `when_kind` (`due`, `event`, `wake`; requires `when`), `standing` (boolean `true`, text written `"When <situation>, <what to do>"`), `decision` (boolean `true`), `confidence` (`0.05..0.95`, rounded to 0.05; invalid `0` or `>1` errors), `confidence_source` (`"stated"` | `"inferred"`), `review_by`, `owed_by` (someone promised the user something, `<= 64` chars), `owed_to` (user promised someone something, `<= 64` chars), `valid_from`, `valid_until`.

Critical rules:
- Initial insert writes `importance_score = 0` and `vector_ids = '[]'` before async `classifyThenInfer` (using `content.slice(0, 500)`) and `scheduleIndex` (`CHUNK_MAX_CHARS = 1,600`); skip tier-0 noise and distill large dumps to protect the `10,000` neurons/day free cap.
- `standing`, `decision`, and commitments (`owed_by` XOR `owed_to`) are mutually exclusive capture modes.
- Reserved system prefixes (`quarantine:`, `edited-canonical:`, `standing:`, `ledger:`, `confidence:`, `confidence-source:`, `outcome:`, `review-rearms:`, `counterparty:`, plus `owed-to-me`) are stripped on caller writes and reported back.
- Near-identical captures (`>= 0.95` cosine similarity, unless defining a `capsule:*` row) are blocked with the matching ID; `0.85..0.95` similarity triggers merge/flag logic.
- Writes crossing `> 32 KB` scan cap or matching prompt-injection, burst (`> 40` MCP writes in 10 min), or personal capsule guards enter quarantine (`status:draft`, vectors and classification omitted) and return the hold reason.

### 12. `append`

Arguments: required `id`, `addition`; optional `volatility`, `when`, `when_kind`. Rejects empty additions, active mirrored external entries owned by any connected provider (`isManagedMirror`: `notion`, `calendar-google`, `calendar-outlook`, `calendar-icloud`, `email-gmail`, `email-icloud`), and resulting bodies exceeding `131,072` UTF-8 bytes. Preserves original text, stamps `[Update <Mon D, YYYY>]: <addition>`, keeps prior `volatility` when omitted, and clears `stale:as-of` without stripping `rolled-up`.

### 13. `update`

Arguments: required `id`; optional `content`, `tags`, `volatility`, `valid_from`, `valid_until` (nullable ISO/date to clear an end bound). Rejects active managed mirrors (`isManagedMirror`).

Critical rules verified in `src/mcp/server.ts`:
- Changing `tags` or `volatility` requires passing `content` alongside them; calling `update` without `content` is valid ONLY for updating `valid_from` or `valid_until`.
- Supplying `valid_from` alongside `content` is rejected to prevent rewriting historical content and start validity in one ambiguous step.
- Passing any `capsule:` or `capsule-slot:` tag inside `tags` strips and replaces BOTH capsule namespaces across that entry (`applyTagReplacement`). Omitting `tags` keeps existing tags intact.
- Editing a `status:canonical` entry stamps `edited-canonical:YYYY-MM-DD`; editing a `system` row stamps `user-edited`. Re-embedding updates `vector_ids` (`reembedOrDegrade`, failing closed unless Vectorize itself is offline), while leaving `importance_score` unchanged.

### 14. `set_status`

Arguments: required `id`, `status` (`"canonical"`, `"draft"`, `"deprecated"`). Moving to `deprecated` deletes vectors, closes validity side effects cleanly, runs cascade `retractionHook` marking dependent memories with `retracted-source`, and restores entries this row previously superseded. Leaving `deprecated` re-embeds content and runs `unretractionHook`.

### 15. `resolve`

Arguments: required `id`, `action`; conditional `until` (future date string/ms, required for `snooze`), `result` (`"right"`, `"wrong"`, `"mixed"`, `"unknown"`, required for `outcome`), `note` (optional note <= 1,000 chars on `outcome`). Other actions: `done`, `not_a_task`, `clear_date`, `confirm_insight`, `dismiss_insight`, `still_true`, `received` (`owed-to-me` commitments only), `stop_standing`. Calling `outcome` with `"unknown"` re-arms review dates up to 2 times (`review-rearms:1`, `review-rearms:2`) before stopping.

### 16. `share`

Arguments: required `id`, optional `workspace` (`"personal"` | `"company"`, default `"company"`), `team?`. Executes an atomic **MOVE** (not a copy): keeps the same entry ID, moves incident graph `edges.workspace_id`, records shared/unshared audit events, and updates Vectorize metadata asynchronously. Un-sharing to `"personal"` requires the original author or an admin.

### 17. `forget`

Arguments: required `id`. Soft-deletes into `entries_trash` (14-day default retention, configurable 7/14/30/90) and triggers `retractionHook`. Entries exceeding the ~1.8 MB trash row budget trigger immediate `tier3` permanent deletion. Run `forget` only when the user explicitly requests deletion.

### 18. `undo`

Arguments: mutually exclusive `id?` (with optional `to_version?` seq) OR `group?` (verbatim string from `brief`). Refuses version rollbacks on active managed mirrors (`isManagedMirror`). Without `to_version`, calling `undo(id)` on a quarantined entry releases the hold and runs `reembedForRelease` (`vector_ids` updated without calling `classifyEntry`); on a trashed entry, restores it from `entries_trash` (emitting a warning if still mirrored and archived upstream). With `to_version`, rolls back content/tags/when and recreates up to 25 merged incoming memories inline. Calling `undo(group=...)` processes paged batches (`UNDO_GROUP_PAGE`) and instructs re-invoking with the same `group` string until `remaining === 0`.

### 19. `link`

Arguments: required `source_id`, `target_id`, optional `type` (default `"relates_to"`). Enforces directional semantics (`source_id <type> target_id`), rejects self-links (`"Cannot link an entry to itself."`), enforces same-workspace membership, and rejects `decided` or `follows` unless BOTH endpoints carry `kind:episodic`.

### 20. `unlink`

Arguments: required `source_id`, `target_id`, optional `type`. Direction-agnostic cleanup: removes edges matching either `(source_id, target_id)` or `(target_id, source_id)` with that type, or all edges between those two IDs when `type` is omitted.

## Concise Replies and Bare Created-ID Confirmation

Omit routine lookup chatter and non-creation edit IDs so replies stay concise and focused on the user's request:

- Exclude read, consulted, hydrated `get(id)`, loaded `get_prompt_capsule`, or modified (`append`, `update`, `link`, `resolve`, `set_status`) memory IDs from replies unless the user explicitly asks for sources or an audit trace.
- When `remember` creates one or more new memories in the turn, append one bare trailing line at the end containing only the created UUID(s), comma-separated if multiple (`c4af7bb4-be66-497a-979a-ae42fab79dcf` or `id1, id2`), with zero labels, headings, counts, or prose explanations.
- When zero new memories were created in the turn, append nothing extra.

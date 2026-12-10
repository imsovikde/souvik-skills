# Memory Writing, Causal Graphs, Prompt Capsules, and Team Layers

Writing clean memories keeps retrieval accurate as the brain grows. Unstructured transcripts, duplicate captures, reversed edge arrows, and malformed capsule tags degrade signal across every connected assistant.

## Capture Pipeline, Deduplication, and Content Quality

Before calling `remember`, run `recall` on the subject to verify whether an entry already exists:

- Use `append` when new facts extend an open thread, keeping prior timestamps intact.
- Use `update` when rewriting outdated wording, replacing tags, changing volatility, or closing/reopening `valid_from` and `valid_until` bounds.
- Use `remember` only for genuinely new facts, decisions, standing triggers, commitments, or session handoffs.

Hard limits enforced in `src/lib/content-size.ts`, `src/capture/entry.ts`, and `src/mcp/server.ts`:
- Maximum payload per memory: `131,072` UTF-8 bytes (`128 KB`). Refused atomically on `remember`, `append`, and `update` when exceeded.
- NUL (`\u0000`) bytes rejected in both `content` and `tags`.
- Maximum 64 caller tags per write, max 128 characters per tag, trimmed and lowercased automatically.
- Ten reserved tag namespaces/markers stripped when sent by callers on `remember` or `update`: `quarantine:`, `edited-canonical:`, `standing:`, `ledger:`, `confidence:`, `confidence-source:`, `outcome:`, `review-rearms:`, `counterparty:`, plus `owed-to-me`.
- Project validation: `project` must match `^[a-z0-9][a-z0-9_-]{0,63}$`. Passing a valid new slug on `remember` automatically registers the project in that workspace.

Write memory prose in plain human sentences:
- Lead with concrete entities, version numbers, file paths, or constraints instead of AI filler verbs or conversational greetings.
- Omit raw XML wrappers, boilerplate instruction blocks, credentials, and raw tool stdout.
- Keep `source` truthful (`claude`, `codex`, `gemini-cli`, `antigravity`, `cursor`, `copilot`, or `manual`) so source-trust weighting behaves accurately.

## Write-Time Classifier Mechanics (`classifyEntry` and 500-Character Window)

Verified directly in `src/capture/classify.ts`, `src/capture/entry.ts`, and `src/constants.ts`:

1. Background classification (`classifyEntry`) runs via `ctx.waitUntil` using `LLM_MODEL` (`@cf/meta/llama-4-scout-17b-16e-instruct`, `CLASSIFY_MAX_TOKENS = 80`) and reads **strictly `content.slice(0, 500)`** (`Memory: <first 500 chars>`). Anything placed after character 500 is invisible to automatic importance scoring, kind tagging, and canonical promotion.
2. Output JSON sets three persistent signals (and leaves `importance_score = 0` when Workers AI fails or hits quota):
   - `importance` (`1..5`, from prompt guidance `1=trivial`, `3=useful context`, `5=critical decision or goal`): writes `importance_score` on initial `remember` only (`src/capture/classify.ts`). Entries reaching `importance_score >= 4` gain collision protection in `capture/entry.ts`, raise recency decay floor to `0.9`, and amplify 1-hop neighbors via `max(imp, maxConnectedImp - 1)` in `src/recall/math.ts`.
   - `kind` (`"episodic"` vs `"semantic"`): writes `kind:episodic` or `kind:semantic` onto `tags` via `withKind` and passes `kind` straight into `inferEdgesOnWrite` (`classifyThenInfer`). If classification degrades to `kind: null`, automatic semantic edge inference skips cleanly and typed `decided` or `follows` links cannot be drawn.
   - `canonical` (`true` or `false`): applies `status:canonical` ONLY when `getStatus(tags) === null` AND the entry carries no `capsule:` tag (capsule definitions remain `status:draft` until explicitly verified canonical by the caller).
3. Enforce a 0-to-5 Admission Gate and Cloudflare chunk budget (`CHUNK_MAX_CHARS = 1,600`, `10,000` neurons/day Free Plan cap) before calling `remember`:
   - Tier `0` (trivial chatter, acknowledgments, raw stdout, uncondensed logs): skip `remember` completely to save Workers AI neurons.
   - Tiers `1` and `2` (minor scratch notes or temporary observations): store sparingly within `<= 1,600` chars (`1` embedding chunk) with `volatility: "volatile"` or `"state"`.
   - Tier `3` (useful working context, task progress, concrete fix): keep concise (`<= 1,600` chars default), name the project slug, `YYYY-MM-DD`, and outcome inside chars `0..500`, and pair `volatility: "state"`.
   - Tiers `4` and `5` (critical decisions, goals, durable rules, invariants, root causes): open chars `0..500` with explicit cues (`Decision:`, `Durable rule:`, `Goal:`, `Root cause:`), avoid hedging, pair `volatility: "durable"` or `decision: true`, stay inside `<= 1,600` chars unless multi-part detail is genuinely required, wire causal `link` calls (`part_of_project`, `caused_by`, `supersedes`, `decided`, `follows`), and apply `status:canonical` once verified.
4. Author opening 500 characters intentionally for accurate kind and canonical signals:
   - For milestones, releases, bug fixes, meetings, and session handoffs (`episodic`), open with an explicit date, action verb, system/project slug, and observed result (example: `SESSION HANDOFF (2026-12-09): Merged PR 14 in example-app after verifying tests exited 0.`).
   - For durable rules, portal limits, identity facts, and standing architecture constraints (`semantic`), open with declarative present-tense rules rather than chat narration (example: `Rule for example-api: reject HTTP requests without X-Request-Id and cap batch writes at 50 rows.`).
   - Avoid tentative hedging (`maybe`, `might`, `draft`, `not sure`, `thinking about`) inside confirmed captures, since `classifyEntry` keeps tentative notes `canonical: false`. Also make sure any auto-extracted future date (`2026-12-31`, `Sep 30`) is whitespace-delimited and avoid ambiguous `m/d/yyyy` slash dates when both numbers `<= 12` (`extractUnambiguousDate`).

## Diagnosing and Repairing Zero-Importance or Unindexed Memories

Verified in `src/capture/entry.ts`, `src/capture/store.ts`, `src/memory/undo.ts`, `src/routes/admin.ts`, and `src/vectorize/pending.ts`:

1. Initial inserts write `importance_score = 0` and `vector_ids = '[]'`, then launch async `classifyThenInfer` and `scheduleIndex`. Exhausting Cloudflare's `10,000` neurons/day cap via multi-KB bulk dumps (6+ chunks per write) leaves rows with `importance_score = 0` (zero filled stars), missing `kind:*` and `status:canonical` tags, zero inferred graph edges, and `vector_ids = '[]'` (`Not searchable by meaning until it's indexed`), while FTS5 keyword fallback can still match them and increment `recall_count` (`Recalled: 1 time`). Separately, bursting past `40` MCP writes in `10` minutes triggers `quarantine:burst`, which sets `status:draft`, skips indexing and classification, and hides entries from all recall (including keyword search) until released via `undo`.
2. Repair boundaries differ across tools and endpoints:
   - `update`, `append`, and quarantine release (`undo(id)` calling `reembedForRelease`) synchronously re-embed `vector_ids` (`reembedOrDegrade`), restoring semantic searchability without ever updating `importance_score`.
   - Dashboard Settings and Board actions call `POST /vectorize-pending` (**Index now**, processing up to `25` past-grace rows per request, alongside nightly `runNightlyVectorizePending` capped at `10` rows / `250` chunks) and `POST /classify-pending` (**Classify now**, backfilling `kind:*` and `status:canonical` tags only, NOT `importance_score`).
   - When `semantic_unavailable` appears or recent rows miss `kind:*` tags, pause bulk writes onto gitignored `.second-brain/` offline logs and alert the user. Once Workers AI quota recovers, run **Index now** or `update` to index vectors; for critical zero-scored memories, save a concise reframed tier-5 replacement via `remember` linked with `supersedes` when distinct, or run `set_status canonical` if `remember` hits a duplicate block (`>= 0.95`) so the `0.9` recall floor holds even though `importance_score` stays `0`.

## Duplicate Blocking and Contradiction Protection

`checkDuplicateAndContradiction` embeds a bounded sample (up to 1,500 chars; head + middle + tail sampling when longer) and queries up to 5 nearest neighbors in the target workspace only:

1. Cosine similarity `>= 0.95` (`DUPLICATE_BLOCK_THRESHOLD`) blocks creation with the matching ID unless defining a `capsule:*` slot entry.
2. Cosine similarity `0.85..0.95` (`DUPLICATE_FLAG_THRESHOLD`) flags potential duplicates (`duplicate-candidate`) or merges compatible statements with LLM assistance (`keep_both`, `replace`, or `merge`). Superseded (`valid_until <= now`) and trashed entries are excluded from duplicate checks.
3. Contradiction arbitration protects established truth: entries marked `status:canonical`, entries with `importance_score >= 4`, or transcript captures (`claude-code`, `codex-session`, `cursor-session`) cannot be automatically deprecated by a newcomer. Instead, conflicting new writes are saved as `status:draft` alongside an audit trail entry for human review.

## Self-Protecting Quarantine Holds

Non-mirrored MCP writes pass through deterministic scoring in `src/quarantine/score.ts` and `src/quarantine/hold.ts`:

| Quarantine Tag | Trigger Condition | Effect on Retrieval |
| --- | --- | --- |
| `quarantine:instruction` | Prompt-injection or assistant-directive text patterns matching threshold score | Held as `status:draft`, excluded from vectors and `NOT_HELD_SQL` recall |
| `quarantine:hidden` | Zero-width, bidi override, or obscured hidden unicode characters | Held as `status:draft`, excluded from vectors and recall |
| `quarantine:burst` | Over 40 MCP writes from one identity inside a rolling 10-minute window | Held as `status:draft`, excluded from vectors and recall |
| `quarantine:capsule` | Personal MCP write targeting a `capsule:*` definition automatically flagged for review | Held pending explicit user verification |
| `quarantine:too_long` | Payload exceeds the `> 32 KB` automatic scan window (`QUARANTINE_SCAN_LIMIT`) | Held without scanning so uninspected long blocks stay outside prompts |

Held entries stay held until manually released. Once inspected via dashboard or verified safely, release via `undo(id)` (with `to_version` omitted) or batch release `undo(group=...)` from `brief`.

## Temporal Truth, Scheduling, Standing Rules, Decisions, and Commitments

Do not conflate historical validity with future schedules or specialized `remember` modes:

1. `valid_from` and `valid_until` record when a real-world fact became true or ended (ISO date, datetime, or Unix ms; never future dates). Use `update(id, valid_until=null)` when reopening a prematurely closed fact window. Note `valid_from` cannot be paired with `content` in the same `update` call.
2. `when` and `when_kind` (`due`, `event`, default `wake`) set future action anchors rendered in `brief` and hourly push reminders. Unambiguous future dates written in plain content (`2026-09-30`, `Sep 30`) also extract at capture time via free regex, while relative dates (`next Friday`) wait for the bounded nightly model pass (20 calls/night).
3. `standing: true` registers a persistent trigger rule (`When <situation>, <what to do or remember>`) automatically surfaced when semantic queries match its embedding vector (and `project` scope when set).
4. `decision: true` logs a tracked judgment with `confidence` clamped and rounded to `0.05` across `[0.05, 0.95]`, `confidence_source` (`"stated"` or `"inferred"`), and `review_by`. Resolve outcomes later using `resolve(id, action="outcome", result="right|wrong|mixed|unknown", note=...)`.
5. Commitments use `owed_by` (someone promised you something, tagged `owed-to-me`, up to 64 chars) OR `owed_to` (you promised someone something, up to 64 chars). Only `owed_by` (`owed-to-me`) items accept `resolve(id, action="received")`.

Specialized modes (`standing`, `decision`, and commitments) are mutually exclusive inside a single `remember` call.

## Directional Causal Graph Rules

Every call to `link({ source_id, target_id, type })` establishes a directional assertion: `source_id` performs `type` toward `target_id`. Reversing the arguments corrupts later causal and chronological traversals:

| Edge Type | Subject (`source_id`) | Object (`target_id`) | Endpoint Rules (`src/graph/edges.ts`) |
| --- | --- | --- | --- |
| `relates_to` | Any readable entry | Any readable entry | Default undirected fallback, same workspace |
| `supersedes` | Newer replacing fact | Older replaced fact | Same workspace; deprecating source reopens target |
| `caused_by` | Downstream outcome/fix/handoff | Upstream root cause or failure | Same workspace |
| `decided` | Decision record | Outcome or action entry | Both endpoints must carry `kind:episodic`, same workspace |
| `follows` | Later session handoff or step | Earlier handoff or step | Both endpoints must carry `kind:episodic`, same workspace |
| `drawn_from` | Synthesized insight or summary | Original evidence entry | Same workspace |
| `part_of_project` | Task, handoff, or note | Project overview/anchor entry | Same workspace |
| `about_person` | Note or commitment | Person anchor entry | Same workspace |

Two hard operational safeguards:
- Self-links and cross-workspace links (`personal` linked to `company`, or team A linked to team B) fail immediately.
- `connections(id)` caps at `fanoutCap = 8` neighbors ordered by `weight DESC` before checking `type`. Leave `type` omitted and inspect the returned neighbor set directly whenever checking for low-weight explicit links.

## Prompt Capsules Specification (`prompt-capsule.v1`)

Prompt capsules provide deterministic prefix injection across sessions (`get_prompt_capsule`), serialized into stable ordered JSON with normalized line endings (`\r\n` converted cleanly to `\n`), excluding entry IDs from serialized `text`, and returning a SHA-256 validator ETag (`"pcv1-<hex>"`):

- Core capsule (`capsule:core`) slot order: `identity`, `preferences`, `constraints`, `principles`.
- Project capsule (`capsule:project:<slug>`) slot order: `current-state`, `decisions`, `open-questions`.
- Requirements: every slot entry needs `status:canonical` and non-empty text, with strictly one canonical row per slot, up to 200 inspected candidate rows, and total serialized JSON `<= 12,000` characters (trailing lower-priority slots are omitted intact rather than truncated mid-sentence if budget overflows).
- `update` trap: passing ANY `capsule:` or `capsule-slot:` tag inside `update(id, content=..., tags=[...])` replaces BOTH capsule namespaces across that entry (`tags/system.ts`). Always supply the full array, such as `["capsule:core", "capsule-slot:constraints", "status:canonical"]`, alongside `content`.

## Team Layer Isolation and Nightly Passes

Team brains divide visibility across private `personal` workspaces and explicit `company` workspaces (targeted by `team` ID on multi-team accounts):

- Default `recall` and `list_projects` cover all readable layers (personal plus company teams). Scope explicitly via `workspace` and `team` when separating private working drafts from team conclusions.
- Calling `share(id, workspace="company")` executes an atomic MOVE: keeps the entry ID, migrates incident graph `edges`, records audit events, and updates Vectorize metadata asynchronously. Un-sharing back to `personal` succeeds only for the author or an admin, and teammates viewing a shared entry only see edit history from the moment it entered the shared layer.
- Nightly compression (`compression/nightly.ts`) rolls up low-signal clusters once at least 10 entries qualify (`importance_score < 4`, low recall count or aged >60 days without hits, 0 contradiction wins, neither `standing:active`, held, deprecated, system, nor already `rolled-up`), keeping human and canonical work protected.
- Weekly insights (`insight/weekly.ts`) evaluate candidate pairs across workspaces but intentionally forbid pairing two assistant-authored entries (`isEligiblePair`), blocking recursive summary hallucination loops.

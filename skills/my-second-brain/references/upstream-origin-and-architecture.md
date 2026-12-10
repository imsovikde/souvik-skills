# Upstream Provenance, Worker Architecture, and Parity Matrix

## Upstream Origin and License

My Second Brain (`my-second-brain`) is grounded directly in the open-source Second Brain Cloudflare project:

- Upstream repository: https://github.com/rahilp/second-brain-cloudflare
- Documentation site: https://www.thesecondbrain.dev
- Upstream license: MIT License, Copyright (c) 2026 Rahil Pirani

All MCP tool names (`list_teams`, `list_projects`, `brief`, `digest`, `history`, `get_prompt_capsule`, `recall`, `list_recent`, `get`, `connections`, `remember`, `append`, `update`, `set_status`, `resolve`, `share`, `forget`, `undo`, `link`, `unlink`), server constants, ranking thresholds, temporal validity semantics, quarantine gates, and client integration notes were verified directly against upstream source code (`src/mcp/server.ts` and supporting modules through release `4.0.7`). Notice copies appear verbatim in `LICENSE` and `THIRD-PARTY-NOTICES.md`.

## Cloudflare Worker System Architecture

Second Brain runs serverless on four Cloudflare platform primitives without external databases:

1. **Cloudflare Worker (`src/index.ts`, `src/mcp/handler.ts`)**: Exposes Streamable HTTP MCP transport (`GET+POST /mcp`), REST dashboard endpoints, Web Push scheduler routes, and nightly/weekly cron triggers (`initializeDatabase()` migrates schema idempotently on first cold request after deploy).
2. **Cloudflare D1 SQLite (`db/schema.sql`)**: Stores canonical `entries` (with `when_at`, `when_kind`, `valid_from`, `valid_until`, `workspace_id`, `actor_id`, `vector_ids`), `entries_fts` (FTS5 trigram virtual table + insert/update/delete sync triggers), `edges` (directional graph with provenance, weight, and `workspace_id`), `projects` (workspace-bound slug registry and tag aliases), `entry_versions` (bounded change log up to `VERSION_KEEP`), `entry_events` (channel/actor audit timeline), `entries_trash` (soft deletion rows carrying `nonce` + retention expiry), and `insight_candidates`.
3. **Cloudflare Vectorize & Workers AI (`wrangler.jsonc`)**: Indexes 384-dimensional cosine embeddings via `@cf/baai/bge-small-en-v1.5` (chunked at 1,600 chars with 200-char overlap, batched per Vectorize bounds), applies optional cross-encoder reranking (`@cf/baai/bge-reranker-base`, 1.5s timeout + circuit breaker), runs bounded nightly temporal extraction (`@cf/openai/gpt-oss-120b`), and handles `semantic_unavailable` fallback to D1 keyword search if the vector binding is unindexed or offline.
4. **Cloudflare KV (`OAUTH_KV`)**: Persists OAuth client registrations and sign-ins (non-expiring post-v4.0.4), `standing:active` per-workspace encoded vector caches, VAPID Web Push keys, FTS/reranker readiness latches, and optional sampled recall logs (`RECALL_LOG`, off by default).

## Live MCP vs Offline Python Workbench Parity

When live MCP tools are unavailable (for instance in an offline sandbox or behind a Cloudflare Access `302` gate), `scripts/second_brain_workbench.py` provides deterministic stdlib Python local storage under `.second-brain/store.json` and `.second-brain/memories.md`.

| Capability | Live Cloudflare Worker MCP | Offline Python Workbench (`second_brain_workbench.py`) |
| --- | --- | --- |
| Keyword and Phrase Search | D1 FTS5 trigram (`bm25`) and `LIKE` fallback | Exact substring and IDF-weighted token scoring (BM25-style) + recency |
| Semantic Vector Search | Workers AI `bge-small-en-v1.5` + Vectorize (`CHUNK_MAX_CHARS = 1,600`) | Lexical token + tag + project + alias + kind ranking (no remote model calls) |
| Importance and Index Sim | Llama `classifyEntry` (`0..5`, `10,000` neurons/day) + `vector_ids` | Deterministic `classify_importance_tier` (`0..5`), `vector_ids`, and `--quota-exhausted` mode |
| Snippet Truncation & `get(id)` | 4,000 / 400 char bounds with 12,000 response budget | Identical 4,000 / 400 char bounds with `[truncated ...]` markers and full `get` |
| Project Slug Validation | Auto-create on `remember`; known-slug suggestions on read error | Exact regex grammar `^[a-z0-9][a-z0-9_-]{0,63}$`, alias matching, auto-create on `remember` |
| History and Temporal `as_of` | `entry_versions` diffs + `asOfPredicateSql` + retracted beliefs | Version sequence snapshots, `valid_from`/`valid_until` filtering, retracted belief notes |
| Graph Edges and 8-Cap Check | Directional `edges` with `decided`/`follows` episodic rule + `fanoutCap = 8` | Identical directional storage, episodic check, and full/8-capped view inspection |
| Prompt Capsules | `prompt-capsule.v1` JSON, 12,000 char budget, ETag `pcv1-...` | Deterministic `prompt-capsule.v1` compiler enforcing slots, canonical status, and 12 KB cap |
| Soft Trash, `nonce`, and `undo` | `entries_trash` (14d retention), hold release, version/group undo | Soft trash store with per-row nonce, restore, version rollback, and group batch revert |
| Payload and Prose Linting | Worker Zod/route validation and quarantine scorer | Offline `lint-recall`, `lint-write`, `lint-link`, `lint-capsule`, `verify-prose`, and `verify-skill` |

Once live MCP connectivity resumes, review `.second-brain/store.json` or `.second-brain/memories.md`, run `lint-write` on queued items, push new memories in chronological order (`remember`, `append`, `link`), and archive the offline scratch log cleanly.

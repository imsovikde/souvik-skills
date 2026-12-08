# Second Brain and goal verification loop

This guide defines how `$my-rea` combines persistent Second Brain memory, silent dictation repair, typed obligation ledgers, and multi-oracle verification loops during binary and application investigations.

## Connecting to Second Brain

Run memory lookup in parallel before inspecting artifacts or proposing a reconstruction plan:

1. Call `get_prompt_capsule(kind="core")` (and `kind="project"` when a slug matches the target workspace) to load identity, formatting, and safety constraints.
2. Call `list_recent(n=5)` and `list_projects()` to resolve the exact project slug rather than guessing tags.
3. Call `recall(query, project=<slug>, topK=8)` with concrete artifact, package, or module names resolved from the working directory.
4. Call `recall(query, tag="failure", hops=1)` for the binary format, runtime, or reconstruction layer you are about to examine so prior failure modes surface early.
5. Call `brief(project=<slug>)` to check due commitments, open questions, and stale facts.

If any `recall` or `list_recent` entry returns `truncated: true` or ends with a truncation marker, call `get(id)` before quoting or acting on it. Treat recalled notes as dated claims and verify binary digests, file paths, and offsets against the current target on disk.

When Second Brain tools are disconnected, absent (such as inside Gemini Apps web sessions), or fail with an access redirect (including HTTP `302` to a login portal), state that outage plainly once and fall back immediately to `.rea/memories.md` or `.ralph/memories.md` in the working directory. Never claim memory calls ran when they failed.

## Silent dictation repair and anti-guessing boundary

Users often issue brief or voice-dictated prompts with phonetic typos or incomplete tool names. Repair phonetic spellings silently against verified filenames, installed skill names, and Second Brain project notes (for example matching spoken tool names to actual local scripts or MCP servers).

Keep one strict boundary that dictation repair must never cross: when the user refers to an unverified target (`"my app"`, `"the latest build"`, an ambiguous binary path, or an unverified Android package), do not guess which file, package ID, device, or origin they meant. Run discovery tools or ask the user to name the exact target artifact.

## Iterative goal loop and typed obligations

Long or multi-component reverse-engineering jobs run iteratively through `.rea/obligations.json` (modeled on upstream `reconstructionObligationCategories.ts` and `reconstructionObligationLedgerIntegrity.ts`):

1. Initialize `.rea/obligations.json` with `python scripts/rea_workbench.py ledger-init` (or `build_reconstruction_obligation_ledger` via live MCP).
2. Group required work across exact application layers: `cli`, `protocol`, `electron`, `persistence`, `process`, `runtime`, `packaging`, `native-abi`, `application`, `other`.
3. Advance each obligation cleanly across allowed statuses: `unowned`, `characterized`, `implemented`, `verified`, `contradicted`, `blocked`, `out-of-scope`, `unknown`.
4. Track every unresolved ambiguity or missing byte span in `.rea/unknowns.json` via `unknown-record` and close it only when an observed check proves resolution (`unknown-resolve`).

A ledger is `"ready"` only when every required obligation is `verified`, active contradictions equal `0`, limitations equal `0`, and `unknown` required items equal `0`. Whenever a required item is `contradicted` or carries a failed verifier/fixture diagnostic, the ledger status becomes `"failed"` and work must investigate the root cause rather than declaring completion.

## Four-stage reconstruction and dual-oracle verification

For source recovery or behavioral reconstruction tasks, apply the four-stage method refined in upstream `touhou-reconstruction-method.md`:

1. **Exact baseline**: Capture target SHA-256 digests, imports, exports, section layout, memory map, and golden inputs/outputs without speculative edits.
2. **Working product**: Establish buildability and minimal execution parity first before expanding cleanup refactors.
3. **Semantic reconstruction with triple oracles**:
   - **Structural oracle**: Verify matched function structure, control flow, and ABI call sites against the artifact bytes.
   - **Literal data oracle**: Compare exact numerical constants, bitmasks, magic headers, floating-point literals, and table values directly against binary rodata or runtime memory. Upstream verification caught a false-positive constant bug where relocation-only matching accepted `0.0` in source against `128.0` (`__real@...`) in the binary because relocation addresses matched while floating constants differed.
   - **Behavioral oracle**: Compare outputs or traces across identical concrete test vectors between the reference target and reconstructed target.
4. **Portable build**: Extract platform-specific shims only after behavioral parity is verified against baseline captures.

## Compounding writes and three-boundary closing report

Before ending a session or rotating context, inspect existing Second Brain threads via `recall`, then `append` concrete findings (target SHA-256, Evidence IDs like `ev_<sha256>`, key offsets, IPC channel names, and resolved root causes), `update` invalidated claims, or `remember` a session handoff tagged `handoff`, `session`, and `<project-slug>` linked with directional edges (`part_of_project`, `caused_by`, `drawn_from`, `follows`). Mirror concise technical notes to `.rea/memories.md` for offline sessions.

Every final answer and deliverable file must separate conclusions cleanly into three explicit sections:

- **Verified**: Claims proven by observed tool output, file offsets, symbol names, `evidence_id` values, or passing test exit codes after the final change.
- **Unverified**: Work not executed or paths skipped because of scope, missing permissions, or environment limits.
- **Unknown**: Unresolved gaps, required follow-up probes, and missing user or host authority.

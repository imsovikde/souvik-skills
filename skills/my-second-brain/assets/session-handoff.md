# Session Handoff Template

Use this structure when calling `remember` at the end of a work session. Keep prose plain, specific, and direct. Replace every bracketed placeholder with real file paths, commands, exit codes, and observations before saving.

Project: <project-slug>
Workspace: <personal or company>
Tags: handoff, session, <project-slug>

## Task Summary

State in two or three direct sentences what problem was solved or advanced, why it mattered, and what changed in behavior.

## Files Changed

- `<path/to/file-1>`: summarize exact edit and purpose.
- `<path/to/file-2>`: summarize exact edit and purpose.

## Commands and Exit Codes

- `<exact command ran after final edit>`: exit code `<0 or N>`, observed `<concise result summary>`.

## Decisions and Rejected Options

- Kept `<chosen option>` because `<concrete technical reason>`.
- Rejected `<alternative>` because `<observed failure, limit, or tradeoff>`.

## Verification Boundaries

### Verified

State strictly what ran cleanly after the final edit and what inputs it covered.

### Unverified

State strictly what was not run locally, what ran under mocks, or what depended on external access.

### Unknown

State open questions, unmeasured production timing, or unresolved edge cases cleanly.

## Next Concrete Action and Blockers

Next step: `<exact next file, command, or review item>`.
Blockers: `<none, or exact failing command and error text>`.

## Memory IDs Disclosed

List every memory ID consulted, relied upon, created, updated, or linked during the session (emit all IDs when multiple apply):

- `<uuid-or-local-id>`: short one-line explanation of what this entry provided or changed.

## Graph Linking Checklist after Capture

1. Link this handoff entry (`source_id`) to the project anchor entry (`target_id`) with type `part_of_project`.
2. If this work resolved a failure entry, link `source_id` (handoff) to `target_id` (failure) with type `caused_by`.
3. If continuing an earlier handoff, ensure both entries carry `kind:episodic` before linking `source_id` to `target_id` with type `follows`.
4. Close any completed commitment or due item using `resolve(id, action="done")` or `resolve(id, action="outcome", result=...)`.

# Session Handoff Template

Use this structure when calling `remember` at the end of a work session. Keep prose plain, specific, and direct. Replace every bracketed placeholder with real file paths, commands, exit codes, and observations before saving.

Project: <project-slug>
Workspace: <personal or company>
Tags: handoff, session, <project-slug>

## Task Summary

Open the first 500 characters with `Decision:`, `Durable rule:`, `Goal:`, or `Root cause:` (targeting tier 4 to 5) or use `SESSION HANDOFF (YYYY-MM-DD):` for routine episodic milestones (tier 3 offline unless paired with a critical decision or rule cue) plus the project slug, observed fix, and verification exit code. Keep the total handoff within 1,600 characters (`CHUNK_MAX_CHARS`) when practical, and set `volatility: "state"` or `"durable"` to match permanence.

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

## Graph Linking Checklist after Capture

1. Link this handoff entry (`source_id`) to any project anchor entry (`target_id`) with type `part_of_project`.
2. If this work resolved a failure entry, link `source_id` (handoff) to `target_id` (failure) with type `caused_by`.
3. If continuing an earlier handoff, ensure both entries carry `kind:episodic` before linking `source_id` to `target_id` with type `follows`.
4. Close any completed commitment or due item using `resolve(id, action="done")` or `resolve(id, action="outcome", result=...)`.
5. In the final chat reply to the user, append ONLY the newly created `remember` UUID on one trailing bare line (`<uuid>`), omitting read or updated IDs.

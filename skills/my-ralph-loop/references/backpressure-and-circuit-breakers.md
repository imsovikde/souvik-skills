# Backpressure, Circuit Breakers, and Dual-Condition Exit Gates

This manual defines the deterministic safety gates built into `scripts/my_ralph_loop.py` and the anti-reward-hacking rules enforced across every iteration.

## 1. Dual-Condition Exit Gate

Natural-language heuristics alone cause false-positive early exits when an agent writes `"Phase 1 complete"` while tasks remain open. Explicit completion promises alone cause false exits if an agent lies to escape a difficult bug. `$my-ralph-loop` requires BOTH independent conditions to hold simultaneously:

1. **Structural Gate (`structural_complete == true`)**:
   - Required unchecked tasks (`- [ ]`) outside `OPTIONAL_SECTIONS` in `.ralph/fix_plan.md` equal `0`.
   - Required stories in `.ralph/prd.json` all satisfy `passes == true` (when `prd.json` exists).
   - Configured verification commands (build, typecheck, lint, tests) ran after the last edit with exit code `0`.
2. **Signal Gate (`explicit_exit == true`)**:
   - The agent emitted a valid `---RALPH_STATUS---` block containing `EXIT_SIGNAL: true`, OR emitted `<promise>EXACT_PHRASE</promise>` matching the configured completion promise.
   - **Explicit Intent Precedence**: If `---RALPH_STATUS---` explicitly sets `EXIT_SIGNAL: false`, the loop MUST continue even if `STATUS: COMPLETE` or natural-language keywords like `"done"` appear in prose.

### Standard `---RALPH_STATUS---` Block

```text
---RALPH_STATUS---
STATUS: IN_PROGRESS | COMPLETE | BLOCKED
TASKS_COMPLETED_THIS_LOOP: <int>
FILES_MODIFIED: <int>
TESTS_STATUS: PASSING | FAILING | NOT_RUN
WORK_TYPE: IMPLEMENTATION | TESTING | DOCUMENTATION | REFACTORING | DEBUGGING
PROGRESS: false | true
EXIT_SIGNAL: false | true
RECOMMENDATION: <one-line next step or blocker>
---END_RALPH_STATUS---
```

When running outside a git repository (such as a multi-repo workspace root), set `PROGRESS: true` or `FILES_MODIFIED: <N>` inside the status block so non-file actions like PR reviews count as progress. Inside a git repository, real repository diff state overrides self-reported file counts so a stuck model cannot keep the breaker closed by fabricating counts.

## 2. Three-State Circuit Breaker (`CLOSED` -> `HALF_OPEN` -> `OPEN`)

The circuit breaker prevents infinite token waste and identical retry loops:

| State | Entry Condition | Execution Allowed | Exit / Recovery Transition |
| :--- | :--- | :--- | :--- |
| `CLOSED` | Initial state or real progress detected | Yes | Moves to `HALF_OPEN` after 2 consecutive no-progress loops; moves directly to `OPEN` on threshold breach |
| `HALF_OPEN` | 2 consecutive loops with no progress | Yes (monitored) | Recovers to `CLOSED` immediately on verified progress; trips to `OPEN` if stagnation hits `cb_no_progress_threshold` |
| `OPEN` | Threshold breached (halted) | No (returns exit code `1`) | Moves to `HALF_OPEN` after `cb_cooldown_minutes` (default `30`), or `CLOSED` via `--reset` |

### Trip Thresholds (Configurable in `.ralphrc` / `ralphrc.template.json`)
- `cb_no_progress_threshold` (default `3`): Consecutive loops with unchanged repository fingerprint (`HEAD` + staged + unstaged + untracked hashes excluding `.ralph/**`).
- `cb_same_error_threshold` (default `5`): Consecutive loops hitting the same normalized two-stage-filtered error signature.
- `cb_test_only_threshold` (default `3`): Consecutive loops running only test commands with zero file changes or implementation work.
- `cb_permission_denial_threshold` (default `2`): Consecutive loops blocked by ungranted tool permissions (after filtering out compound-shell false positives where the base command matches allowed patterns).
- `cb_stale_rotations_threshold` (default `2`): Consecutive context rotations showing identical repository progress fingerprints.

## 3. Two-Stage Error Filtering and Permission Guard

1. **Two-Stage Error Extraction**:
   - **Stage 1**: Strip structured JSON field lines (`"is_error": false`, `"error_count": 0`, `"has_errors": false`) so diagnostic metadata never counts as runtime failure.
   - **Stage 2**: Match real failure signatures (`^Error:`, `^ERROR:`, `Traceback`, `AssertionError`, `FAILED`, `Exception`, `Fatal`, compiler `error TS`/`error[E`) across remaining lines and normalize line numbers/timestamps into a stable signature hash.
2. **Question-Loop Suppression**: If output detects the agent asking clarifying questions instead of acting (`"should I"`, `"which option"`, `"please confirm"`), log a directive to act autonomously under the Goal Contract rather than counting a question turn as forward progress.

## 4. Safe Literal `.ralphrc` Configuration Parsing

Never execute `.ralphrc` via shell `source` or `eval`. `my_ralph_loop.py` parses `.ralphrc` strictly as literal `KEY=VALUE` lines (or JSON via `.ralphrc.json`):
- Rejects any value containing `$(...)`, backticks, `${...}`, `&&`, `||`, `;`, or redirection operators.
- Validates integer fields strictly without shell arithmetic evaluation.
- Environment variables take precedence over `.ralphrc`, and CLI flags take precedence over environment variables.

## 5. Anti-Reward-Hacking and Humanizer Prose Locks

Every loop verification pass rejects these defects automatically:
- **Test Suppression (`HACK-01..04`)**: `.skip`, `.only`, `.todo`, `@pytest.mark.skip`, `@unittest.skip`, or typechecker suppression comments added during a fix loop.
- **Placeholder Stubs**: `// TODO`, `FIXME`, `... existing code`, `pass  # implement later`, or partial diffs claiming completion.
- **Deleted Guardrails (`DEL-*`)**: Removed validation checks, schema `.refine()` constraints, auth checks, or tenant filters (`owner_id`, `tenant_id`).
- **Prose Hygiene (`verify-prose`)**: Rejects UTF-8 BOM, mojibake, em/en dashes, spaced double hyphens, curly quotes, chatbot openings/closings, sycophancy phrases (`"Great PR!"`, `"Looks good"`), overused AI stock words, and accidental local user path or token literal leaks.

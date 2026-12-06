# Loop Architecture, Smart-Zone Rotation, and Handoffs

This manual documents the disk layout, task graph format, smart-zone context rotation rules, 7-section handoff ring archive, and multi-provider runner model synthesized for `$my-ralph-loop`.

## 1. Lineage and Provenance

`$my-ralph-loop` integrates verified engineering mechanisms from six open sources while preserving full MIT compatibility:
- **Geoffrey Huntley's Ralph Methodology**: Stateless outer loops (`while :`), repository-as-memory, one task per pass, and automated compiler/test backpressure.
- **Anthropic Official `ralph-loop` Plugin** (`anthropics/claude-plugins-official`, Apache-2.0): Session ID isolation, explicit `<promise>` completion tags, anti-lying completion discipline, and Windows Git Bash path handling.
- **Matt Pocock's Ralph Guides** (`aihero.dev`): Human-in-the-loop (`ralph-once`) before unattended (`afk-ralph`), the 40% context "smart zone" threshold, vertical-slice task sizing, and high-risk-first ordering.
- **Snarktank Ralph** (`snarktank/ralph`, MIT): Structured `prd.json` stories with `passes` flags and dependency-ordered priorities, append-only `progress.txt` with consolidated `## Codebase Patterns`, automatic branch archiving, and UI browser verification criteria.
- **Frank Bria's `ralph-claude-code`** (MIT): Dual-condition exit gate (`---RALPH_STATUS---`), 3-state circuit breaker, progress fingerprinting excluding `.ralph/**`, safe literal `.ralphrc` parsing, `OPTIONAL_SECTIONS` in `fix_plan.md`, clean-boundary context rotation (`boundarySkip` / `guardSkip`), 7-section handoff with 20-slot ring archive, evidence re-surfacing, and multi-provider CLI matrix.
- **Ralph Orchestrator**: Role hats (`Planner`, `Builder`, `Verifier`, `Reviewer`) and structured `.ralph/` diagnostic logs.

## 2. Canonical `.ralph/` Workspace Layout

Running `python scripts/my_ralph_loop.py init` establishes an isolated `.ralph/` control directory so project roots stay uncluttered:

```text
.ralph/
|-- PROMPT.md                  # Deduplicated Goal Contract and iteration rules
|-- fix_plan.md                # Checkbox backlog with priority + OPTIONAL_SECTIONS
|-- prd.json                   # Machine-readable story queue with passes flags
|-- progress.txt               # Top ## Codebase Patterns + append-only iteration log
|-- AGENT.md                   # Verified build, lint, typecheck, and test commands
|-- memories.md                # Local fallback/mirror for Second Brain lessons
|-- goal.json                  # Active Goal Contract, rotation count, progress hash
|-- handoff.md                 # Latest 7-section handoff note
|-- handoffs/                  # 20-slot ring archive (00.md through 19.md)
|-- events.jsonl               # Append-only lifecycle event trail
|-- .ralphrc                   # Safe literal config (parsed as data, never sourced)
|-- .circuit_breaker_state     # 3-state breaker JSON state
|-- .circuit_breaker_history   # Transition log array
|-- .exit_signals              # Rolling 5-entry test-only / done / exit window
`-- archive/                   # Previous runs archived on branchName changes
```

When `.ralph/prd.json` already exists with a different `branchName` from the new task, `init` automatically moves the prior `prd.json`, `fix_plan.md`, and `progress.txt` into `.ralph/archive/YYYY-MM-DD-<branch-slug>/` and resets active logs cleanly.

## 3. Task Sizing and `OPTIONAL_SECTIONS`

1. **One Story Per Iteration**: Every user story in `prd.json` / `fix_plan.md` must fit comfortably inside a single 40% smart-zone context window. Split broad tasks ("build auth") into vertical slices ("add user schema and migration", "implement token verification helper", "wire login handler and integration tests").
2. **High-Risk First**: Order stories by dependency and technical risk (`priority: 1, 2, 3...`). Resolve schema contracts, security boundaries, and external API seams before downstream UI wiring.
3. **Non-Blocking Optional Sections**: Place stretch goals under headings matching `OPTIONAL_SECTIONS` (`Optional`, `Future`, `Future Enhancements`, `Nice to Have`). `my_ralph_loop.py` ignores unchecked checkboxes inside those headings when evaluating completion so optional work never stalls the exit gate.

## 4. Smart-Zone Rotation and Clean Boundaries

Single-session loops accumulate stale tool outputs and failed attempts past ~40% of the context window, degrading reasoning accuracy. Naive resets avoid bloat but erase evidence that earlier checks already passed. `$my-ralph-loop` resolves both traps using guarded context rotation:

1. **Clean-Boundary Guard (`boundarySkip`)**: Never checkpoint or rotate during an aborted/interrupted turn (`--aborted`), a failed/refusal turn (`reason != "answer"`), or while background subagents are still running (`--running-subagents > 0`).
2. **Guard Limits (`guardSkip`)**: Enforce `min_turns_between_rotations` (default `3`) and `max_rotations` (default `20`), and track consecutive stale rotations where the repository progress fingerprint (excluding `.ralph/**`) stays identical. Two consecutive stale rotations pause the goal rather than rotating infinitely.
3. **7-Section Structured Handoff (`handoff.md` + Ring Archive)**:
   - `1. Goal`: Exact verbatim Goal Contract from `.ralph/goal.json`.
   - `2. Done so far`: Concrete files edited, commits created, and checks passed.
   - `3. Evidence to re-surface`: Exact verification commands that must run first in the next session or fresh window.
   - `4. In flight`: Current active hypothesis and incomplete step.
   - `5. Next steps`: Ordered list of at most 5 concrete steps.
   - `6. Dead ends`: Rejected approaches and exact failure causes so future passes never repeat them.
   - `7. Pointers`: Key files and reference paths to read first.
   - `Repository state`: Captured directly by Python running `git status --porcelain=v1 --branch` (never trusting model memory).
4. **Evidence Re-Surfacing Rule**: The first action after any context reset, `/compact`, `/clear`, or fresh CLI spawn is executing the commands under `3. Evidence to re-surface` so current reality is re-observed in tool output before further edits proceed.

## 5. Multi-Provider Headless AFK Runners

Use `python scripts/my_ralph_loop.py runner` to generate bounded fresh-process shell loops (`ralph-afk.sh` or `ralph-afk.ps1`) matching your installed CLI:

| Provider | Non-Interactive Command | Structured Output Flag | Session Resume Capability | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `claude` | `claude -p --output-format json` | `--output-format json` / `stream-json` | `--session-id` / `--resume` | Supports `--allowedTools`; on Windows prefer Git Bash `Git/bin/bash.exe` over WSL bash |
| `codex` | `codex exec` | `--json` / `-o <last_message>` | `codex exec resume <id>` | Supports `--output-schema` and `-s` sandbox modes |
| `gemini` | `gemini -p` | `-o json` / `stream-json` | `--session-id` / `-r` | Supports approval modes (`default`, `auto_edit`, `plan`) |
| `opencode` | `opencode run` | `--format json` | `-s <id>` / `-c` | Accepts `-m provider/model` overrides |
| `copilot` | `copilot -p` | Plain text only | `--resume` / `--continue` | Relies on text `---RALPH_STATUS---` block since no JSON stream is emitted |

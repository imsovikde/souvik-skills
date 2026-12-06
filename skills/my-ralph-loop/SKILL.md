---
name: my-ralph-loop
description: Autonomous Second Brain-infused execution loop combining silent dictation repair and intent deduction for sparse prompts, smart-zone fresh-context handoffs, 3-state circuit breakers, dual-condition exit gates, and hard verification backpressure. Use when running persistent iterative coding, research, or writing tasks, recovering stalled loops, or building verified multi-step workflows that refuse to stop until checks pass.
---

# My Ralph Loop

An unbreakable, cross-agent iterative engineering and execution loop. It combines Second Brain persistent memory, intent deduction for sparse or voice-dictated prompts, fresh-context smart-zone rotation, a 7-section handoff ring archive, a 3-state circuit breaker, a dual-condition exit gate, and zero-sycophancy verification backpressure.

Consult the reference manuals on demand as each phase requires:
- `references/second-brain-and-intent-deduction.md`: Second Brain MCP recall/write protocol, truncation guard, offline degradation to `.ralph/memories.md`, and 4-step dictation repair / intent deduction for incomplete prompts.
- `references/loop-architecture-and-handoffs.md`: Smart-zone rotation (`< 40%` context), `boundarySkip`, `prd.json` and `fix_plan.md` schemas (`OPTIONAL_SECTIONS`), `progress.txt`, 7-section `.ralph/handoff.md` ring archive, and multi-provider AFK runners.
- `references/backpressure-and-circuit-breakers.md`: Dual-condition exit gate (`---RALPH_STATUS---` + `<promise>`), 3-state circuit breaker (`CLOSED`/`HALF_OPEN`/`OPEN`), two-stage error parsing, safe literal `.ralphrc` parsing, anti-reward-hacking rules, and prose hygiene checks.

## Operating Laws

1. **No AI Sycophancy or Speculative Completion**: Never emit opening praise, conversational filler, `"should work"`, `"looks good"`, placeholder stubs (`TODO`, `... existing code`), or unverified completion promises. State findings and failures directly with `file:line` paths and observed exit codes.
2. **Evidence Before Completion**: Never mark a story complete or claim success without running the real build, typecheck, lint, test, or browser checks after the final edit and observing exit code `0`.
3. **Three-Boundary Reporting**: Every final report and handoff explicitly states `Verified` (command + exit code + output), `Unverified`, and `Unknown`. Omitting unverified or unknown scope counts as an error.
4. **Smart-Zone Context Discipline**: Work on one atomic task per iteration to keep reasoning inside the first 40% of the context window. Never pack unbounded multi-feature implementations into one bloated pass.
5. **Subordinate Risk Guardrail**: Repair rough wording silently and deduce intent from primary sources, while keeping the user's actual objective intact. If a request carries a factual contradiction, destructive trap, or security flaw, warn plainly in 1 to 3 direct sentences, propose the safe path, and pause only when user confirmation or a missing user-only credential is strictly required.

## 6-Phase Execution Engine

### Phase 0: Second Brain Recall Gate and Intent Deduction
Run memory and primary-context lookup BEFORE planning or editing:
1. **Second Brain Connection Check**: Whenever any Second Brain MCP server or memory tool is connected (`second-brain` tools `get_prompt_capsule`, `list_recent`, `list_projects`, `recall`, `brief`, `get`), execute the Recall Gate in parallel:
   - Read active preferences/constraints via `get_prompt_capsule` (when supported), `list_recent(n=5)`, and `list_projects()`.
   - Run `recall(query, project=<slug>, topK=8)` with explicit subject keywords and `recall(query, tag="failure", hops=1)` for touched subsystems to surface past failure patterns.
   - Run `brief(project=<slug>)` for open commitments and standing rules.
   - **Truncation Guard**: Whenever any `recall` or `list_recent` item ends with a truncated marker or `truncated: true`, call `get(id)` before quoting or acting on its details.
   - **Offline / Access-Gate Fallback**: If Second Brain is unavailable, disconnected, or returns an auth/Access redirect (e.g., `302` to `cloudflareaccess.com`), state the unavailability once plainly, initialize/read `.ralph/memories.md` and local disk records instead, and continue working. Never fabricate recalled facts.
2. **Primary Repository & Artifact Inspection**: Read project governing files (`AGENTS.md`, `CLAUDE.md`, `INVARIANTS.md`, `HALL_OF_SHAME.md`, `README.md`, `package.json`), recent commits (`git log -n 10 --oneline`), and any files or URLs referenced in the request.
3. **Silent Dictation Repair and Intent Deduction**: If the user's prompt is short, rough, fragmented, or voice-dictated with speech-to-text homophones, deduce the underlying strategic goal using Second Brain context, project glossary, and codebase inspection. Formulate a concrete **Goal Contract** (Target Scope, In-Scope, Out-of-Scope, Hard Invariants, Acceptance Checks) without complaining about missing jargon.
4. **Single Blocker Question Rule**: Do not halt to ask questions whose answers exist in Second Brain, code, or git history. Ask one targeted question ONLY if an irreversible external action or an undiscoverable user-only fact/credential remains missing after reading all local sources.

### Phase 1: Task Graph and `.ralph/` State Setup
Initialize disk state deterministically before entering work iterations:
```bash
python scripts/my_ralph_loop.py init --goal "<Goal Contract>" --branch "<branch>"
```
1. Break the Goal Contract into dependency-ordered vertical-slice stories in `.ralph/prd.json` and `.ralph/fix_plan.md`. Place schema, data, security, and high-risk architectural foundations first; place UI or downstream integrations after dependencies.
2. Put genuinely non-blocking backlog ideas under `## Optional`, `## Future`, or `## Nice to Have` (`OPTIONAL_SECTIONS`) so they never deadlock exit checks.
3. For each story, define machine-checkable acceptance criteria (exact CLI commands, tests, schema checks, or UI browser verification). Never write vague criteria like `"works properly"`.

### Phase 2: Atomic Loop, Role Lenses, and Context Rotation
Execute one story per iteration:
1. Pick the highest-priority incomplete required story:
   ```bash
   python scripts/my_ralph_loop.py next
   ```
2. Adopt the appropriate engineering lens for the current step (`Planner` -> `Builder` -> `Verifier` -> `Reviewer`) while modifying the minimum clean surface needed.
3. After passing local checks for that single story, update `.ralph/prd.json` (`passes: true`), check off the item in `.ralph/fix_plan.md`, append concrete discoveries to `.ralph/progress.txt` (consolidating reusable codebase rules under `## Codebase Patterns` at the top), and commit cleanly per repo attribution rules.
4. **Clean-Boundary Context Rotation**: When approaching ~40% context saturation or before switching phases on large workloads, verify no subagents are running (`--running-subagents 0`) and the turn ended cleanly (`--aborted false`), then checkpoint:
   ```bash
   python scripts/my_ralph_loop.py checkpoint --goal "<Goal>" --done "..." --evidence "<cmd1>; <cmd2>" --in-flight "..." --next-steps "..." --dead-ends "..." --pointers "..."
   ```
   This captures actual `git status` from the repository, writes the 7-section `.ralph/handoff.md`, rotates older notes into `.ralph/handoffs/00..19.md`, and tracks progress fingerprints (excluding `.ralph/**`).
5. **Evidence Re-Surfacing Invariant**: Whenever resuming from `.ralph/handoff.md` or restarting a fresh session/iteration, immediately re-run the commands listed under `3. Evidence to re-surface` to observe current live outputs before editing new files. Never retry approaches documented under `6. Dead ends`.

### Phase 3: Hard Verification Backpressure and Anti-Reward-Hacking
Before accepting any story or concluding the loop, enforce strict verification:
- Run the project's real build, typecheck, lint, and full test suites after the final edit.
- For UI or live web work, inspect rendered routes in the host's built-in browser tool and check narrow mobile and desktop viewports (`360px`+ with zero horizontal overflow).
- Audit every modified file against `HACK-*` reward-hacking signatures: zero `.skip` / `.only` / `.todo` test bypasses, zero silenced errors, zero removed validation or auth checks, zero tautological assertions, and zero unused helper functions.
- For any prose deliverable (documentation, PR comments, emails, release notes), lint with:
  ```bash
  python scripts/my_ralph_loop.py verify-prose <file>
  ```
  Fix all flagged em/en dashes, spaced double hyphens, curly quotes, chatbot filler, banned AI vocabulary, or local path/credential leaks before delivery.

### Phase 4: Dual-Condition Exit Gate and 3-State Circuit Breaker
Never rely on a single keyword or self-reported mood to stop or spin:
1. Evaluate each iteration's log/output and repository progress through the deterministic analyzer and circuit breaker:
   ```bash
   python scripts/my_ralph_loop.py analyze --output <log_file>
   python scripts/my_ralph_loop.py breaker --eval
   ```
2. **3-State Circuit Breaker (`CLOSED` -> `HALF_OPEN` -> `OPEN`)**:
   - Real repository progress (`HEAD` commit change or non-`.ralph/` diff) resets stagnation counters. Inside git repositories, LLM self-reports (`FILES_MODIFIED`) never override empty git diffs.
   - Circuit opens (`OPEN`, halting runaway loops) on `3` consecutive loops without progress, `5` consecutive loops with the same two-stage-filtered error, `3` consecutive test-only loops, `2` consecutive permission denials (filtering compound-command false positives), or `2` consecutive stale context rotations.
   - Recovery enters `HALF_OPEN` after configured cooldown (`cb_cooldown_minutes`) or `--reset`.
3. **Dual-Condition Exit Gate**: The loop stops with `COMPLETE` ONLY when BOTH:
   - Structural Gate passes: `0` unchecked required tasks in `.ralph/fix_plan.md` / `prd.json` AND verification commands exited `0`.
   - Signal Gate passes: Explicit `---RALPH_STATUS---` block sets `EXIT_SIGNAL: true` (never overridden when explicitly `false`) or exact `<promise>COMPLETE</promise>` matches the contract.
4. For unattended CLI execution across Claude Code, Codex, Gemini CLI, OpenCode, or Copilot, generate a fresh-process AFK runner with:
   ```bash
   python scripts/my_ralph_loop.py runner --provider <claude|codex|gemini|opencode|copilot> --max-iterations 20
   ```

### Phase 5: Second Brain Write Gate and Verified Handoff
When the loop finishes or halts on a verified blocker:
1. If Second Brain is connected, check existing entries (`recall`) before writing so you `append` or `update` ongoing threads rather than duplicating them, or `remember` one structured session handoff tagged `handoff`, `session`, and the active project slug, plus `link` (`part_of_project`, `caused_by`) and `resolve` completed items. Also mirror concise learnings into `.ralph/memories.md`.
2. If Second Brain is disconnected, record the full handoff in `.ralph/memories.md` and report the outage once plainly in the final summary.
3. Deliver the final summary strictly under `Verified`, `Unverified`, and `Unknown` boundaries with exact file paths, commands, and exit codes.

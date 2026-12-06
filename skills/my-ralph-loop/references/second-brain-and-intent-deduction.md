# Second Brain Integration and Sparse-Prompt Intent Deduction

This manual defines how `$my-ralph-loop` uses any available Second Brain connection and repository artifacts to repair incomplete or voice-dictated prompts, maintain continuity across iterations, and prevent memory confabulation.

## 1. Second Brain Discovery and Connection Handling

Before generating a plan, creating `.ralph/` files, or editing source code, probe which persistent memory interface is active in the current agent session:

1. **MCP Second Brain Server** (such as `second-brain` exposing `get_prompt_capsule`, `list_recent`, `list_projects`, `recall`, `get`, `brief`, `remember`, `append`, `update`, `link`, `resolve`):
   - Call `get_prompt_capsule(kind="core")` (and `kind="project"` when a project slug exists) to load stable identity, tone, formatting, and hard safety constraints.
   - Call `list_recent(n=5)` and `list_projects()` to resolve the real project slug instead of guessing tags or slugs.
   - Call `recall(query, project=<slug>, topK=8)` with explicit subject names resolved from the workspace.
   - Call `recall(query, tag="failure", hops=1)` for every subsystem touched so prior root causes and regressions surface before code changes begin.
   - Call `brief(project=<slug>)` to inspect due items, open commitments, stale facts, and pending insights.
2. **Project or Local Memory Fallback**:
   - When no Second Brain MCP server is connected, or when calls fail (including HTTP `302` redirects to an access login page or auth timeout), announce the outage and missing recall scope plainly once.
   - Fall back immediately to `.ralph/memories.md`, `.ralph/progress.txt`, repository `AGENTS.md`, `CLAUDE.md`, `INVARIANTS.md`, `HALL_OF_SHAME.md`, and recent `git log` history.
   - Never pretend Second Brain recall or write gates ran when disconnected.

## 2. Truncation Guard and Claim Verification

Memory snippets returned by `recall` or `list_recent` are often truncated previews.

- Whenever an entry ends with a truncation marker or sets `truncated: true`, call `get(id)` to fetch the complete entry before quoting numbers, commands, URLs, file paths, or decisions from it.
- Treat every recalled entry as a timestamped claim rather than current truth. Re-read the live file on disk or check live `git status` before acting on any older memory.
- If `semantic_unavailable` is reported, treat the search as keyword-only and widen queries explicitly.

## 3. Four-Step Intent Deduction for Insufficient Prompts

Users frequently issue short prompts, typos, incomplete fragments, or spoken voice-dictation transcripts with speech-to-text homophones. Never stall or reject a task because wording is imperfect.

### Step 1: Collect Context Before Interpreting Words
Read Second Brain capsules/recalls, repository root documentation (`AGENTS.md`, `README.md`, `package.json`, `git log -n 10`), and any filenames or URLs named in the prompt.

### Step 2: Repair Dictation Homophones and Tool Names Silently
Map phonetically garbled phrases against verified repository files, installed skills, and Second Brain glossary terms:
- Match near-homophones for installed tools or skills against actual names on disk (for example, `"skill safe"` -> `skill-ship`, `"march gate"` -> `merge-gate`, `"by the grill"` -> `grill-me`).
- Repair truncated technical or statutory nouns using project schemas and past session notes without altering the user's strategic intent.

### Step 3: Build a Concrete Goal Contract
Translate the deduced intent into five explicit fields stored inside `.ralph/goal.json` and `.ralph/PROMPT.md`:
1. **Objective**: Plain-language description of the finished outcome.
2. **In-Scope Deliverables**: Exact files, modules, tests, PRs, or documents required.
3. **Out-of-Scope Boundaries**: Systems and files that must remain untouched.
4. **Hard Invariants**: Repo signing rules, test gates, schema parity, byte/character budgets, or prose constraints from Second Brain and `AGENTS.md`.
5. **Machine-Checkable Acceptance Criteria**: Exact commands and observed outputs that prove completion.

### Step 4: Subordinate Risk and Single Blocker Rule
- Execute faithfully under the deduced goal instead of drifting into unrequested rewrites.
- If the user's request contains a factual contradiction, security vulnerability, or regression trap discovered in primary files, state the risk plainly in 1 to 3 direct sentences (zero flattery or lecturing), show the safe alternative, and proceed safely.
- Pause to ask one focused question ONLY when an irreversible external mutation (publishing, deleting shared state, submitting external filings) or a missing user-only credential cannot be deduced from local records.

## 4. Session-End Write, Link, and Resolve Protocol

Before ending a loop or closing a session:

1. **Recall Before Write**: Query Second Brain for existing active threads on the same topic.
   - Use `append` when adding progress, test output, or resolution notes to an ongoing thread.
   - Use `update` when replacing an outdated or corrected statement.
   - Use `remember` only for genuinely new durable facts, architectural decisions, or a session handoff.
2. **Handoff Memory Contract**: Store one session handoff tagged `handoff`, `session`, and `<project-slug>` containing: task summary, exact files changed, commands executed with exit codes, rejected options and why, `Verified` / `Unverified` / `Unknown` boundaries, next action, and open blockers.
3. **Directional Graph Links**: Remember arrows point `source_id -> target_id`:
   - `part_of_project`: session handoff -> project entry
   - `caused_by`: resolution memory -> failure memory it fixed
   - `follows` / `decided`: episodic event -> preceding event or decision
   - `supersedes`: replacement fact -> outdated fact (deprecates target)
4. **Close Open Commitments**: Call `resolve` on completed commitments (`done`), verified insights (`confirm_insight` / `dismiss_insight`), or reviewed decisions (`outcome`).
5. **Local Mirror**: Always mirror concise reusable lessons into `.ralph/memories.md` so offline or cross-client iterations retain them even without MCP connectivity.

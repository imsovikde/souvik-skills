---
name: pr-pilot
description: Autonomous PR queue triage, Dependabot and fork supply-chain auditing, Dual Safety and Productivity evaluation, exact headRefOid CI locking, interactive conflict grilling, and non-destructive Draft fallback for GitHub repositories. Use when reviewing, auditing, triaging, or merging one pull request or all open pull requests into main.
---

# PR Pilot

Autonomous pull request triage, security auditing, dual-gate verification, and merge orchestration across GitHub repositories. Handles single PRs and full repository PR queues across maintainer, Dependabot, Renovate, Release Please, and external fork contributions without prematurely merging or destructively closing blocked work.

Consult reference manuals before making architectural decisions or handling edge cases:
- `references/queue-provenance-and-ci-lock.md`: Provenance classification, topological merge sequencing, worktree isolation, and exact head-SHA CI verification rules.
- `references/safety-productivity-draft-grill.md`: Dual Safety and Productivity scoring matrix, supply-chain signatures, Draft conversion commands, Interactive Conflict Grill protocol, and comment hygiene checks.

## Core Invariants

1. **Mode Separation (`audit` vs `merge`)**:
   - In Audit Mode (user requests review, inspection, or triage without ordering a merge), inspect the PR(s), post a verified review comment, and halt before merging.
   - In Merge Mode (user instructs merging a PR, a set of PRs, or all open PRs), merge only when Safety is `SAFE`, Productivity is `PRODUCTIVE`, local merged-tree verification exits `0`, zero conflict or tradeoff forks remain unresolved, and 100% of active CI checks succeed on the current head commit SHA (`headRefOid`).
2. **Hard Head-SHA CI Lock**:
   - Never merge into `main`, and never pass `--admin` to bypass branch protection, until every active and required GitHub Actions workflow, check run, commit status, security scan, and preview deployment on the exact audited `headRefOid` finishes with `success` (or is a documented path-filtered workflow skip).
   - Any `pending`, `queued`, `in_progress`, `waiting`, `action_required`, `stale`, `cancelled`, `timed_out`, `failure`, or zero-check state when pull request workflows exist blocks merge immediately.
   - If a commit push or rebase changes `headRefOid` after audit starts, prior approval is void. Re-run checks against the new commit SHA.
3. **Dual Safety and Productivity Gate**:
   - **Safety axis (`SAFE`, `UNSAFE`, `CATASTROPHIC`)**: Verify runtime correctness, security boundaries, supply-chain integrity, deleted guardrails, and unhacked tests against full `main` context.
   - **Productivity axis (`PRODUCTIVE`, `STALE_OR_REDUNDANT`, `NET_NEGATIVE`)**: Confirm the PR advances `main` meaningfully rather than duplicating already merged commits, adding empty diffs, downgrading versions, or introducing speculative churn.
4. **Non-Destructive Draft Rule (Never Close Blocked PRs)**:
   - Never run `gh pr close` on failing, unsafe, or redundant PRs unless the user explicitly commands closing.
   - Convert ready PRs that fail Safety, Productivity, or persistent CI gates to Draft mode via `gh pr ready <PR> --undo -R <OWNER/REPO>` (falling back to GraphQL `convertPullRequestToDraft`), disable active auto-merge (`gh pr merge <PR> --disable-auto`), post exact `file:line` and CI run-ID findings, and move cleanly to the next PR in queue.
   - Keep existing Draft PRs in Draft. If repository permissions deny Draft conversion on an external fork, keep it open unmerged, disable auto-merge, post findings, and record the raw API error.
5. **Dirty Worktree Isolation**:
   - Always check `git status --porcelain` first. Never switch branches or run `gh pr checkout` in a dirty workspace.
   - Test candidate PR merges (`origin/<default> + PR HEAD`) inside disposable `git worktree` checkouts and delete temporary worktrees and local `pr-*` refs afterward.

## Execution Workflow

### Step 1: Repository Rules, Provenance, and Memory Preflight
1. Fetch fresh `origin/<default-branch>`. Inspect `AGENTS.md`, `CLAUDE.md`, `INVARIANTS.md`, `HALL_OF_SHAME.md`, `.github/workflows/*.yml`, `dependabot.yml`, release manifests (`package.json`, `release-please-config.json`), and `git log -5` to establish exact merge strategy (`--squash` default when allowed), commit attribution, and signing requirements.
2. Check repository persistent memory (when configured) for prior subsystem failures, release gotchas, and open branch rules before forming a plan.

### Step 2: Queue Triage and Merge Ordering
Run deterministic queue sorting when reviewing multiple open PRs:
```bash
gh pr list -R <OWNER/REPO> --state open --json number,title,author,isDraft,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,url,files > prs.json
python scripts/pr_pilot.py triage --input prs.json --default-branch main
```
Follow the emitted sequence across lanes:
1. CI/workflow and build fixes
2. Security and bug fixes
3. Tooling, action, and bundler dependency bumps
4. Application and framework dependency bumps
5. Feature and documentation PRs
6. Release meta PRs (such as Release Please) last, only after preceding commits land and release workflows include all test/build dependencies.

Re-fetch `origin/<default-branch>` and re-evaluate remaining open PRs after every single merge so cascading lockfile conflicts or superseded branches are caught before acting.

### Step 3: Supply-Chain Scan and Differential Audit
1. Fetch PR head safely (`git fetch origin pull/<PR>/head:pr-<PR>`) and inspect raw diff security signals:
   ```bash
   python scripts/pr_pilot.py scan-diff --base origin/main --head pr-<PR>
   ```
   Confirm `scan-diff` checks pass: zero bidirectional or zero-width Unicode (`TROJAN_UNICODE`), zero workflow poisoning (`pull_request_target`, `${{ github.event.* }}` interpolation, unpinned external actions), zero unexpected `package.json` install hooks, zero `REDACT-01` secret matches, zero accidental version downgrades, and zero unverified `DEL-*` guardrail deletions or `HACK-*` test skips.
2. Read 100% of modified files across full repository context rather than skim-reading diff hunks alone:
   - **Standards axis**: Naming, edge-case bounds, duplicated logic, UI responsiveness/interactive states, schema parity, and test assertions actually exercising the modified paths.
   - **Spec axis**: Fidelity against linked issues (`gh issue view`), PR description, or upstream dependency changelogs (`Dependabot`/`Renovate`).
   - **Review threads**: Audit all unresolved PR comments and external bot reviews (such as CodeRabbit) directly against `HEAD` lines before accepting or fixing any claim.

### Step 4: Cold Worktree Verification and Dual Verdict
1. Create an isolated worktree detached on `origin/<default-branch>`, merge `pr-<PR>` with `--no-commit --no-ff`, and run cold repository test, lint, typecheck, validator, and build suites inside that worktree. Record exact commands and exit codes.
2. Capture fresh PR JSON (`gh pr view <PR> -R <OWNER/REPO> --json number,title,body,author,isDraft,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,statusCheckRollup,reviewDecision,files,commits,url`) and evaluate all gates:
   ```bash
   python scripts/pr_pilot.py evaluate --pr-json pr.json --base origin/main --head pr-<PR> --workflows-dir .github/workflows --expected-head-sha <AUDIT_SHA> --mode merge --repo <OWNER/REPO>
   ```
   Interpret exit codes strictly:
   - Exit `0`: Safe, Productive, CI green on `headRefOid`, zero conflicts -> ready for comment check and Step 6 execution.
   - Exit `2`: Healthy PR waiting on CI completion, rebase, or re-audit after SHA shift -> wait cleanly (`gh pr checks <PR> --watch`) instead of prematurely drafting or merging.
   - Exit `3`: Blocked by Safety failure, Productivity failure, failing CI, wrong base, or version downgrade -> prepare non-destructive Draft conversion (`CONVERT_TO_DRAFT`).
   - Exit `4`: Conflicting files, unresolved review threads, unsigned commit policy conflict, or fork `action_required` CI -> enter Step 5 Grill.

### Step 5: Interactive Conflict Grill
When exit code `4` triggers or an engineering tradeoff remains (breaking major upgrade, unsigned fork commits under verified-signature branch protection, competing conflict resolution options):
- Never pass blind `git checkout --ours` or `--theirs`.
- Extract conflicting hunks cleanly and run a short numbered frontier prompt (`Q1`, `Q2`) stating the competing behavior and a concise recommended resolution worded so `"yes"` approves it.
- Only commit conflict resolutions or surgical fixes inside a branch you are authorized to update, adhering strictly to repository author, trailer-free, and signature requirements. Re-run cold suites and wait for fresh CI on the updated `headRefOid`.

### Step 6: Clean-Prose Comment Check and Final Execution
1. Draft direct factual PR findings citing verified `file:line` spans, local exit codes, and CI run IDs. Lint prose before posting:
   ```bash
   python scripts/pr_pilot.py check-comment comment.md
   ```
   Fix any flagged em/en-dashes, curly quotes, chatbot filler, stock AI words, local path leaks, or secret patterns until exit `0`.
2. Publish via `gh pr comment <PR> --body-file comment.md -R <OWNER/REPO>`.
3. Execute `CONVERT_TO_DRAFT` (`gh pr merge <PR> --disable-auto` + `gh pr ready <PR> --undo`) or verified `ALLOW_MERGE` (`gh pr merge <PR> --squash` or repo-configured strategy) without passing `--admin`. Verify `origin/<default-branch>` advances and check post-merge CI/release workflows on `main`.
4. Clean up all temporary worktrees (`git worktree remove --force`) and temporary `pr-*` refs, record a persistent memory handoff if enabled, and report `Verified`, `Unverified`, and `Unknown` boundaries for every PR.

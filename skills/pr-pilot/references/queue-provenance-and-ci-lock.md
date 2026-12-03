# Queue Provenance, Topological Merge Order, and Head-SHA CI Lock

Use this reference during Stage 2 (Queue Triage), Stage 4 (CI Locking), and isolated worktree testing inside `pr-pilot`.

## 1. Provenance Taxonomy

Classify every open pull request into one primary provenance group before evaluating diffs or CI:

| Class | Detection Signal | Required Extra Audit |
| :--- | :--- | :--- |
| `human` | Direct maintainer or collaborator PR (`isCrossRepository == false`, non-bot login) | Standard full diff, deleted-guard, UI/backend parity, and author/signing rules |
| `dependabot` | Login `dependabot[bot]` / `app/dependabot` or branch prefix `dependabot/` | Version jump (`patch`/`minor` vs `major`), lockfile formatting, peer bounds, action `action.yml` compatibility |
| `renovate` | Login `renovate[bot]` / `app/renovate` or branch prefix `renovate/` | Grouping boundaries, automerge overrides, lockfile hash parity, engine compatibility |
| `release-please` | Login `github-actions[bot]` / `app/github-actions` or branch `release-please--*` or release title | Only release manifests changed, zero version downgrades (`X.Y.Z` < current `main`), publish workflows contain all build/test dependencies |
| `external-fork` | `isCrossRepository == true` or foreign head owner | Raw supply-chain diff scan first (workflow poisoning, install hooks, obfuscation, Bidi controls), commit signature status, `action_required` CI approval state |
| `draft` | `isDraft == true` | Audit as read-only unless explicitly targeted; keep in Draft when blocked |

## 2. Deterministic Merge Sequencing

Merging a repository queue in arbitrary numeric order triggers rebase conflicts, CI cancellation storms, and temporary breakages when downstream framework bumps land ahead of tooling fixes. Run `python scripts/pr_pilot.py triage` to sort open PRs along two constraints:

1. **Six Priority Lanes (ascending)**:
   - Lane 1 (`ci_workflow_fix`): `.github/workflows/*` repairs, test runner fixes, formatting restores.
   - Lane 2 (`security_bug_fix`): `fix:` bug patches and CVE / CodeQL / advisory fixes.
   - Lane 3 (`tooling_infra_bump`): GitHub Actions updates (`actions/*`, `setup-node`, `setup-python`), linters, CLIs, and deployer adapters (`wrangler`, `opennext`, lockfile tooling).
   - Lane 4 (`app_dependency_bump`): Runtime and framework updates (`next`, `react`, core SDKs) that often depend on Lane 3 tooling compatibility.
   - Lane 5 (`feature_docs`): `feat:`, `docs:`, `refactor:`, `chore:`.
   - Lane 6 (`release_meta`): `release-please` release PRs strictly last, after all upstream feature/fix/CI commits have landed on `main` so Release Please regenerates final changelog and version notes cleanly.

2. **Dependency Edges and Conflict Clusters**:
   - **Stacked PRs**: If `PR B.baseRefName == PR A.headRefName`, PR A must merge before PR B.
   - **Non-default base branch**: If `PR.baseRefName != default_branch` and no open parent PR exposes `headRefName == PR.baseRefName`, flag `NON_DEFAULT_BASE` immediately (stale release/dev target branches frequently bundle duplicate or already-merged commits).
   - **Shared lockfile or manifest overlap**: Group PRs modifying the same lockfiles (`package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, `Cargo.lock`, `go.sum`, `skill-versions.lock.json`, `.claude-plugin/marketplace.json`). Merge one group leader at a time, fetch fresh `origin/<default_branch>`, let bots rebase (`@dependabot rebase`) or sync cleanly, and wait for new CI on the updated `headRefOid`.

## 3. Clean Worktree Isolation Protocol

Never run `gh pr checkout` in a dirty working tree and never switch branches away from uncommitted local work.

1. Run `git status --porcelain`.
2. Fetch fresh `origin/<default>` (`git fetch origin <default>`).
3. Fetch candidate PR ref into a dedicated local namespace:
   `git fetch origin pull/<PR>/head:pr-<PR>`
4. Create a temporary worktree detached at `origin/<default>`:
   `git worktree add --detach "<temp_worktree_dir>" "origin/<default>"`
5. Merge without committing (`git merge --no-commit --no-ff pr-<PR>`) inside `<temp_worktree_dir>` to produce the exact candidate merge tree and detect textual conflicts deterministically (`git diff --name-only --diff-filter=U`).
6. Execute cold local verification (`npm ci` / `npm test` / `pytest` / `npm run build` etc.) inside `<temp_worktree_dir>`.
7. Always clean up on exit or abort:
   `git worktree remove --force "<temp_worktree_dir>"` and `git branch -D pr-<PR>`.

## 4. Exact Head-SHA CI Completeness Contract

A pull request has zero merge permission into `main` until every active, required, and workflow-triggered CI check finishes green on the exact commit SHA audited (`headRefOid`).

1. Capture `expected_head_sha = headRefOid` before reviewing files.
2. Never pass `--admin` or bypass GitHub branch protection rulesets.
3. Inspect full check state with `python scripts/pr_pilot.py ci-lock`:
   - Poll both `statusCheckRollup` (CheckRuns + StatusContexts) and `.github/workflows/*.yml`.
   - **Blocking states**: `IN_PROGRESS`, `QUEUED`, `WAITING`, `REQUESTED`, `PENDING`, `FAILURE`, `TIMED_OUT`, `CANCELLED`, `ACTION_REQUIRED`, `STALE`, `STARTUP_FAILURE`, `ERROR`.
   - **Permitted `SKIPPED` / `NEUTRAL`**: Allowed only when `.github/workflows/*.yml` `paths` / `paths-ignore` / `if:` rules confirm the workflow was intentionally skipped for untouched paths. Any unconditional `SKIPPED` or zero check runs (`ZERO_CI_RUNS`) when PR-triggered workflows exist blocks merge.
   - **Mid-review SHA drift**: If a force-push or rebase updates `headRefOid != expected_head_sha`, revoke prior approval automatically, re-scan the new commit diff, re-run local checks, and await fresh CI on the new SHA.
4. For external forks awaiting first-time contributor CI approval (`action_required`), do not treat unrun checks as green; verify diff safety first, then either request maintainer workflow approval (`gh run rerun` / UI Approve) or escalate via Grill.

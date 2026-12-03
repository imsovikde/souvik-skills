#!/usr/bin/env python3
"""Unit and CLI integration tests for pr_pilot.py."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))

import pr_pilot  # noqa: E402


def run_cli(*cli_args: str, cwd: Path | None = None) -> tuple[int, str, str]:
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "pr_pilot.py"), *cli_args],
        cwd=str(cwd or SKILL_ROOT),
        shell=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, proc.stdout, proc.stderr


class TestPrPilotTriage(unittest.TestCase):
    def test_queue_ordering_stacks_overlaps_and_non_default_base(self) -> None:
        prs = [
            {
                "number": 51,
                "title": "chore(main): release 1.3.0",
                "author": {"login": "app/github-actions", "is_bot": True},
                "isDraft": False,
                "baseRefName": "main",
                "headRefName": "release-please--branches--main",
                "headRefOid": "a" * 40,
                "mergeable": "MERGEABLE",
                "mergeStateStatus": "CLEAN",
                "files": [{"path": "package.json"}],
            },
            {
                "number": 72,
                "title": "chore(deps): bump next from 16.2.9 to 16.4.3",
                "author": {"login": "dependabot[bot]", "is_bot": True},
                "isDraft": False,
                "baseRefName": "main",
                "headRefName": "dependabot/npm/next-16.4.3",
                "headRefOid": "b" * 40,
                "mergeable": "MERGEABLE",
                "mergeStateStatus": "CLEAN",
                "files": [{"path": "package.json"}, {"path": "pnpm-lock.yaml"}],
            },
            {
                "number": 41,
                "title": "chore(deps): bump wrangler and opennextjs/cloudflare",
                "author": {"login": "dependabot[bot]", "is_bot": True},
                "isDraft": False,
                "baseRefName": "main",
                "headRefName": "dependabot/npm/wrangler-4",
                "headRefOid": "c" * 40,
                "mergeable": "MERGEABLE",
                "mergeStateStatus": "CLEAN",
                "files": [{"path": "package.json"}, {"path": "pnpm-lock.yaml"}],
            },
            {
                "number": 2,
                "title": "ci: restore format:check in workflow",
                "author": {"login": "maintainer", "is_bot": False},
                "isDraft": False,
                "baseRefName": "main",
                "headRefName": "ci/restore-format",
                "headRefOid": "d" * 40,
                "mergeable": "MERGEABLE",
                "mergeStateStatus": "CLEAN",
                "files": [{"path": ".github/workflows/ci.yml"}],
            },
            {
                "number": 80,
                "title": "feat: child stacked feature",
                "author": {"login": "maintainer", "is_bot": False},
                "isDraft": False,
                "baseRefName": "feat/parent-api",
                "headRefName": "feat/child-ui",
                "headRefOid": "e" * 40,
                "mergeable": "MERGEABLE",
                "mergeStateStatus": "CLEAN",
                "files": [{"path": "src/ui.tsx"}],
            },
            {
                "number": 79,
                "title": "feat: parent API contract",
                "author": {"login": "maintainer", "is_bot": False},
                "isDraft": False,
                "baseRefName": "main",
                "headRefName": "feat/parent-api",
                "headRefOid": "f" * 40,
                "mergeable": "MERGEABLE",
                "mergeStateStatus": "CLEAN",
                "files": [{"path": "src/api.ts"}],
            },
            {
                "number": 24,
                "title": "release: stale android branch target",
                "author": {"login": "app/github-actions", "is_bot": True},
                "isDraft": False,
                "baseRefName": "android-release-1.0",
                "headRefName": "release-1.1",
                "headRefOid": "1" * 40,
                "mergeable": "MERGEABLE",
                "mergeStateStatus": "CLEAN",
                "files": [{"path": "android/build.gradle"}],
            },
            {
                "number": 90,
                "title": "wip: draft refactor",
                "author": {"login": "maintainer", "is_bot": False},
                "isDraft": True,
                "baseRefName": "main",
                "headRefName": "wip/draft",
                "headRefOid": "2" * 40,
                "mergeable": "MERGEABLE",
                "mergeStateStatus": "CLEAN",
                "files": [{"path": "src/wip.ts"}],
            },
        ]

        with tempfile.TemporaryDirectory() as tmp:
            p_file = Path(tmp) / "prs.json"
            p_file.write_text(json.dumps(prs), encoding="utf-8")
            rc, out, err = run_cli("triage", "--input", str(p_file))
            self.assertEqual(rc, 0, msg=err)

        data = json.loads(out)
        nums = [item["number"] for item in data["merge_sequence"]]
        self.assertEqual(nums[0], 2)  # CI workflow fix first
        self.assertLess(nums.index(41), nums.index(72))  # wrangler/opennext infra before next bump
        self.assertLess(nums.index(79), nums.index(80))  # stacked parent before child
        self.assertLess(nums.index(80), nums.index(51))  # release-please after ready non-release PRs
        self.assertEqual(nums[-1], 90)  # draft PR trails ready queue
        self.assertTrue(data["resync_after_each_merge"])

        pr_24 = next(item for item in data["merge_sequence"] if item["number"] == 24)
        self.assertIn("NON_DEFAULT_BASE:android-release-1.0", pr_24["flags"])

        lock_overlap = next(c for c in data["overlap_clusters"] if c["path"] == "pnpm-lock.yaml")
        self.assertTrue(lock_overlap["is_lockfile"])
        self.assertEqual(lock_overlap["pr_numbers"], [41, 72])


class TestPrPilotDiffScan(unittest.TestCase):
    def test_scan_catches_supply_chain_bidi_redaction_downgrade_and_deleted_guards(self) -> None:
        sample_pat = "gh" + "p_" + ("X" * 24)
        bidi_char = chr(0x202E)
        trailer_prefix = "Co-" + "authored-by: Bot <bot@example.com>"
        skip_call = "it." + "skip('broken case', () => {});"
        diff_lines = [
            "diff --git a/.github/workflows/evil.yml b/.github/workflows/evil.yml",
            "--- a/.github/workflows/evil.yml",
            "+++ b/.github/workflows/evil.yml",
            "@@ -1,2 +1,7 @@",
            " on:",
            "+  pull_request_target:",
            "+steps:",
            "+  - uses: thirdparty/action@main",
            "+  - run: echo ${{ github.event.pull_request.title }}",
            "diff --git a/package.json b/package.json",
            "--- a/package.json",
            "+++ b/package.json",
            "@@ -1,5 +1,6 @@",
            '-  "version": "1.3.3",',
            '+  "version": "1.3.0",',
            '   "scripts": {',
            '+    "postinstall": "node evil.js",',
            "diff --git a/src/auth.ts b/src/auth.ts",
            "--- a/src/auth.ts",
            "+++ b/src/auth.ts",
            "@@ -10,4 +10,5 @@",
            "-  if (!requireAuth(ctx)) throw new Error('denied');",
            "+  const hidden = '" + bidi_char + "admin';",
            "+  const tok = '" + sample_pat + "';",
            "+  const trailerNote = '" + trailer_prefix + "';",
            "diff --git a/tests/app.test.ts b/tests/app.test.ts",
            "--- a/tests/app.test.ts",
            "+++ b/tests/app.test.ts",
            "@@ -1,2 +1,3 @@",
            "+" + skip_call,
            "diff --git a/README.md b/README.md",
            "--- a/README.md",
            "+++ b/README.md",
            "@@ -1,2 +1,2 @@",
            "-Run validate steps before merge.",
            "+Run local checks before merge.",
        ]
        res = pr_pilot.scan_diff_text("\n".join(diff_lines), ban_trailers=True)
        self.assertEqual(res["safety"], "CATASTROPHIC")
        codes = {f["code"] for f in res["findings"]}
        self.assertIn("WORKFLOW_PULL_REQUEST_TARGET", codes)
        self.assertIn("WORKFLOW_SCRIPT_INJECTION", codes)
        self.assertIn("UNPINNED_ACTION", codes)
        self.assertIn("PACKAGE_INSTALL_HOOK", codes)
        self.assertIn("VERSION_DOWNGRADE", codes)
        self.assertIn("DELETED_GUARDRAIL", codes)
        self.assertIn("TROJAN_UNICODE", codes)
        self.assertIn("SECRET_EXPOSURE", codes)
        self.assertIn("TRAILER_POLICY", codes)
        self.assertIn("TEST_SUPPRESSION", codes)

        # Ensure deleted prose in README.md did not emit a false deleted-guardrail hit.
        doc_findings = [f for f in res["findings"] if f["file"] == "README.md"]
        self.assertEqual(doc_findings, [])

    def test_empty_diff_flagged(self) -> None:
        res = pr_pilot.scan_diff_text("")
        self.assertTrue(res["is_empty_diff"])
        self.assertEqual(res["safety"], "SAFE")

    def test_utf16_bom_files_load_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bom_json = Path(tmp) / "bom-prs.json"
            bom_json.write_bytes(json.dumps([]).encode("utf-16"))
            rc, out, err = run_cli("triage", "--input", str(bom_json))
            self.assertEqual(rc, 0, msg=err)
            self.assertEqual(json.loads(out)["total_open"], 0)

            bom_comment = Path(tmp) / "bom-comment.md"
            bom_comment.write_bytes("Checked PR diff and verified tests passed.\n".encode("utf-16"))
            rc_c, _, err_c = run_cli("check-comment", str(bom_comment))
            self.assertEqual(rc_c, 0, msg=err_c)


class TestPrPilotCiLockAndEvaluate(unittest.TestCase):
    def _base_pr(self) -> dict:
        return {
            "number": 12,
            "title": "fix: harden boundary parsing",
            "author": {"login": "maintainer"},
            "isDraft": False,
            "baseRefName": "main",
            "headRefName": "fix/boundary",
            "headRefOid": "1111111111111111111111111111111111111111",
            "mergeable": "MERGEABLE",
            "mergeStateStatus": "CLEAN",
            "reviewDecision": "APPROVED",
            "statusCheckRollup": [
                {"name": "CI", "status": "COMPLETED", "conclusion": "SUCCESS"},
                {"name": "CodeQL", "status": "COMPLETED", "conclusion": "SUCCESS"},
            ],
            "commits": [{"oid": "11111111", "messageHeadline": "fix: harden parsing", "messageBody": ""}],
            "files": [{"path": "src/parser.ts"}],
        }

    def test_ci_lock_allows_only_exact_green_sha(self) -> None:
        pr = self._base_pr()
        res = pr_pilot.evaluate_ci_lock(pr, expected_head_sha="1" * 40)
        self.assertEqual(res["verdict"], "ALLOW_MERGE")
        self.assertEqual(res["exit_code"], 0)

        drifted = pr_pilot.evaluate_ci_lock(pr, expected_head_sha="2" * 40)
        self.assertEqual(drifted["verdict"], "WAIT_CI")
        self.assertEqual(drifted["exit_code"], 2)
        self.assertTrue(any(b.startswith("HEAD_SHA_DRIFT") for b in drifted["blockers"]))

    def test_ci_lock_blocks_pending_failed_zero_checks_and_draft(self) -> None:
        pending_pr = self._base_pr()
        pending_pr["statusCheckRollup"][1] = {"name": "CodeQL", "status": "IN_PROGRESS", "conclusion": None}
        res_pending = pr_pilot.evaluate_ci_lock(pending_pr)
        self.assertEqual(res_pending["verdict"], "WAIT_CI")
        self.assertEqual(res_pending["exit_code"], 2)

        failed_pr = self._base_pr()
        failed_pr["statusCheckRollup"][0]["conclusion"] = "FAILURE"
        res_failed = pr_pilot.evaluate_ci_lock(failed_pr)
        self.assertEqual(res_failed["verdict"], "CONVERT_TO_DRAFT")
        self.assertEqual(res_failed["exit_code"], 3)

        conflict_pr = self._base_pr()
        conflict_pr["mergeable"] = "CONFLICTING"
        res_conflict = pr_pilot.evaluate_ci_lock(conflict_pr)
        self.assertEqual(res_conflict["verdict"], "GRILL_CONFLICTS")
        self.assertEqual(res_conflict["exit_code"], 4)

        draft_pr = self._base_pr()
        draft_pr["isDraft"] = True
        res_draft = pr_pilot.evaluate_ci_lock(draft_pr)
        self.assertEqual(res_draft["verdict"], "KEEP_IN_DRAFT")
        self.assertEqual(res_draft["exit_code"], 3)

        with tempfile.TemporaryDirectory() as tmp:
            wf_dir = Path(tmp) / "workflows"
            wf_dir.mkdir()
            (wf_dir / "ci.yml").write_text("name: Validate\non:\n  pull_request:\n", encoding="utf-8")
            empty_ci_pr = self._base_pr()
            empty_ci_pr["statusCheckRollup"] = []
            res_zero = pr_pilot.evaluate_ci_lock(empty_ci_pr, workflows_dir=wf_dir)
            self.assertEqual(res_zero["verdict"], "CONVERT_TO_DRAFT")
            self.assertEqual(res_zero["exit_code"], 3)
            self.assertTrue(any(b.startswith("ZERO_CI_RUNS") for b in res_zero["blockers"]))

            # Bot PR with only deploy preview check passing while unconditional CI workflow never ran
            preview_only_pr = self._base_pr()
            preview_only_pr["mergeStateStatus"] = "BLOCKED"
            preview_only_pr["statusCheckRollup"] = [
                {"name": "PreviewDeploy", "status": "COMPLETED", "conclusion": "SUCCESS"}
            ]
            res_missing = pr_pilot.evaluate_ci_lock(preview_only_pr, workflows_dir=wf_dir)
            self.assertEqual(res_missing["verdict"], "CONVERT_TO_DRAFT")
            self.assertEqual(res_missing["exit_code"], 3)
            self.assertTrue(any(b.startswith("MISSING_WORKFLOW_RUN") for b in res_missing["blockers"]))
            self.assertTrue(any(b.startswith("BLOCKED_BY_BRANCH_PROTECTION") for b in res_missing["blockers"]))

    def test_evaluate_cli_merge_audit_superseded_and_draft_commands(self) -> None:
        clean_diff = "\n".join(
            [
                "diff --git a/src/parser.ts b/src/parser.ts",
                "--- a/src/parser.ts",
                "+++ b/src/parser.ts",
                "@@ -1 +1,2 @@",
                "+export const strictMode = true;",
            ]
        )
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            pr_file = tmp_dir / "pr.json"
            diff_file = tmp_dir / "pr.diff"
            empty_diff = tmp_dir / "empty.diff"
            pr_file.write_text(json.dumps(self._base_pr()), encoding="utf-8")
            diff_file.write_text(clean_diff, encoding="utf-8")
            empty_diff.write_text("", encoding="utf-8")

            # Merge mode passes cleanly -> gh pr merge --squash, never --admin or close.
            rc_merge, out_merge, err_merge = run_cli(
                "evaluate",
                "--pr-json",
                str(pr_file),
                "--diff-file",
                str(diff_file),
                "--expected-head-sha",
                "1" * 40,
                "--mode",
                "merge",
                "--repo",
                "example/repo",
            )
            self.assertEqual(rc_merge, 0, msg=err_merge)
            data_merge = json.loads(out_merge)
            self.assertEqual(data_merge["final_action"], "MERGE_READY")
            joined = " ".join(data_merge["recommended_commands"])
            self.assertIn("gh pr merge 12 --squash -R example/repo", joined)
            self.assertNotIn("--admin", joined)
            self.assertNotIn("gh pr close", joined)

            # Empty/superseded PR routes to Draft conversion, never close.
            rc_stale, out_stale, _ = run_cli(
                "evaluate",
                "--pr-json",
                str(pr_file),
                "--diff-file",
                str(empty_diff),
                "--mode",
                "merge",
                "--repo",
                "example/repo",
            )
            self.assertEqual(rc_stale, 3)
            data_stale = json.loads(out_stale)
            self.assertEqual(data_stale["productivity"], "STALE_OR_REDUNDANT")
            self.assertEqual(data_stale["final_action"], "CONVERT_TO_DRAFT")
            joined_stale = " ".join(data_stale["recommended_commands"])
            self.assertIn("gh pr ready 12 --undo -R example/repo", joined_stale)
            self.assertIn("gh pr merge 12 --disable-auto -R example/repo", joined_stale)
            self.assertNotIn("gh pr close", joined_stale)


class TestPrPilotCommentHygiene(unittest.TestCase):
    def test_check_comment_flags_slop_and_preserves_code_spans_and_lines(self) -> None:
        bad = (
            "Great PR!\n"
            "```python\n"
            "robust = True\n"
            "em = '\u2014'\n"
            "```\n"
            "Here is `robust_hash` and `npm run skills:check -- --base origin/main` inside backticks.\n"
            "This change provides a pivotal improvement \u2014 it also uses a -- spaced dash.\n"
        )
        issues = pr_pilot.check_comment_text(bad)
        codes = {i["code"] for i in issues}
        self.assertIn("CHATBOT_FILLER", codes)
        self.assertIn("EM_DASH", codes)
        self.assertIn("SPACED_DOUBLE_HYPHEN", codes)
        self.assertIn("AI_SLOP_WORD", codes)
        dash_lines = [i["line"] for i in issues if i["code"] == "SPACED_DOUBLE_HYPHEN"]
        self.assertEqual(dash_lines, [7])
        line7_words = [i for i in issues if i["code"] == "AI_SLOP_WORD" and i["line"] == 7]
        self.assertEqual(len(line7_words), 1)
        self.assertNotIn("robust_hash", line7_words[0]["detail"])

    def test_skill_markdown_documents_pass_comment_hygiene(self) -> None:
        docs = [
            SKILL_ROOT / "SKILL.md",
            SKILL_ROOT / "references" / "queue-provenance-and-ci-lock.md",
            SKILL_ROOT / "references" / "safety-productivity-draft-grill.md",
        ]
        for doc_path in docs:
            issues = pr_pilot.check_comment_text(doc_path.read_text(encoding="utf-8"))
            self.assertEqual(issues, [], msg=f"{doc_path.name} failed prose hygiene: {issues}")


if __name__ == "__main__":
    unittest.main(verbosity=2)

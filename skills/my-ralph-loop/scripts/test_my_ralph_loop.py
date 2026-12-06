#!/usr/bin/env python3
"""Unit and CLI integration tests for my_ralph_loop.py."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))

import my_ralph_loop  # noqa: E402


def run_cli(*cli_args: str, cwd: Path | None = None) -> tuple[int, str, str]:
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "my_ralph_loop.py"), *cli_args],
        cwd=str(cwd or SKILL_ROOT),
        shell=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, proc.stdout, proc.stderr


def init_git_repo(repo_dir: Path) -> None:
    env = {
        **os.environ,
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_SYSTEM": os.devnull,
        "GIT_AUTHOR_NAME": "Example Developer",
        "GIT_AUTHOR_EMAIL": "dev@example.com",
        "GIT_COMMITTER_NAME": "Example Developer",
        "GIT_COMMITTER_EMAIL": "dev@example.com",
    }
    subprocess.run(["git", "init"], cwd=str(repo_dir), env=env, check=True, capture_output=True)
    (repo_dir / "README.md").write_text("# Sample\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=str(repo_dir), env=env, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "--no-gpg-sign", "-m", "chore: initial commit"],
        cwd=str(repo_dir),
        env=env,
        check=True,
        capture_output=True,
    )


class TestMyRalphLoopInitAndConfig(unittest.TestCase):
    def test_init_scaffolding_branch_archive_and_safe_ralphrc_parsing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rc_file = root / ".ralphrc"
            rc_file.write_text(
                "\n".join(
                    [
                        "# Literal configuration only",
                        "MAX_ITERATIONS=12",
                        "CB_NO_PROGRESS_THRESHOLD=4",
                        "DANGEROUS=$(whoami)",
                        "MAX_CALLS_PER_HOUR=50;rm -rf /",
                        "DEFAULT_PROVIDER=codex",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            rc, out, err = run_cli("init", "--root", str(root), "--goal", "Build API", "--branch", "ralph/api-v1")
            self.assertEqual(rc, 0, msg=err)
            payload = json.loads(out)
            self.assertTrue(payload["ok"])
            self.assertIsNone(payload["archived_to"])
            self.assertGreaterEqual(len(payload["config_warnings"]), 2)

            cfg_saved = json.loads((root / ".ralph" / ".ralphrc").read_text(encoding="utf-8"))
            self.assertEqual(cfg_saved["max_iterations"], 12)
            self.assertEqual(cfg_saved["cb_no_progress_threshold"], 4)
            self.assertEqual(cfg_saved["default_provider"], "codex")
            self.assertEqual(cfg_saved["max_calls_per_hour"], 100)  # Rejected unsafe shell line

            # Switching branchName archives previous prd.json, fix_plan.md, and progress.txt.
            rc2, out2, err2 = run_cli("init", "--root", str(root), "--goal", "Build UI", "--branch", "ralph/ui-v2")
            self.assertEqual(rc2, 0, msg=err2)
            payload2 = json.loads(out2)
            self.assertIsNotNone(payload2["archived_to"])
            arch = Path(payload2["archived_to"])
            self.assertTrue((arch / "prd.json").exists())
            self.assertTrue((arch / "fix_plan.md").exists())
            self.assertTrue((arch / "progress.txt").exists())


class TestTaskGraphAndOptionalSections(unittest.TestCase):
    def test_next_complete_and_non_blocking_optional_sections(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli("init", "--root", str(root), "--goal", "Task test", "--branch", "ralph/tasks")

            fix_plan = root / ".ralph" / "fix_plan.md"
            fix_plan.write_text(
                "# Fix Plan\n\n"
                "## Required\n"
                "- [ ] US-001: Confirm primary context, Second Brain notes, and baseline checks\n\n"
                "## Optional\n"
                "- [ ] Stretch optimization that must not block completion\n",
                encoding="utf-8",
            )

            rc_next, out_next, _ = run_cli("next", "--root", str(root))
            self.assertEqual(rc_next, 0)
            nxt = json.loads(out_next)
            self.assertEqual(nxt["remaining_prd_stories"], 1)
            self.assertEqual(nxt["remaining_fix_plan_required"], 1)
            self.assertEqual(nxt["remaining_fix_plan_optional"], 1)

            rc_comp, out_comp, _ = run_cli(
                "complete",
                "--root",
                str(root),
                "--story-id",
                "US-001",
                "--evidence",
                "npm test exit 0",
                "--pattern",
                "Run validation before commit",
            )
            self.assertEqual(rc_comp, 0)
            comp = json.loads(out_comp)
            self.assertTrue(comp["updated_story"])
            self.assertTrue(comp["updated_checkbox"])
            self.assertIn("Run validation before commit", (root / ".ralph" / "progress.txt").read_text(encoding="utf-8"))

            rc_after, out_after, _ = run_cli("next", "--root", str(root))
            self.assertEqual(rc_after, 0)
            after = json.loads(out_after)
            self.assertEqual(after["remaining_prd_stories"], 0)
            self.assertEqual(after["remaining_fix_plan_required"], 0)
            self.assertEqual(after["remaining_fix_plan_optional"], 1)


class TestFingerprintHandoffAndBoundary(unittest.TestCase):
    def test_fingerprint_ignores_ralph_folder_and_checkpoint_rotates_ring(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_git_repo(root)
            run_cli("init", "--root", str(root), "--goal", "Verify rotation", "--branch", "ralph/rot")

            # Editing .ralph/ files only must NOT alter repo progress fingerprint.
            fp1 = json.loads(run_cli("fingerprint", "--root", str(root))[1])
            (root / ".ralph" / "notes.tmp").write_text("internal edit", encoding="utf-8")
            fp2 = json.loads(run_cli("fingerprint", "--root", str(root))[1])
            self.assertEqual(fp1["fingerprint"], fp2["fingerprint"])
            self.assertEqual(fp2["changed_files"], [])

            # Modifying real repo file changes fingerprint.
            (root / "app.py").write_text("print('ok')\n", encoding="utf-8")
            fp3 = json.loads(run_cli("fingerprint", "--root", str(root))[1])
            self.assertNotEqual(fp2["fingerprint"], fp3["fingerprint"])
            self.assertIn("app.py", fp3["changed_files"])

            # Unclean boundary blocks checkpoint.
            rc_abort, _, _ = run_cli("checkpoint", "--root", str(root), "--aborted")
            self.assertEqual(rc_abort, 2)
            rc_sub, _, _ = run_cli("checkpoint", "--root", str(root), "--running-subagents", "2")
            self.assertEqual(rc_sub, 2)

            # First clean rotation creates handoff.md; second rotation archives slot 01.md; stale third pauses goal.
            rc_cp1, out_cp1, err_cp1 = run_cli(
                "checkpoint",
                "--root",
                str(root),
                "--goal",
                "Verify rotation",
                "--done",
                "Added app.py",
                "--evidence",
                "python app.py",
            )
            self.assertEqual(rc_cp1, 0, msg=err_cp1)
            self.assertEqual(json.loads(out_cp1)["rotation"], 1)
            handoff_text = (root / ".ralph" / "handoff.md").read_text(encoding="utf-8")
            self.assertIn("## 3. Evidence to re-surface", handoff_text)
            self.assertIn("app.py", handoff_text)

            # Second checkpoint with unchanged repo increments stale to 1 (still rotates and archives slot 01).
            rc_cp2, _, _ = run_cli("checkpoint", "--root", str(root), "--goal", "Verify rotation")
            self.assertEqual(rc_cp2, 0)
            self.assertTrue((root / ".ralph" / "handoffs" / "01.md").exists())

            # Third consecutive unchanged fingerprint hits stale threshold (2) and pauses goal (exit 3).
            rc_cp3, out_cp3, _ = run_cli("checkpoint", "--root", str(root), "--goal", "Verify rotation")
            self.assertEqual(rc_cp3, 3)
            self.assertTrue(json.loads(out_cp3)["paused"])


class TestAnalyzeExitGateAndCircuitBreaker(unittest.TestCase):
    def test_dual_exit_gate_two_stage_errors_and_breaker_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_git_repo(root)
            run_cli("init", "--root", str(root), "--goal", "Dual exit test", "--branch", "ralph/exit")
            logs_dir = root / ".ralph" / "logs"
            logs_dir.mkdir(parents=True, exist_ok=True)

            # JSON output with "is_error": false must NOT count as error; EXIT_SIGNAL: false overrides STATUS: COMPLETE.
            log1 = logs_dir / "iter1.json"
            log1.write_text(
                json.dumps(
                    {
                        "type": "result",
                        "is_error": False,
                        "result": "Done step.\n---RALPH_STATUS---\nSTATUS: COMPLETE\nEXIT_SIGNAL: false\n---END_RALPH_STATUS---\n<promise>COMPLETE</promise>",
                    }
                ),
                encoding="utf-8",
            )
            rc_a1, out_a1, err_a1 = run_cli("analyze", "--root", str(root), "--output", str(log1), "--loop-number", "1")
            self.assertEqual(rc_a1, 0, msg=err_a1)
            a1 = json.loads(out_a1)["analysis"]
            self.assertEqual(a1["error_count"], 0)
            self.assertFalse(a1["signal_complete"])
            self.assertFalse(a1["dual_exit_complete"])
            self.assertEqual(a1["exit_decision"], "CONTINUE")

            # Repeated no-progress iterations (logs inside .ralph/logs/) trip 3-state breaker CLOSED -> HALF_OPEN -> OPEN.
            for loop_idx in (1, 2, 3):
                log_np = logs_dir / f"np_{loop_idx}.txt"
                log_np.write_text("Still checking.", encoding="utf-8")
                run_cli("analyze", "--root", str(root), "--output", str(log_np), "--loop-number", str(loop_idx))
                rc_br, out_br, _ = run_cli("breaker", "--root", str(root), "--eval")
                state = json.loads(out_br)["state"]
                if loop_idx == 2:
                    self.assertEqual(rc_br, 0)
                    self.assertEqual(state, "HALF_OPEN")
                elif loop_idx == 3:
                    self.assertEqual(rc_br, 1)
                    self.assertEqual(state, "OPEN")

            # Reset breaker, test repeated same-error threshold (5 loops) -> OPEN.
            rc_res, _, _ = run_cli("breaker", "--root", str(root), "--reset")
            self.assertEqual(rc_res, 0)
            for err_idx in range(1, 6):
                log_err = logs_dir / f"err_{err_idx}.txt"
                log_err.write_text(f"Error: connection refused at port 5432 on attempt {err_idx}\n", encoding="utf-8")
                rc_ae, out_ae, _ = run_cli("analyze", "--root", str(root), "--output", str(log_err), "--loop-number", str(err_idx))
                self.assertEqual(rc_ae, 0)
                self.assertEqual(json.loads(out_ae)["analysis"]["error_count"], 1)
                rc_be, out_be, _ = run_cli("breaker", "--root", str(root), "--eval")
                if err_idx == 5:
                    self.assertEqual(rc_be, 1)
                    self.assertEqual(json.loads(out_be)["state"], "OPEN")

            # Reset breaker, complete story, and pass real error-free EXIT_SIGNAL: true -> EXIT_COMPLETE.
            rc_res2, _, _ = run_cli("breaker", "--root", str(root), "--reset")
            self.assertEqual(rc_res2, 0)
            run_cli("complete", "--root", str(root), "--story-id", "US-001", "--evidence", "all tests ok")

            log_done = logs_dir / "done.txt"
            log_done.write_bytes(
                (
                    "All tasks verified.\n"
                    "---RALPH_STATUS---\n"
                    "STATUS: COMPLETE\n"
                    "EXIT_SIGNAL: true\n"
                    "---END_RALPH_STATUS---\n"
                ).encode("utf-16")
            )
            rc_final, out_final, err_final = run_cli("analyze", "--root", str(root), "--output", str(log_done), "--loop-number", "6")
            self.assertEqual(rc_final, 0, msg=err_final)
            final = json.loads(out_final)["analysis"]
            self.assertTrue(final["structural_complete"])
            self.assertTrue(final["signal_complete"])
            self.assertTrue(final["dual_exit_complete"])
            self.assertEqual(final["exit_decision"], "EXIT_COMPLETE")

            # Verify config subcommand inspects effective settings cleanly.
            rc_cfg, out_cfg, err_cfg = run_cli("config", "--root", str(root))
            self.assertEqual(rc_cfg, 0, msg=err_cfg)
            self.assertEqual(json.loads(out_cfg)["config"]["rotate_at_percent"], 40)


class TestRunnerAndProseHygiene(unittest.TestCase):
    def test_runner_generation_bash_and_powershell(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli("init", "--root", str(root), "--goal", "Runner test", "--branch", "ralph/run")
            rc_sh, out_sh, _ = run_cli("runner", "--root", str(root), "--provider", "codex", "--shell", "bash", "--max-iterations", "7")
            self.assertEqual(rc_sh, 0)
            sh_file = Path(json.loads(out_sh)["output_file"])
            self.assertTrue(sh_file.exists())
            sh_text = sh_file.read_text(encoding="utf-8")
            self.assertIn("codex exec", sh_text)
            self.assertIn("MAX_ITERATIONS=${1:-7}", sh_text)

            rc_ps, out_ps, _ = run_cli("runner", "--root", str(root), "--provider", "gemini", "--shell", "powershell", "--max-iterations", "5")
            self.assertEqual(rc_ps, 0)
            ps_file = Path(json.loads(out_ps)["output_file"])
            self.assertTrue(ps_file.exists())
            ps_text = ps_file.read_text(encoding="utf-8")
            self.assertIn("gemini -p", ps_text)

    def test_verify_prose_flags_ai_slop_and_skill_docs_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.md"
            bad.write_text("Great PR! This change is a pivotal improvement \u2014 and uses a -- dash.\n", encoding="utf-8")
            rc_bad, out_bad, _ = run_cli("verify-prose", str(bad), "--json")
            self.assertEqual(rc_bad, 1)
            codes = {item["code"] for item in json.loads(out_bad)["issues"]}
            self.assertIn("CHATBOT_FILLER", codes)
            self.assertIn("AI_SLOP_WORD", codes)
            self.assertIn("EM_EN_DASH", codes)
            self.assertIn("SPACED_DOUBLE_HYPHEN", codes)

        for md_path in [
            SKILL_ROOT / "SKILL.md",
            SKILL_ROOT / "references" / "second-brain-and-intent-deduction.md",
            SKILL_ROOT / "references" / "loop-architecture-and-handoffs.md",
            SKILL_ROOT / "references" / "backpressure-and-circuit-breakers.md",
        ]:
            rc_doc, out_doc, err_doc = run_cli("verify-prose", str(md_path))
            self.assertEqual(rc_doc, 0, msg=f"{md_path.name} failed prose hygiene: {out_doc}\n{err_doc}")


if __name__ == "__main__":
    unittest.main(verbosity=2)

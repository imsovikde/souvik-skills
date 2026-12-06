#!/usr/bin/env python3
"""My Ralph Loop deterministic state engine, context rotator, circuit breaker, and prose verifier.

Pure Python 3.12+ standard library CLI for cross-platform autonomous development loops.
Synthesizes smart-zone rotation, 7-section handoff ring archives, dual-condition exit gates,
3-state circuit breakers, safe literal .ralphrc parsing, and prose hygiene checks.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any


SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TEMPLATE_PATH = SKILL_ROOT / "assets" / "ralphrc.template.json"
DEFAULT_OPTIONAL_SECTIONS = ["Optional", "Future", "Future Enhancements", "Nice to Have"]
HANDOFF_ARCHIVE_MAX = 20

# Assemble leak-detector regexes from fragments so static scanners do not self-trigger.
TOKEN_FORMAT_DETECTORS: list[tuple[str, re.Pattern[str]]] = [
    ("PAT-01 provider token format", re.compile("gh" + r"[pousr]_[A-Za-z0-9_]{20,}")),
    ("PAT-02 scoped token format", re.compile("github" + r"_pat_[A-Za-z0-9_]{22,}")),
    ("PAT-03 registry token format", re.compile("npm" + r"_[A-Za-z0-9]{20,}")),
    ("PAT-04 cloud key format", re.compile("AKI" + r"A[0-9A-Z]{16}")),
    ("PAT-05 api prefix format", re.compile("s" + r"k-[A-Za-z0-9]{24,}")),
    ("PAT-06 gcp prefix format", re.compile("AI" + r"za[0-9A-Za-z_-]{35}")),
    (
        "PAT-07 private key block",
        re.compile("-----" + r"BEGIN (?:RSA |OPENSSH |EC |DSA |ENCRYPTED )?PRIVATE KEY-----"),
    ),
]

LOCAL_PATH_LEAK_RE = re.compile(
    r"(?:[A-Za-z]:[/\\]Users[/\\](?!(?:example|user|<))[A-Za-z0-9._-]+|/(?:Users|home)/(?!(?:example|user|<|runner))[A-Za-z0-9._-]+)"
)

PROSE_BANNED_WORDS: set[str] = {
    "delve",
    "tapestry",
    "pivotal",
    "crucial",
    "vital",
    "underscore",
    "underscores",
    "underscoring",
    "showcase",
    "showcasing",
    "landscape",
    "vibrant",
    "seamless",
    "seamlessly",
    "robust",
    "comprehensive",
    "forensic",
    "leverage",
    "utilize",
    "testament",
    "indelible",
    "synergy",
    "harness",
    "holistic",
    "paradigm",
    "foster",
    "bolster",
    "embark",
    "catalyst",
    "nuanced",
    "relentless",
}

CHATBOT_FILLER_RE = re.compile(
    r"\b(?:great question|great pr|looks good to me|you're absolutely right|i hope this helps|let me know if|feel free to ask|certainly!|absolutely!)\b",
    re.IGNORECASE,
)

JSON_ERROR_META_RE = re.compile(r'"[^"]*error[^"]*"\s*:\s*(?:false|0|null|"")', re.IGNORECASE)
REAL_ERROR_RE = re.compile(
    r"(?:^Error:|^ERROR:|^error:|Traceback \(most recent call last\):|AssertionError:|FAILED\b|\]: error|Link: error|Error occurred|failed with error|Fatal|FATAL|\berror TS\d+|\berror\[E\d+\])",
    re.MULTILINE,
)
QUESTION_PATTERN_RE = re.compile(
    r"\b(?:should i|would you|do you want|which approach|which option|how should|what should|shall i|do you prefer|can you clarify|could you|what do you think|please confirm|need clarification|awaiting .*input|waiting .*response)\b",
    re.IGNORECASE,
)
TEST_CMD_RE = re.compile(
    r"\b(?:npm test|pytest|jest|vitest|cargo test|go test|bats|unittest|running tests)\b",
    re.IGNORECASE,
)
IMPL_VERB_RE = re.compile(
    r"\b(?:implementing|implemented|creating|created|writing|wrote|modifying|modified|edited|adding|added|refactored)\b",
    re.IGNORECASE,
)
SHELL_UNSAFE_RE = re.compile(r"(?:\$\(|`|\$\{|&&|\|\||;|\n|\r)")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_text_auto(file_path: Path) -> str:
    """Read UTF-8, UTF-8-BOM, or UTF-16 BOM text files safely."""
    raw = file_path.read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16", errors="replace")
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8", errors="replace")
    return raw.decode("utf-8", errors="replace")


def write_text_atomic(file_path: Path, text: str) -> None:
    file_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = file_path.with_name(f"{file_path.name}.tmp.{os.getpid()}")
    tmp_path.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")
    os.replace(tmp_path, file_path)


def read_json_safe(file_path: Path, default: Any) -> Any:
    if not file_path.exists():
        return default
    try:
        return json.loads(read_text_auto(file_path))
    except (OSError, json.JSONDecodeError):
        return default


def write_json_atomic(file_path: Path, data: Any) -> None:
    write_text_atomic(file_path, json.dumps(data, indent=2) + "\n")


def run_cmd(args: list[str], cwd: Path) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            args,
            cwd=str(cwd),
            shell=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        return proc.returncode, proc.stdout, proc.stderr
    except OSError as exc:
        return 127, "", str(exc)


def ralph_dir_for(root: Path, ralph_dir_name: str = ".ralph") -> Path:
    resolved_root = root.resolve()
    candidate = (resolved_root / ralph_dir_name).resolve()
    if resolved_root not in candidate.parents and candidate != resolved_root:
        raise ValueError(f"Refusing path outside root: {ralph_dir_name}")
    return candidate


def load_defaults() -> dict[str, Any]:
    defaults: dict[str, Any] = {
        "schema_version": 1,
        "max_iterations": 20,
        "max_calls_per_hour": 100,
        "max_tokens_per_hour": 0,
        "timeout_minutes": 15,
        "rotate_at_percent": 40,
        "rotate_at_tokens": 0,
        "min_turns_between_rotations": 3,
        "max_rotations": 20,
        "cb_no_progress_threshold": 3,
        "cb_same_error_threshold": 5,
        "cb_test_only_threshold": 3,
        "cb_permission_denial_threshold": 2,
        "cb_output_decline_threshold": 70,
        "cb_cooldown_minutes": 30,
        "cb_stale_rotations_threshold": 2,
        "optional_sections": list(DEFAULT_OPTIONAL_SECTIONS),
        "default_provider": "claude",
        "allow_self_reported_progress_outside_git": True,
    }
    if DEFAULT_TEMPLATE_PATH.exists():
        loaded = read_json_safe(DEFAULT_TEMPLATE_PATH, {})
        if isinstance(loaded, dict):
            defaults.update(loaded)
    return defaults


def parse_literal_ralphrc(rc_path: Path) -> dict[str, Any]:
    """Parse .ralphrc as literal KEY=VALUE data without executing shell syntax."""
    warnings: list[str] = []
    values: dict[str, Any] = {}
    if not rc_path.exists():
        return {"values": values, "warnings": warnings}

    raw_text = read_text_auto(rc_path)
    stripped = raw_text.strip()
    if stripped.startswith("{"):
        try:
            parsed = json.loads(stripped)
            if isinstance(parsed, dict):
                return {"values": parsed, "warnings": warnings}
        except json.JSONDecodeError as exc:
            warnings.append(f"Invalid JSON .ralphrc ignored: {exc}")
            return {"values": values, "warnings": warnings}

    known_ints = {
        "MAX_ITERATIONS": "max_iterations",
        "MAX_CALLS_PER_HOUR": "max_calls_per_hour",
        "MAX_TOKENS_PER_HOUR": "max_tokens_per_hour",
        "TIMEOUT_MINUTES": "timeout_minutes",
        "ROTATE_AT_PERCENT": "rotate_at_percent",
        "ROTATE_AT_TOKENS": "rotate_at_tokens",
        "MIN_TURNS_BETWEEN_ROTATIONS": "min_turns_between_rotations",
        "MAX_ROTATIONS": "max_rotations",
        "CB_NO_PROGRESS_THRESHOLD": "cb_no_progress_threshold",
        "CB_SAME_ERROR_THRESHOLD": "cb_same_error_threshold",
        "CB_TEST_ONLY_THRESHOLD": "cb_test_only_threshold",
        "CB_PERMISSION_DENIAL_THRESHOLD": "cb_permission_denial_threshold",
        "CB_COOLDOWN_MINUTES": "cb_cooldown_minutes",
        "CB_STALE_ROTATIONS_THRESHOLD": "cb_stale_rotations_threshold",
    }
    known_strings = {
        "DEFAULT_PROVIDER": "default_provider",
        "OPTIONAL_SECTIONS": "optional_sections",
    }

    for line_no, raw_line in enumerate(raw_text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            warnings.append(f"Line {line_no}: expected KEY=VALUE syntax, ignored")
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
            val = val[1:-1]
        if SHELL_UNSAFE_RE.search(val):
            warnings.append(f"Line {line_no}: rejected shell syntax in {key}; literal values only")
            continue
        if key in known_ints:
            if not re.fullmatch(r"\d+", val):
                warnings.append(f"Line {line_no}: {key} must be a non-negative integer")
                continue
            values[known_ints[key]] = int(val)
        elif key in known_strings:
            if key == "OPTIONAL_SECTIONS":
                values["optional_sections"] = [item.strip() for item in val.split(",") if item.strip()]
            else:
                values[known_strings[key]] = val
        else:
            warnings.append(f"Line {line_no}: unknown key {key} ignored")

    return {"values": values, "warnings": warnings}


def load_effective_config(root: Path) -> tuple[dict[str, Any], list[str]]:
    cfg = load_defaults()
    warnings: list[str] = []
    rdir = ralph_dir_for(root)
    for candidate in (root / ".ralphrc", rdir / ".ralphrc"):
        if candidate.exists():
            parsed = parse_literal_ralphrc(candidate)
            cfg.update(parsed["values"])
            warnings.extend(parsed["warnings"])
    return cfg, warnings


def append_event(rdir: Path, event_type: str, **payload: Any) -> None:
    events_path = rdir / "events.jsonl"
    record = {"t": utc_now_iso(), "event": event_type, **payload}
    events_path.parent.mkdir(parents=True, exist_ok=True)
    with events_path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record) + "\n")


def _slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return cleaned[:48] or "run"


def cmd_init(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    rdir = ralph_dir_for(root)
    rdir.mkdir(parents=True, exist_ok=True)
    (rdir / "handoffs").mkdir(parents=True, exist_ok=True)

    goal_text = args.goal.strip() or "Complete the active engineering goal with full verification."
    branch_name = args.branch.strip() or "ralph/active-loop"
    now_iso = utc_now_iso()

    # Archive previous run cleanly if branchName changed and progress exists.
    prd_path = rdir / "prd.json"
    fix_plan_path = rdir / "fix_plan.md"
    progress_path = rdir / "progress.txt"
    archived_to: str | None = None
    if prd_path.exists():
        old_prd = read_json_safe(prd_path, {})
        old_branch = str(old_prd.get("branchName") or "").strip()
        if old_branch and old_branch != branch_name:
            stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            folder_slug = _slugify(old_branch.removeprefix("ralph/"))
            arch_dir = rdir / "archive" / f"{stamp}-{folder_slug}"
            suffix = 1
            while arch_dir.exists():
                suffix += 1
                arch_dir = rdir / "archive" / f"{stamp}-{folder_slug}-{suffix}"
            arch_dir.mkdir(parents=True, exist_ok=True)
            for src in (prd_path, fix_plan_path, progress_path, rdir / "handoff.md"):
                if src.exists():
                    shutil.copy2(src, arch_dir / src.name)
            archived_to = str(arch_dir)

    cfg, rc_warnings = load_effective_config(root)
    if args.provider:
        cfg["default_provider"] = args.provider
    if args.max_iterations is not None:
        cfg["max_iterations"] = args.max_iterations

    write_json_atomic(rdir / ".ralphrc", cfg)

    if archived_to or not prd_path.exists():
        prd_data = {
            "project": root.name,
            "branchName": branch_name,
            "description": goal_text,
            "userStories": [
                {
                    "id": "US-001",
                    "title": "Confirm primary context, Second Brain notes, and baseline checks",
                    "description": "Gather workspace invariants, Second Brain context, and baseline command status before implementation.",
                    "acceptanceCriteria": [
                        "Second Brain recall or local .ralph/memories.md reviewed",
                        "Baseline build and test status captured",
                    ],
                    "priority": 1,
                    "passes": False,
                    "notes": "",
                }
            ],
        }
        write_json_atomic(prd_path, prd_data)

    if archived_to or not fix_plan_path.exists():
        fix_plan_text = (
            "# Fix Plan\n\n"
            "## High Priority\n"
            "- [ ] US-001: Confirm primary context, Second Brain notes, and baseline checks\n\n"
            "## Optional\n"
            "- [ ] Nice-to-have enhancements (non-blocking)\n"
        )
        write_text_atomic(fix_plan_path, fix_plan_text)

    if archived_to or not progress_path.exists():
        progress_text = (
            "# Progress Log\n\n"
            "## Codebase Patterns\n"
            "- Keep changes minimal, verified, and free of placeholders.\n\n"
            f"Started: {now_iso}\n"
            "---\n"
        )
        write_text_atomic(progress_path, progress_text)

    prompt_path = rdir / "PROMPT.md"
    if archived_to or not prompt_path.exists():
        prompt_text = (
            "# Active Goal Contract\n\n"
            f"**Objective:** {goal_text}\n\n"
            "## Iteration Rules\n"
            "1. Read `.ralph/memories.md` and connected Second Brain entries before acting.\n"
            "2. Pick one incomplete story from `.ralph/prd.json` / `.ralph/fix_plan.md` per loop.\n"
            "3. Run actual verification checks before marking any story `passes: true`.\n"
            "4. Emit `---RALPH_STATUS---` with `EXIT_SIGNAL: true` only when all required work is verified.\n"
        )
        write_text_atomic(prompt_path, prompt_text)

    agent_md_path = rdir / "AGENT.md"
    if not agent_md_path.exists():
        write_text_atomic(
            agent_md_path,
            "# Agent Verification Commands\n\n"
            "Record exact build, typecheck, lint, and test commands for this workspace.\n",
        )

    memories_path = rdir / "memories.md"
    if not memories_path.exists():
        write_text_atomic(
            memories_path,
            "# Local Memory Ledger\n\n"
            "Fallback and mirror store when external Second Brain MCP tools are unavailable.\n",
        )

    goal_path = rdir / "goal.json"
    if archived_to or not goal_path.exists():
        write_json_atomic(
            goal_path,
            {
                "version": 1,
                "condition": goal_text,
                "branch": branch_name,
                "state": "active",
                "rotations": 0,
                "stale": 0,
                "progress": None,
                "created_at": now_iso,
                "updated_at": now_iso,
            },
        )

    cb_state_path = rdir / ".circuit_breaker_state"
    if archived_to or not cb_state_path.exists():
        write_json_atomic(
            cb_state_path,
            {
                "state": "CLOSED",
                "last_change": now_iso,
                "consecutive_no_progress": 0,
                "consecutive_same_error": 0,
                "consecutive_test_only": 0,
                "consecutive_permission_denials": 0,
                "last_error_signature": "",
                "last_progress_loop": 0,
                "total_opens": 0,
                "reason": "Initialized",
                "current_loop": 0,
            },
        )

    cb_hist_path = rdir / ".circuit_breaker_history"
    if archived_to or not cb_hist_path.exists():
        write_json_atomic(cb_hist_path, [])

    exit_signals_path = rdir / ".exit_signals"
    if archived_to or not exit_signals_path.exists():
        write_json_atomic(
            exit_signals_path,
            {"test_only_loops": [], "done_signals": [], "completion_indicators": []},
        )

    append_event(rdir, "initialized", branch=branch_name, archived_to=archived_to)
    print(
        json.dumps(
            {
                "ok": True,
                "ralph_dir": str(rdir),
                "branch": branch_name,
                "archived_to": archived_to,
                "config_warnings": rc_warnings,
            },
            indent=2,
        )
    )
    return 0


def parse_fix_plan_tasks(fix_plan_path: Path, optional_sections: list[str]) -> dict[str, Any]:
    """Count required vs optional unchecked tasks using OPTIONAL_SECTIONS heading scope."""
    if not fix_plan_path.exists():
        return {"required_unchecked": [], "optional_unchecked": [], "checked": []}

    opt_set = {s.strip().lower() for s in optional_sections if s.strip()}
    required_unchecked: list[str] = []
    optional_unchecked: list[str] = []
    checked: list[str] = []

    optional_active = False
    optional_level = 99

    for raw_line in read_text_auto(fix_plan_path).splitlines():
        heading_match = re.match(r"^\s*(#+)\s+(.+?)\s*$", raw_line)
        if heading_match:
            level = len(heading_match.group(1))
            title = heading_match.group(2).strip().lower()
            if optional_active and level <= optional_level:
                optional_active = False
                optional_level = 99
            if title in opt_set:
                optional_active = True
                optional_level = level
            continue

        unchecked_match = re.match(r"^\s*[-*]\s+\[ \]\s+(.+?)\s*$", raw_line)
        if unchecked_match:
            item = unchecked_match.group(1).strip()
            if optional_active:
                optional_unchecked.append(item)
            else:
                required_unchecked.append(item)
            continue

        checked_match = re.match(r"^\s*[-*]\s+\[[xX]\]\s+(.+?)\s*$", raw_line)
        if checked_match:
            checked.append(checked_match.group(1).strip())

    return {
        "required_unchecked": required_unchecked,
        "optional_unchecked": optional_unchecked,
        "checked": checked,
    }


def cmd_next(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    rdir = ralph_dir_for(root)
    cfg, _ = load_effective_config(root)
    opt_sections = cfg.get("optional_sections", DEFAULT_OPTIONAL_SECTIONS)

    prd_data = read_json_safe(rdir / "prd.json", {})
    stories = prd_data.get("userStories") if isinstance(prd_data, dict) else []
    if not isinstance(stories, list):
        stories = []

    pending_stories = sorted(
        [s for s in stories if isinstance(s, dict) and not bool(s.get("passes", False))],
        key=lambda item: int(item.get("priority", 9999)),
    )
    fix_plan_stats = parse_fix_plan_tasks(rdir / "fix_plan.md", opt_sections)

    result = {
        "next_story": pending_stories[0] if pending_stories else None,
        "remaining_prd_stories": len(pending_stories),
        "total_prd_stories": len(stories),
        "remaining_fix_plan_required": len(fix_plan_stats["required_unchecked"]),
        "remaining_fix_plan_optional": len(fix_plan_stats["optional_unchecked"]),
        "next_fix_plan_item": (
            fix_plan_stats["required_unchecked"][0] if fix_plan_stats["required_unchecked"] else None
        ),
    }
    print(json.dumps(result, indent=2))
    return 0


def cmd_complete(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    rdir = ralph_dir_for(root)
    prd_path = rdir / "prd.json"
    fix_plan_path = rdir / "fix_plan.md"
    progress_path = rdir / "progress.txt"

    updated_story = False
    if prd_path.exists() and args.story_id:
        prd_data = read_json_safe(prd_path, {})
        for story in prd_data.get("userStories", []):
            if isinstance(story, dict) and story.get("id") == args.story_id:
                story["passes"] = True
                if args.evidence:
                    story["notes"] = args.evidence.strip()
                updated_story = True
        if updated_story:
            write_json_atomic(prd_path, prd_data)

    updated_checkbox = False
    target_token = (args.story_id or args.task or "").strip()
    if fix_plan_path.exists() and target_token:
        lines = read_text_auto(fix_plan_path).splitlines()
        new_lines: list[str] = []
        for line in lines:
            if not updated_checkbox and re.match(r"^\s*[-*]\s+\[ \]\s+", line) and target_token in line:
                new_lines.append(line.replace("[ ]", "[x]", 1))
                updated_checkbox = True
            else:
                new_lines.append(line)
        if updated_checkbox:
            write_text_atomic(fix_plan_path, "\n".join(new_lines) + "\n")

    if args.pattern and progress_path.exists():
        ptext = read_text_auto(progress_path)
        marker = "## Codebase Patterns\n"
        pattern_line = f"- {args.pattern.strip()}\n"
        if marker in ptext and pattern_line not in ptext:
            ptext = ptext.replace(marker, marker + pattern_line, 1)
            write_text_atomic(progress_path, ptext)

    progress_path.parent.mkdir(parents=True, exist_ok=True)
    with progress_path.open("a", encoding="utf-8", newline="\n") as handle:
        label = args.story_id or args.task or "task"
        handle.write(f"\n## {utc_now_iso()} - {label}\n")
        if args.evidence:
            handle.write(f"- Verified evidence: {args.evidence.strip()}\n")
        if args.pattern:
            handle.write(f"- Pattern recorded: {args.pattern.strip()}\n")
        handle.write("---\n")

    append_event(rdir, "task_completed", story_id=args.story_id, task=args.task, updated_story=updated_story)
    print(
        json.dumps(
            {
                "ok": True,
                "updated_story": updated_story,
                "updated_checkbox": updated_checkbox,
            },
            indent=2,
        )
    )
    return 0


def is_ralph_control_path(rel_path: str) -> bool:
    norm = rel_path.strip().strip('"').replace("\\", "/")
    return norm == ".ralph" or norm.startswith(".ralph/") or "/.ralph/" in norm or norm.endswith("/.ralph")


def compute_repo_fingerprint(root: Path) -> dict[str, Any]:
    """Compute SHA-256 fingerprint of HEAD + non-.ralph working-tree/staged changes."""
    rc_git, _, _ = run_cmd(["git", "-c", "core.fsmonitor=false", "rev-parse", "--is-inside-work-tree"], root)
    if rc_git != 0:
        return {"in_git": False, "head": "", "changed_files": [], "fingerprint": None}

    rc_head, head_out, _ = run_cmd(
        ["git", "-c", "core.fsmonitor=false", "rev-parse", "--verify", "--quiet", "HEAD"],
        root,
    )
    head_sha = head_out.strip() if rc_head == 0 else "(unborn-head)"

    _, staged_out, _ = run_cmd(
        ["git", "-c", "core.fsmonitor=false", "diff", "--cached", "--raw", "--no-ext-diff", "--no-textconv"],
        root,
    )
    _, status_out, _ = run_cmd(
        ["git", "-c", "core.fsmonitor=false", "status", "--porcelain=v1", "--untracked-files=all"],
        root,
    )

    filtered_status: list[str] = []
    changed_files: list[str] = []
    file_hashes: list[str] = []
    for raw_line in status_out.splitlines():
        if len(raw_line) < 4:
            continue
        rel_part = raw_line[3:].strip()
        if " -> " in rel_part:
            rel_part = rel_part.split(" -> ", 1)[1].strip()
        if is_ralph_control_path(rel_part):
            continue
        filtered_status.append(raw_line)
        changed_files.append(rel_part)
        target_file = (root / rel_part.strip('"')).resolve()
        if target_file.is_file():
            digest = hashlib.sha256(target_file.read_bytes()).hexdigest()
            file_hashes.append(f"{rel_part}:{digest}")
        else:
            file_hashes.append(f"{rel_part}:deleted-or-dir")

    filtered_staged = [
        line for line in staged_out.splitlines() if line.strip() and not any(is_ralph_control_path(tok) for tok in line.split())
    ]

    payload = "\n".join([head_sha, *filtered_staged, *filtered_status, *sorted(file_hashes)])
    fp = f"{head_sha[:12]}:{hashlib.sha256(payload.encode('utf-8')).hexdigest()[:16]}"
    return {
        "in_git": True,
        "head": head_sha,
        "changed_files": sorted(set(changed_files)),
        "fingerprint": fp,
    }


def cmd_fingerprint(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    print(json.dumps(compute_repo_fingerprint(root), indent=2))
    return 0


def cmd_checkpoint(args: argparse.Namespace) -> int:
    """Write 7-section handoff note at clean boundaries, rotate 20-slot archive, and check stale rotations."""
    root = Path(args.root).resolve()
    rdir = ralph_dir_for(root)
    cfg, _ = load_effective_config(root)

    if args.aborted:
        append_event(rdir, "rotation_skipped", reason="aborted")
        print(json.dumps({"rotated": False, "skip_reason": "aborted"}))
        return 2
    if args.running_subagents > 0:
        reason = f"subagents-running ({args.running_subagents})"
        append_event(rdir, "rotation_skipped", reason=reason)
        print(json.dumps({"rotated": False, "skip_reason": reason}))
        return 2

    goal_path = rdir / "goal.json"
    goal_data = read_json_safe(goal_path, {"version": 1, "condition": args.goal or "", "state": "active", "rotations": 0, "stale": 0})
    max_rot = int(cfg.get("max_rotations", 20))
    min_turns = int(cfg.get("min_turns_between_rotations", 3))
    cur_rotations = int(goal_data.get("rotations", 0))

    if max_rot > 0 and cur_rotations >= max_rot:
        reason = f"max-rotations ({max_rot})"
        append_event(rdir, "rotation_skipped", reason=reason)
        print(json.dumps({"rotated": False, "skip_reason": reason}))
        return 2
    if args.turns_since_rotation is not None and args.turns_since_rotation < min_turns:
        reason = f"min-turns ({args.turns_since_rotation} of {min_turns})"
        append_event(rdir, "rotation_skipped", reason=reason)
        print(json.dumps({"rotated": False, "skip_reason": reason}))
        return 2

    fp_info = compute_repo_fingerprint(root)
    new_fp = fp_info.get("fingerprint")
    prev_fp = goal_data.get("progress")
    stale_count = int(goal_data.get("stale", 0))
    if new_fp is not None and prev_fp is not None and new_fp == prev_fp:
        stale_count += 1
    else:
        stale_count = 0

    stale_limit = int(cfg.get("cb_stale_rotations_threshold", 2))
    if stale_count >= stale_limit:
        goal_data["state"] = "paused"
        goal_data["stale"] = stale_count
        goal_data["paused_for"] = "no progress across rotations"
        goal_data["updated_at"] = utc_now_iso()
        write_json_atomic(goal_path, goal_data)
        append_event(rdir, "goal_paused", reason="no progress across rotations", stale=stale_count)
        print(json.dumps({"rotated": False, "paused": True, "stale": stale_count, "reason": "no progress across rotations"}))
        return 3

    rc_st, st_out, st_err = run_cmd(["git", "-c", "core.fsmonitor=false", "status", "--porcelain=v1", "--branch"], root)
    git_section = st_out.strip() if rc_st == 0 else f"git status unavailable: {st_err.strip() or rc_st}"

    handoff_path = rdir / "handoff.md"
    handoff_dir = rdir / "handoffs"
    handoff_dir.mkdir(parents=True, exist_ok=True)
    next_num = cur_rotations + 1

    if handoff_path.exists():
        prev_text = read_text_auto(handoff_path)
        num_match = re.match(r"^<!--\s*ralph-handoff\s+(\d+)\s*-->", prev_text)
        prev_num = int(num_match.group(1)) if num_match else max(0, cur_rotations)
        slot_name = f"{prev_num % HANDOFF_ARCHIVE_MAX:02d}.md"
        write_text_atomic(handoff_dir / slot_name, prev_text)

    goal_verbatim = args.goal or goal_data.get("condition") or "(unspecified)"
    handoff_body = (
        f"<!-- ralph-handoff {next_num} -->\n"
        f"# Ralph Handoff\n\n"
        f"Created: {utc_now_iso()} | Rotation: {next_num}\n\n"
        f"## 1. Goal\n\n    {goal_verbatim}\n\n"
        f"## 2. Done so far\n\n{args.done or 'none'}\n\n"
        f"## 3. Evidence to re-surface\n\n{args.evidence or 'none'}\n\n"
        f"## 4. In flight\n\n{args.in_flight or 'none'}\n\n"
        f"## 5. Next steps\n\n{args.next_steps or 'none'}\n\n"
        f"## 6. Dead ends\n\n{args.dead_ends or 'none'}\n\n"
        f"## 7. Pointers\n\n{args.pointers or 'none'}\n\n"
        f"## Repository state\n\n```\n{git_section or '(clean)'}\n```\n"
    )
    write_text_atomic(handoff_path, handoff_body)

    goal_data["rotations"] = next_num
    goal_data["stale"] = stale_count
    goal_data["progress"] = new_fp
    goal_data["updated_at"] = utc_now_iso()
    write_json_atomic(goal_path, goal_data)
    append_event(rdir, "rotated", rotation=next_num, fingerprint=new_fp, stale=stale_count)

    print(
        json.dumps(
            {
                "rotated": True,
                "rotation": next_num,
                "handoff_file": str(handoff_path),
                "fingerprint": new_fp,
                "stale": stale_count,
            },
            indent=2,
        )
    )
    return 0


def _extract_ralph_status_fields(text: str) -> dict[str, str]:
    block_match = re.search(
        r"^[ \t]*(?:---RALPH_STATUS---|RALPH_STATUS:)\s*\n([\s\S]*?)(?:^[ \t]*---END_RALPH_STATUS---|\Z)",
        text,
        re.MULTILINE,
    )
    if not block_match:
        return {}
    fields: dict[str, str] = {}
    for line in block_match.group(1).splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        fields[k.strip().upper()] = v.strip()
    return fields


def _extract_text_from_agent_output(raw_text: str) -> tuple[str, str, int, list[str]]:
    """Return (output_format, text_body, permission_denial_count, denied_commands)."""
    stripped = raw_text.strip()
    if stripped.startswith(("{", "[")):
        try:
            parsed = json.loads(stripped)
            obj: dict[str, Any] = {}
            if isinstance(parsed, list):
                results = [item for item in parsed if isinstance(item, dict) and item.get("type") == "result"]
                obj = results[-1] if results else (parsed[-1] if parsed and isinstance(parsed[-1], dict) else {})
            elif isinstance(parsed, dict):
                obj = parsed
            text_body = str(obj.get("result") or obj.get("summary") or raw_text)
            denials = obj.get("permission_denials") if isinstance(obj.get("permission_denials"), list) else []
            denied_cmds = [str(d.get("tool_name") or d) if isinstance(d, dict) else str(d) for d in denials]
            return "json", text_body, len(denied_cmds), denied_cmds
        except json.JSONDecodeError:
            pass
    return "text", raw_text, 0, []


def _extract_two_stage_errors(text: str) -> tuple[int, str]:
    filtered_lines = [line for line in text.splitlines() if not JSON_ERROR_META_RE.search(line)]
    filtered_text = "\n".join(filtered_lines)
    matches = REAL_ERROR_RE.findall(filtered_text)
    if not matches:
        return 0, ""
    normalized_lines = sorted(
        {re.sub(r"\b\d+\b", "<N>", ln.strip()) for ln in filtered_lines if REAL_ERROR_RE.search(ln)}
    )
    sig = hashlib.sha256("\n".join(normalized_lines).encode("utf-8")).hexdigest()[:16]
    return len(matches), sig


def cmd_analyze(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    rdir = ralph_dir_for(root)
    cfg, _ = load_effective_config(root)
    output_path = Path(args.output)
    if not output_path.exists():
        print(json.dumps({"ok": False, "error": f"Output file not found: {output_path}"}))
        return 1

    raw_text = read_text_auto(output_path)
    output_format, body_text, perm_denials, denied_cmds = _extract_text_from_agent_output(raw_text)
    status_fields = _extract_ralph_status_fields(body_text)

    explicit_exit: bool | None = None
    if "EXIT_SIGNAL" in status_fields:
        explicit_exit = status_fields["EXIT_SIGNAL"].lower() == "true"

    status_val = status_fields.get("STATUS", "UNKNOWN").upper()
    if explicit_exit is None and status_val == "COMPLETE":
        explicit_exit = True

    promise_phrase = (args.completion_promise or "COMPLETE").strip()
    promise_match = False
    for pm in re.finditer(r"<promise>([\s\S]*?)</promise>", body_text):
        normalized_pm = re.sub(r"\s+", " ", pm.group(1)).strip()
        if normalized_pm == promise_phrase:
            promise_match = True
            break

    signal_complete = (explicit_exit is True) or (explicit_exit is not False and promise_match)

    fp_info = compute_repo_fingerprint(root)
    git_changed = len(fp_info.get("changed_files", []))
    head_sha = fp_info.get("head", "")
    start_sha_file = rdir / ".loop_start_sha"
    prev_start_sha = read_text_auto(start_sha_file).strip() if start_sha_file.exists() else ""
    head_moved = bool(fp_info["in_git"] and prev_start_sha and head_sha and prev_start_sha != head_sha)
    if fp_info["in_git"] and head_sha and not start_sha_file.exists():
        write_text_atomic(start_sha_file, head_sha + "\n")

    self_reported_files = 0
    if status_fields.get("FILES_MODIFIED", "").isdigit():
        self_reported_files = int(status_fields["FILES_MODIFIED"])
    self_reported_progress = status_fields.get("PROGRESS", "").lower() == "true"

    if fp_info["in_git"]:
        has_progress = git_changed > 0 or head_moved
        files_modified = git_changed
    else:
        allow_self = bool(cfg.get("allow_self_reported_progress_outside_git", True))
        has_progress = allow_self and (self_reported_files > 0 or self_reported_progress)
        files_modified = self_reported_files if allow_self else 0

    error_count, error_sig = _extract_two_stage_errors(body_text)
    asking_questions = bool(QUESTION_PATTERN_RE.search(body_text))
    is_test_only = bool(TEST_CMD_RE.search(body_text)) and not IMPL_VERB_RE.search(body_text) and not has_progress

    # Check structural backlog completion (requires at least one initialized task ledger).
    has_backlog = (rdir / "fix_plan.md").exists() or (rdir / "prd.json").exists()
    opt_sections = cfg.get("optional_sections", DEFAULT_OPTIONAL_SECTIONS)
    fix_stats = parse_fix_plan_tasks(rdir / "fix_plan.md", opt_sections)
    prd_data = read_json_safe(rdir / "prd.json", {})
    stories = prd_data.get("userStories") if isinstance(prd_data, dict) else []
    pending_stories = [s for s in (stories or []) if isinstance(s, dict) and not bool(s.get("passes", False))]
    structural_complete = has_backlog and len(fix_stats["required_unchecked"]) == 0 and len(pending_stories) == 0

    dual_exit_complete = bool(structural_complete and signal_complete and error_count == 0)

    if dual_exit_complete:
        exit_decision = "EXIT_COMPLETE"
    elif asking_questions and not has_progress:
        exit_decision = "ASKING_QUESTIONS"
    elif error_count > 5:
        exit_decision = "STUCK"
    else:
        exit_decision = "CONTINUE"

    analysis_record = {
        "loop_number": args.loop_number,
        "timestamp": utc_now_iso(),
        "output_format": output_format,
        "analysis": {
            "status": status_val,
            "explicit_exit_signal": explicit_exit,
            "promise_matched": promise_match,
            "signal_complete": signal_complete,
            "structural_complete": structural_complete,
            "remaining_required_tasks": len(fix_stats["required_unchecked"]),
            "remaining_prd_stories": len(pending_stories),
            "dual_exit_complete": dual_exit_complete,
            "exit_decision": exit_decision,
            "in_git": fp_info["in_git"],
            "has_progress": has_progress,
            "files_modified": files_modified,
            "error_count": error_count,
            "error_signature": error_sig,
            "is_test_only": is_test_only,
            "asking_questions": asking_questions,
            "has_permission_denials": perm_denials > 0,
            "permission_denial_count": perm_denials,
            "denied_commands": denied_cmds,
        },
    }
    write_json_atomic(rdir / ".response_analysis", analysis_record)

    exit_signals = read_json_safe(
        rdir / ".exit_signals",
        {"test_only_loops": [], "done_signals": [], "completion_indicators": []},
    )
    if is_test_only:
        exit_signals["test_only_loops"] = (exit_signals.get("test_only_loops", []) + [args.loop_number])[-5:]
    elif has_progress:
        exit_signals["test_only_loops"] = []
    if signal_complete:
        exit_signals["done_signals"] = (exit_signals.get("done_signals", []) + [args.loop_number])[-5:]
        if explicit_exit is True or promise_match:
            exit_signals["completion_indicators"] = (exit_signals.get("completion_indicators", []) + [args.loop_number])[-5:]
    write_json_atomic(rdir / ".exit_signals", exit_signals)

    print(json.dumps(analysis_record, indent=2))
    return 0


def _parse_iso_dt(raw: str) -> datetime | None:
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


def cmd_breaker(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    rdir = ralph_dir_for(root)
    cfg, _ = load_effective_config(root)
    state_path = rdir / ".circuit_breaker_state"
    hist_path = rdir / ".circuit_breaker_history"

    if args.reset:
        reset_data = {
            "state": "CLOSED",
            "last_change": utc_now_iso(),
            "consecutive_no_progress": 0,
            "consecutive_same_error": 0,
            "consecutive_test_only": 0,
            "consecutive_permission_denials": 0,
            "last_error_signature": "",
            "last_progress_loop": 0,
            "total_opens": 0,
            "reason": args.reason or "Manual reset",
            "current_loop": 0,
        }
        write_json_atomic(state_path, reset_data)
        print(json.dumps(reset_data, indent=2))
        return 0

    state_data = read_json_safe(
        state_path,
        {
            "state": "CLOSED",
            "last_change": utc_now_iso(),
            "consecutive_no_progress": 0,
            "consecutive_same_error": 0,
            "consecutive_test_only": 0,
            "consecutive_permission_denials": 0,
            "last_error_signature": "",
            "last_progress_loop": 0,
            "total_opens": 0,
            "reason": "",
            "current_loop": 0,
        },
    )
    history = read_json_safe(hist_path, [])
    if not isinstance(history, list):
        history = []

    # Check cooldown auto-recovery if currently OPEN.
    if state_data.get("state") == "OPEN":
        opened_dt = _parse_iso_dt(str(state_data.get("opened_at") or state_data.get("last_change") or ""))
        cooldown_mins = int(cfg.get("cb_cooldown_minutes", 30))
        if opened_dt is not None:
            elapsed = (datetime.now(timezone.utc) - opened_dt).total_seconds() / 60.0
            if elapsed >= cooldown_mins:
                old_state = state_data["state"]
                state_data["state"] = "HALF_OPEN"
                state_data["last_change"] = utc_now_iso()
                state_data["reason"] = f"Cooldown elapsed ({elapsed:.1f}m >= {cooldown_mins}m)"
                history.append(
                    {
                        "timestamp": state_data["last_change"],
                        "loop": state_data.get("current_loop", 0),
                        "from_state": old_state,
                        "to_state": "HALF_OPEN",
                        "reason": state_data["reason"],
                    }
                )
                write_json_atomic(state_path, state_data)
                write_json_atomic(hist_path, history)

    if args.status and not args.eval:
        print(json.dumps(state_data, indent=2))
        return 1 if state_data.get("state") == "OPEN" else 0

    if args.eval:
        analysis_file = read_json_safe(rdir / ".response_analysis", {})
        analysis = analysis_file.get("analysis", {}) if isinstance(analysis_file, dict) else {}
        loop_num = int(analysis_file.get("loop_number") or (int(state_data.get("current_loop", 0)) + 1))

        has_progress = bool(analysis.get("has_progress", False))
        signal_complete = bool(analysis.get("signal_complete", False))
        asking_q = bool(analysis.get("asking_questions", False))
        err_count = int(analysis.get("error_count", 0))
        err_sig = str(analysis.get("error_signature", ""))
        is_test_only = bool(analysis.get("is_test_only", False))
        has_perm = bool(analysis.get("has_permission_denials", False))

        no_prog = int(state_data.get("consecutive_no_progress", 0))
        same_err = int(state_data.get("consecutive_same_error", 0))
        test_only = int(state_data.get("consecutive_test_only", 0))
        perm_den = int(state_data.get("consecutive_permission_denials", 0))
        prev_sig = str(state_data.get("last_error_signature", ""))

        effective_progress = has_progress or signal_complete
        if effective_progress:
            no_prog = 0
            state_data["last_progress_loop"] = loop_num
        elif not asking_q:
            no_prog += 1

        if err_count > 0 and err_sig:
            same_err = (same_err + 1) if (prev_sig == err_sig) else 1
            state_data["last_error_signature"] = err_sig
        else:
            same_err = 0
            state_data["last_error_signature"] = ""

        test_only = (test_only + 1) if is_test_only else 0
        perm_den = (perm_den + 1) if has_perm else 0

        cur_state = str(state_data.get("state", "CLOSED"))
        new_state = cur_state
        reason = state_data.get("reason", "")

        t_no_prog = int(cfg.get("cb_no_progress_threshold", 3))
        t_same_err = int(cfg.get("cb_same_error_threshold", 5))
        t_test_only = int(cfg.get("cb_test_only_threshold", 3))
        t_perm = int(cfg.get("cb_permission_denial_threshold", 2))

        if perm_den >= t_perm:
            new_state = "OPEN"
            reason = f"Permission denied in {perm_den} consecutive loops"
        elif no_prog >= t_no_prog:
            new_state = "OPEN"
            reason = f"No progress detected in {no_prog} consecutive loops"
        elif same_err >= t_same_err:
            new_state = "OPEN"
            reason = f"Same error repeated in {same_err} consecutive loops"
        elif test_only >= t_test_only:
            new_state = "OPEN"
            reason = f"Test-only loop detected for {test_only} consecutive loops"
        elif cur_state == "CLOSED" and no_prog >= 2:
            new_state = "HALF_OPEN"
            reason = f"Monitoring: {no_prog} loops without progress"
        elif cur_state == "HALF_OPEN" and effective_progress:
            new_state = "CLOSED"
            reason = "Progress detected, circuit recovered"

        if new_state != cur_state:
            history.append(
                {
                    "timestamp": utc_now_iso(),
                    "loop": loop_num,
                    "from_state": cur_state,
                    "to_state": new_state,
                    "reason": reason,
                }
            )
            if new_state == "OPEN":
                state_data["total_opens"] = int(state_data.get("total_opens", 0)) + 1
                state_data["opened_at"] = utc_now_iso()

        state_data["state"] = new_state
        state_data["last_change"] = utc_now_iso()
        state_data["consecutive_no_progress"] = no_prog
        state_data["consecutive_same_error"] = same_err
        state_data["consecutive_test_only"] = test_only
        state_data["consecutive_permission_denials"] = perm_den
        state_data["reason"] = reason
        state_data["current_loop"] = loop_num

        write_json_atomic(state_path, state_data)
        write_json_atomic(hist_path, history)

    print(json.dumps(state_data, indent=2))
    return 1 if state_data.get("state") == "OPEN" else 0


PROVIDER_INVOCATIONS: dict[str, str] = {
    "claude": 'claude --permission-mode acceptEdits -p "$(cat .ralph/PROMPT.md)" --output-format json',
    "codex": 'codex exec "$(cat .ralph/PROMPT.md)" --json',
    "gemini": 'gemini -p "$(cat .ralph/PROMPT.md)" -o json',
    "opencode": 'opencode run "$(cat .ralph/PROMPT.md)" --format json',
    "copilot": 'copilot -p "$(cat .ralph/PROMPT.md)"',
}


def cmd_config(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if args.ralphrc:
        parsed = parse_literal_ralphrc(Path(args.ralphrc))
        print(json.dumps(parsed, indent=2))
        return 0
    cfg, warnings = load_effective_config(root)
    print(json.dumps({"config": cfg, "warnings": warnings}, indent=2))
    return 0


def cmd_runner(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    rdir = ralph_dir_for(root)
    provider = args.provider.lower()
    if provider not in PROVIDER_INVOCATIONS:
        print(f"Unsupported provider: {provider}", file=sys.stderr)
        return 2

    max_iters = int(args.max_iterations)
    self_path = Path(__file__).resolve()
    try:
        script_ref = self_path.relative_to(root).as_posix()
    except ValueError:
        script_ref = self_path.as_posix()

    if args.shell == "bash":
        cli_cmd = PROVIDER_INVOCATIONS[provider]
        content = (
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n\n"
            f"MAX_ITERATIONS=${{1:-{max_iters}}}\n"
            'mkdir -p .ralph/logs\n\n'
            'for ((i=1; i<=MAX_ITERATIONS; i++)); do\n'
            '  echo "=== My Ralph Loop Iteration $i/$MAX_ITERATIONS (' + provider + ') ==="\n'
            '  LOG_FILE=".ralph/logs/iter_${i}.log"\n'
            f'  ({cli_cmd}) > "$LOG_FILE" 2>&1 || true\n'
            f'  ANALYSIS=$(python3 "{script_ref}" analyze --root . --output "$LOG_FILE" --loop-number "$i")\n'
            '  echo "$ANALYSIS"\n'
            '  if echo "$ANALYSIS" | grep -q \'"exit_decision": "EXIT_COMPLETE"\'; then\n'
            '    echo "Dual-condition exit gate satisfied at iteration $i."\n'
            '    exit 0\n'
            '  fi\n'
            f'  if ! python3 "{script_ref}" breaker --root . --eval >/dev/null; then\n'
            '    echo "Circuit breaker OPEN. Halting runaway loop."\n'
            '    exit 1\n'
            '  fi\n'
            'done\n\n'
            'echo "Reached max iterations ($MAX_ITERATIONS) without completion."\n'
            'exit 1\n'
        )
        default_out = rdir / f"ralph-afk-{provider}.sh"
    else:
        ps_cli = {
            "claude": 'claude --permission-mode acceptEdits -p (Get-Content .ralph/PROMPT.md -Raw) --output-format json',
            "codex": 'codex exec (Get-Content .ralph/PROMPT.md -Raw) --json',
            "gemini": 'gemini -p (Get-Content .ralph/PROMPT.md -Raw) -o json',
            "opencode": 'opencode run (Get-Content .ralph/PROMPT.md -Raw) --format json',
            "copilot": 'copilot -p (Get-Content .ralph/PROMPT.md -Raw)',
        }[provider]
        content = (
            "param([int]$MaxIterations = " + str(max_iters) + ")\n"
            "$ErrorActionPreference = 'Stop'\n"
            "New-Item -ItemType Directory -Force -Path '.ralph/logs' | Out-Null\n\n"
            "for ($i = 1; $i -le $MaxIterations; $i++) {\n"
            f'  Write-Host "=== My Ralph Loop Iteration $i/$MaxIterations ({provider}) ==="\n'
            '  $logFile = ".ralph/logs/iter_${i}.log"\n'
            f'  & {ps_cli} | Out-File -FilePath $logFile -Encoding utf8\n'
            f'  $analysis = python "{script_ref}" analyze --root . --output $logFile --loop-number $i\n'
            '  Write-Output $analysis\n'
            '  if ($analysis -match \'"exit_decision":\\s*"EXIT_COMPLETE"\') {\n'
            '    Write-Host "Dual-condition exit gate satisfied at iteration $i."\n'
            '    exit 0\n'
            '  }\n'
            f'  python "{script_ref}" breaker --root . --eval | Out-Null\n'
            '  if ($LASTEXITCODE -ne 0) {\n'
            '    Write-Error "Circuit breaker OPEN. Halting runaway loop."\n'
            '    exit 1\n'
            '  }\n'
            '}\n'
            'Write-Error "Reached max iterations ($MaxIterations) without completion."\n'
            'exit 1\n'
        )
        default_out = rdir / f"ralph-afk-{provider}.ps1"

    out_path = Path(args.out) if args.out else default_out
    write_text_atomic(out_path, content)
    print(json.dumps({"ok": True, "provider": provider, "shell": args.shell, "output_file": str(out_path)}, indent=2))
    return 0


def check_prose_text(raw_bytes: bytes) -> list[dict[str, Any]]:
    """Audit human-facing prose for AI tells, encoding errors, and local path/token leaks."""
    issues: list[dict[str, Any]] = []
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        issues.append({"line": 1, "code": "UTF8_BOM", "detail": "File starts with a UTF-8 BOM."})
        text = raw_bytes[3:].decode("utf-8", errors="replace")
    elif raw_bytes.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw_bytes.decode("utf-16", errors="replace")
    else:
        text = raw_bytes.decode("utf-8", errors="replace")

    if re.search(r"â€”|â€“|Ã©|Ã", text):
        issues.append({"line": 1, "code": "MOJIBAKE", "detail": "Encoding corruption artifact detected."})

    in_fence = False
    for line_no, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue

        # Strip inline code spans before prose checks.
        prose_line = re.sub(r"`[^`]+`", " ", line)

        if "\u2014" in prose_line or "\u2013" in prose_line:
            issues.append({"line": line_no, "code": "EM_EN_DASH", "detail": "Forbidden em or en dash in prose."})
        if re.search(r"(?<=\S)\s--\s(?=\S)", prose_line):
            issues.append({"line": line_no, "code": "SPACED_DOUBLE_HYPHEN", "detail": "Spaced double hyphen used as dash."})
        if "\u201c" in prose_line or "\u201d" in prose_line or "\u2018" in prose_line or "\u2019" in prose_line:
            issues.append({"line": line_no, "code": "CURLY_QUOTES", "detail": "Curly quotation marks in prose."})
        if CHATBOT_FILLER_RE.search(prose_line):
            issues.append({"line": line_no, "code": "CHATBOT_FILLER", "detail": "Chatbot greeting/closer or praise detected."})
        if LOCAL_PATH_LEAK_RE.search(prose_line):
            issues.append({"line": line_no, "code": "LOCAL_PATH_LEAK", "detail": "Local user home path detected in prose."})

        for rule_id, pat in TOKEN_FORMAT_DETECTORS:
            if pat.search(line):
                issues.append({"line": line_no, "code": "TOKEN_LEAK", "detail": f"Matched {rule_id}."})

        if not stripped.startswith(">") and not re.search(r"\b(?:banned|prohibit|rule|anti-slop)\b", prose_line, re.IGNORECASE):
            for word in re.findall(r"\b[a-z]+\b", prose_line.lower()):
                if word in PROSE_BANNED_WORDS:
                    issues.append({"line": line_no, "code": "AI_SLOP_WORD", "detail": f"Banned AI word: {word}"})

    return issues


def cmd_verify_prose(args: argparse.Namespace) -> int:
    target = Path(args.file)
    if not target.exists():
        print(json.dumps({"ok": False, "error": f"File not found: {target}"}))
        return 2
    issues = check_prose_text(target.read_bytes())
    if args.json:
        print(json.dumps({"file": str(target), "ok": len(issues) == 0, "issues": issues}, indent=2))
    else:
        if issues:
            for item in issues:
                print(f"[FAIL] Line {item['line']} ({item['code']}): {item['detail']}")
        else:
            print(f"[OK] {target} passed prose hygiene checks.")
    return 0 if not issues else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="my_ralph_loop.py", description="My Ralph Loop deterministic state engine.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize .ralph workspace and archive changed branches.")
    p_init.add_argument("--root", default=".", help="Project root directory.")
    p_init.add_argument("--goal", default="", help="Goal contract text.")
    p_init.add_argument("--branch", default="ralph/active-loop", help="Target branch name.")
    p_init.add_argument("--provider", default="", help="Default CLI provider.")
    p_init.add_argument("--max-iterations", type=int, default=None, help="Maximum iterations cap.")

    p_next = sub.add_parser("next", help="Select highest-priority incomplete story/task.")
    p_next.add_argument("--root", default=".", help="Project root directory.")

    p_comp = sub.add_parser("complete", help="Mark story/task verified complete and log learnings.")
    p_comp.add_argument("--root", default=".", help="Project root directory.")
    p_comp.add_argument("--story-id", default="", help="Story ID in prd.json (e.g. US-001).")
    p_comp.add_argument("--task", default="", help="Task text fragment for fix_plan.md.")
    p_comp.add_argument("--evidence", default="", help="Verified command and exit output note.")
    p_comp.add_argument("--pattern", default="", help="Reusable pattern to add to Codebase Patterns.")

    p_fp = sub.add_parser("fingerprint", help="Compute repo progress digest excluding .ralph/**.")
    p_fp.add_argument("--root", default=".", help="Project root directory.")

    p_cp = sub.add_parser("checkpoint", help="Write 7-section handoff and rotate 20-slot ring archive.")
    p_cp.add_argument("--root", default=".", help="Project root directory.")
    p_cp.add_argument("--goal", default="", help="Verbatim goal text.")
    p_cp.add_argument("--done", default="", help="Verified work completed.")
    p_cp.add_argument("--evidence", default="", help="Commands to re-run after reset.")
    p_cp.add_argument("--in-flight", default="", help="Active unfinished step.")
    p_cp.add_argument("--next-steps", default="", help="Next steps (up to 5).")
    p_cp.add_argument("--dead-ends", default="", help="Abandoned approaches and causes.")
    p_cp.add_argument("--pointers", default="", help="Key files to read first.")
    p_cp.add_argument("--aborted", action="store_true", help="True if current turn aborted.")
    p_cp.add_argument("--running-subagents", type=int, default=0, help="Active subagent count.")
    p_cp.add_argument("--turns-since-rotation", type=int, default=None, help="Turns since last rotation.")

    p_an = sub.add_parser("analyze", help="Analyze agent output and check dual-condition exit gate.")
    p_an.add_argument("--root", default=".", help="Project root directory.")
    p_an.add_argument("--output", required=True, help="Path to agent output file.")
    p_an.add_argument("--completion-promise", default="COMPLETE", help="Exact promise string inside <promise> tags.")
    p_an.add_argument("--loop-number", type=int, default=1, help="Current iteration number.")

    p_br = sub.add_parser("breaker", help="Evaluate, inspect, or reset 3-state circuit breaker.")
    p_br.add_argument("--root", default=".", help="Project root directory.")
    p_br.add_argument("--eval", action="store_true", help="Evaluate latest .response_analysis and transition state.")
    p_br.add_argument("--status", action="store_true", help="Print current circuit breaker state.")
    p_br.add_argument("--reset", action="store_true", help="Reset circuit breaker to CLOSED.")
    p_br.add_argument("--reason", default="", help="Reset reason.")

    p_cfg = sub.add_parser("config", help="Load and validate effective .ralphrc settings safely.")
    p_cfg.add_argument("--root", default=".", help="Project root directory.")
    p_cfg.add_argument("--ralphrc", default="", help="Optional specific .ralphrc file path to parse.")

    p_run = sub.add_parser("runner", help="Generate fresh-process AFK loop script.")
    p_run.add_argument("--root", default=".", help="Project root directory.")
    p_run.add_argument("--provider", default="claude", choices=sorted(PROVIDER_INVOCATIONS.keys()))
    p_run.add_argument("--shell", default="bash", choices=["bash", "powershell"])
    p_run.add_argument("--max-iterations", type=int, default=20)
    p_run.add_argument("--out", default="", help="Custom output script path.")

    p_vp = sub.add_parser("verify-prose", help="Lint human-facing markdown or comment prose.")
    p_vp.add_argument("file", help="Markdown or text file to verify.")
    p_vp.add_argument("--json", action="store_true", help="Emit JSON output.")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    dispatch = {
        "init": cmd_init,
        "next": cmd_next,
        "complete": cmd_complete,
        "fingerprint": cmd_fingerprint,
        "checkpoint": cmd_checkpoint,
        "analyze": cmd_analyze,
        "breaker": cmd_breaker,
        "config": cmd_config,
        "runner": cmd_runner,
        "verify-prose": cmd_verify_prose,
    }
    return dispatch[args.command](args)


if __name__ == "__main__":
    sys.exit(main())

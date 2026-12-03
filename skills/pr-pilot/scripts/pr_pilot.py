#!/usr/bin/env python3
"""PR Pilot deterministic triage, diff security scan, CI lock, and comment linter.

Pure Python 3.12+ standard library engine for repository PR queues and safety/productivity checks.
Supports live git/gh CLI invocation as well as completely offline JSON/diff fixtures.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any


SEMVER_RE = re.compile(r"^\s*v?(\d+)\.(\d+)\.(\d+)(?:[-+].*)?\s*$")
SHA_HEX_RE = re.compile(r"^[0-9a-f]{40}$", re.IGNORECASE)

# Assemble leak-detector regexes from fragments so static scanners do not self-trigger.
REDACTION_DETECTORS: list[tuple[str, re.Pattern[str]]] = [
    ("GitHub PAT format", re.compile("gh" + r"[pousr]_[A-Za-z0-9_]{20,}")),
    ("Fine-grained PAT format", re.compile("github" + r"_pat_[A-Za-z0-9_]{22,}")),
    ("Registry publish literal", re.compile("npm" + r"_[A-Za-z0-9]{20,}")),
    ("Cloud IAM ID literal", re.compile("AKI" + r"A[0-9A-Z]{16}")),
    ("Provider prefix literal", re.compile("s" + r"k-[A-Za-z0-9]{24,}")),
    (
        "PEM header block",
        re.compile("-----" + r"BEGIN (?:RSA |OPENSSH |EC |DSA |ENCRYPTED )?PRIVATE KEY-----"),
    ),
]

TROJAN_CODEPOINTS: set[int] = {
    *range(0x202A, 0x202F),  # LRE, RLE, PDF, LRO, RLO
    *range(0x2066, 0x206A),  # LRI, RLI, FSI, PDI
    0x200B,  # ZWSP
    0x200C,  # ZWNJ
    0x200D,  # ZWJ
    0xFEFF,  # BOM / ZWNBSP
}

LOCKFILE_BASENAMES: set[str] = {
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "cargo.lock",
    "go.sum",
    "poetry.lock",
    "uv.lock",
    "skill-versions.lock.json",
    "marketplace.json",
}

DELETED_GUARD_MARKERS: list[tuple[str, re.Pattern[str]]] = [
    ("DEL-01 validation gate", re.compile(r"\.refine\(|safeParse\(|validateSkill|validate")),
    ("DEL-02 auth or tenant predicate", re.compile(r"requireAuth|owner_id|tenant_id|authorization")),
    ("DEL-03 ci quality gate", re.compile(r"format:check|--frozen-lockfile|npm run validate|pytest")),
    ("DEL-04 async await removed", re.compile(r"\bawait\s+[A-Za-z_][A-Za-z0-9_]*\(")),
]

TEST_SUPPRESSION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("HACK-01 test skip/only", re.compile(r"\b(?:describe|it|test)\." + r"(?:skip|only|todo)\s*\(")),
    ("HACK-02 xit/xdescribe", re.compile(r"\b(?:xit|xdescribe|fit|fdescribe)\s*\(")),
    ("HACK-03 python skip", re.compile(r"@(?:pytest\.mark\.skip|unittest\.skip)\b")),
    ("HACK-04 ts suppression", re.compile("@" + r"ts-nocheck\b")),
]

LOCAL_PATH_LEAK_RE = re.compile(
    r"(?:[A-Za-z]:[/\\]Users[/\\](?!(?:example|user|<))[A-Za-z0-9._-]+|/(?:Users|home)/(?!(?:example|user|<))[A-Za-z0-9._-]+)"
)
CO_AUTHORED_BY_RE = re.compile(r"\bCo-" + r"authored-by\s*:", re.IGNORECASE)

PROSE_BANNED_WORDS: set[str] = {
    "delve",
    "tapestry",
    "pivotal",
    "crucial",
    "underscore",
    "underscores",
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
}

CHATBOT_FILLER_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Sycophantic praise", re.compile(r"\b(?:great pr|looks good to me|lgtm!|awesome work|amazing work)\b", re.IGNORECASE)),
    ("Chatbot greeting/closer", re.compile(r"\b(?:i hope this helps|let me know if|feel free to ask|certainly!|absolutely!)\b", re.IGNORECASE)),
]


def parse_semver(raw: str) -> tuple[int, int, int] | None:
    match = SEMVER_RE.match(str(raw or ""))
    if not match:
        return None
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)))


def run_cmd(args: list[str], cwd: str | None = None) -> tuple[int, str, str]:
    proc = subprocess.run(
        args,
        cwd=cwd,
        shell=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, proc.stdout, proc.stderr


def read_text_auto(file_path: str | Path, *, replace_errors: bool = False) -> str:
    raw = Path(file_path).read_bytes()
    err_mode = "replace" if replace_errors else "strict"
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16", errors=err_mode)
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig", errors=err_mode)
    return raw.decode("utf-8", errors=err_mode)


def load_json_source(input_path: str | None) -> Any:
    if input_path == "-":
        return json.loads(sys.stdin.read() or "null")
    if input_path:
        return json.loads(read_text_auto(input_path, replace_errors=False))
    raise ValueError("Missing input path.")


def extract_file_paths(pr: dict[str, Any]) -> list[str]:
    paths: list[str] = []
    for item in pr.get("files") or []:
        if isinstance(item, dict) and item.get("path"):
            paths.append(str(item["path"]))
        elif isinstance(item, str):
            paths.append(item)
    return sorted(set(paths))


def classify_provenance(pr: dict[str, Any]) -> dict[str, Any]:
    author_obj = pr.get("author") or {}
    login = str(author_obj.get("login") or author_obj.get("name") or "").lower()
    head_ref = str(pr.get("headRefName") or "")
    title = str(pr.get("title") or "").lower()
    is_draft = bool(pr.get("isDraft", False))
    is_cross = bool(pr.get("isCrossRepository", False))

    head_owner = str(((pr.get("headRepositoryOwner") or {}).get("login")) or "").lower()
    base_owner = str(((pr.get("baseRepositoryOwner") or {}).get("login")) or "").lower()
    if head_owner and base_owner and head_owner != base_owner:
        is_cross = True

    if "release-please" in head_ref or ("github-actions" in login and "release" in title):
        primary = "release-please"
    elif "dependabot" in login or head_ref.startswith("dependabot/"):
        primary = "dependabot"
    elif "renovate" in login or head_ref.startswith("renovate/"):
        primary = "renovate"
    elif is_cross:
        primary = "external-fork"
    elif author_obj.get("is_bot") or login.endswith("[bot]") or login.startswith("app/"):
        primary = "bot"
    else:
        primary = "human"

    return {
        "primary": primary,
        "is_draft": is_draft,
        "is_cross_repository": is_cross,
        "actor": login or "unknown",
    }


def assign_lane(pr: dict[str, Any], primary_prov: str, paths: list[str]) -> tuple[int, str]:
    title = str(pr.get("title") or "").lower()

    if primary_prov == "release-please":
        return 6, "release_meta"

    touches_ci = any(p.startswith(".github/workflows/") or p.startswith(".github/actions/") for p in paths)
    if touches_ci and primary_prov in {"human", "dependabot", "renovate"}:
        if primary_prov == "human" or title.startswith("ci") or "fix(ci)" in title or "workflow" in title:
            return 1, "ci_workflow_fix"

    if title.startswith("fix") or "security" in title or "cve-" in title:
        return 2, "security_bug_fix"

    if primary_prov in {"dependabot", "renovate", "bot"}:
        infra_keywords = (
            "actions/",
            "setup-node",
            "setup-python",
            "pnpm",
            "wrangler",
            "opennext",
            "prettier",
            "eslint",
            "turbo",
            "typescript",
            "vitest",
            "codeql",
            "release-please-action",
        )
        if touches_ci or any(kw in title for kw in infra_keywords):
            return 3, "tooling_infra_bump"
        return 4, "app_dependency_bump"

    return 5, "feature_docs"


def cmd_triage(args: argparse.Namespace) -> int:
    if args.repo and not args.input:
        fields = "number,title,author,isDraft,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,url,files"
        rc, out, err = run_cmd(
            ["gh", "pr", "list", "-R", args.repo, "--state", "open", "--limit", "100", "--json", fields]
        )
        if rc != 0:
            sys.stderr.write(f"Failed to query gh pr list: {err.strip()}\n")
            return 1
        prs = json.loads(out or "[]")
    else:
        prs = load_json_source(args.input)

    if not isinstance(prs, list):
        sys.stderr.write("Expected JSON array of PR objects.\n")
        return 1

    default_branch = args.default_branch
    records: dict[int, dict[str, Any]] = {}
    head_to_pr: dict[str, int] = {}

    for pr in prs:
        num = int(pr["number"])
        prov = classify_provenance(pr)
        paths = extract_file_paths(pr)
        lane_rank, lane_name = assign_lane(pr, prov["primary"], paths)
        head_ref = str(pr.get("headRefName") or "")
        if head_ref:
            head_to_pr[head_ref] = num
        records[num] = {
            "number": num,
            "title": str(pr.get("title") or ""),
            "author": prov["actor"],
            "provenance": prov["primary"],
            "is_draft": prov["is_draft"],
            "is_cross_repository": prov["is_cross_repository"],
            "base_ref": str(pr.get("baseRefName") or default_branch),
            "head_ref": head_ref,
            "head_sha": str(pr.get("headRefOid") or ""),
            "mergeable": str(pr.get("mergeable") or "UNKNOWN"),
            "merge_state_status": str(pr.get("mergeStateStatus") or "UNKNOWN"),
            "lane_rank": lane_rank,
            "lane": lane_name,
            "files": paths,
            "flags": [],
            "depends_on": [],
        }

    # Build stack dependencies and non-default base warnings.
    dependents: dict[int, list[int]] = {n: [] for n in records}
    indegree: dict[int, int] = {n: 0 for n in records}

    for num, rec in records.items():
        base_ref = rec["base_ref"]
        if base_ref != default_branch:
            if base_ref in head_to_pr and head_to_pr[base_ref] != num:
                parent_num = head_to_pr[base_ref]
                rec["depends_on"].append(parent_num)
                dependents[parent_num].append(num)
                indegree[num] += 1
            else:
                rec["flags"].append(f"NON_DEFAULT_BASE:{base_ref}")
        if rec["is_draft"]:
            rec["flags"].append("ALREADY_DRAFT")
        if rec["mergeable"] == "CONFLICTING" or rec["merge_state_status"] == "DIRTY":
            rec["flags"].append("MERGE_CONFLICT")

    # Enforce lane-level dependency barrier: release-please waits behind non-release ready PRs.
    release_nums = [n for n, r in records.items() if r["lane_rank"] == 6 and not r["is_draft"]]
    non_release_ready = [n for n, r in records.items() if r["lane_rank"] < 6 and not r["is_draft"]]
    for rel_num in release_nums:
        for upstream in non_release_ready:
            if upstream not in records[rel_num]["depends_on"]:
                records[rel_num]["depends_on"].append(upstream)
                dependents[upstream].append(rel_num)
                indegree[rel_num] += 1

    # Detect shared file and lockfile overlap clusters.
    file_owners: dict[str, list[int]] = {}
    for num, rec in records.items():
        for path in rec["files"]:
            file_owners.setdefault(path, []).append(num)

    overlap_clusters: list[dict[str, Any]] = []
    for path, owners in sorted(file_owners.items()):
        if len(owners) > 1:
            overlap_clusters.append(
                {
                    "path": path,
                    "is_lockfile": Path(path).name.lower() in LOCKFILE_BASENAMES,
                    "pr_numbers": sorted(owners),
                }
            )

    # Topological sort ordered cleanly by (is_draft, lane_rank, number).
    ready_pool = [n for n, deg in indegree.items() if deg == 0]
    ordered_numbers: list[int] = []

    def sort_key(n: int) -> tuple[int, int, int]:
        r = records[n]
        return (1 if r["is_draft"] else 0, r["lane_rank"], n)

    while ready_pool:
        ready_pool.sort(key=sort_key)
        cur = ready_pool.pop(0)
        ordered_numbers.append(cur)
        for dep in dependents[cur]:
            indegree[dep] -= 1
            if indegree[dep] == 0:
                ready_pool.append(dep)

    remaining = sorted((n for n in records if n not in ordered_numbers), key=sort_key)
    ordered_numbers.extend(remaining)

    ordered_queue = [records[n] for n in ordered_numbers]
    result = {
        "total_open": len(ordered_queue),
        "default_branch": default_branch,
        "merge_sequence": ordered_queue,
        "overlap_clusters": overlap_clusters,
        "resync_after_each_merge": len(overlap_clusters) > 0 or len(ordered_queue) > 1,
    }
    print(json.dumps(result, indent=2))
    return 0


def scan_diff_text(diff_text: str, ban_trailers: bool = False) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    files_changed: list[str] = []
    binary_files: list[str] = []
    added_guards_by_file: dict[str, set[str]] = {}
    removed_guards_by_file: list[tuple[str, str, int, str]] = []
    removed_versions: dict[str, tuple[int, int, int]] = {}
    added_versions: dict[str, tuple[int, int, int]] = {}

    current_file: str | None = None
    in_workflow = False
    in_package_json = False
    in_manifest = False
    line_num = 0
    additions = 0
    deletions = 0

    for idx, raw_line in enumerate(diff_text.splitlines(), start=1):
        if raw_line.startswith("diff --git "):
            parts = raw_line.split(" b/", 1)
            current_file = parts[1].strip() if len(parts) == 2 else raw_line
            if current_file not in files_changed:
                files_changed.append(current_file)
            in_workflow = current_file.startswith(".github/workflows/") and (
                current_file.endswith(".yml") or current_file.endswith(".yaml")
            )
            in_package_json = Path(current_file).name == "package.json"
            in_manifest = Path(current_file).name in {"package.json", "plugin.json"}
            in_docs = current_file.lower().endswith((".md", ".txt", ".rst"))
            line_num = 0
            continue

        if raw_line.startswith("Binary files ") and raw_line.endswith(" differ"):
            marker = current_file or raw_line
            if marker not in binary_files:
                binary_files.append(marker)
            findings.append(
                {
                    "severity": "MEDIUM",
                    "code": "BINARY_BLOB",
                    "file": marker,
                    "line": idx,
                    "detail": "Binary file modification detected; verify asset necessity and size.",
                }
            )
            continue

        if raw_line.startswith("@@ "):
            m_line = re.search(r"\+(\d+)", raw_line)
            line_num = int(m_line.group(1)) - 1 if m_line else 0
            continue

        if raw_line.startswith("+++ ") or raw_line.startswith("--- "):
            continue

        if raw_line.startswith("+"):
            additions += 1
            line_num += 1
            content = raw_line[1:]
            fpath = current_file or "<unknown>"

            for ch in content:
                if ord(ch) in TROJAN_CODEPOINTS:
                    findings.append(
                        {
                            "severity": "CRITICAL",
                            "code": "TROJAN_UNICODE",
                            "file": fpath,
                            "line": line_num,
                            "detail": f"Added forbidden invisible/bidi codepoint U+{ord(ch):04X}.",
                        }
                    )
                    break

            for rule_label, detector_re in REDACTION_DETECTORS:
                if detector_re.search(content):
                    findings.append(
                        {
                            "severity": "CRITICAL",
                            "code": "SECRET_EXPOSURE",
                            "file": fpath,
                            "line": line_num,
                            "detail": f"Possible {rule_label} in added line.",
                        }
                    )

            if ban_trailers and CO_AUTHORED_BY_RE.search(content):
                findings.append(
                    {
                        "severity": "HIGH",
                        "code": "TRAILER_POLICY",
                        "file": fpath,
                        "line": line_num,
                        "detail": "Disallowed Co-authored-by attribution line added.",
                    }
                )

            if in_workflow:
                if re.search(r"\bpull_request_target\b", content):
                    findings.append(
                        {
                            "severity": "CRITICAL",
                            "code": "WORKFLOW_PULL_REQUEST_TARGET",
                            "file": fpath,
                            "line": line_num,
                            "detail": "Workflow adds pull_request_target trigger; verify fork checkout isolation.",
                        }
                    )
                if re.search(r"\$\{\{\s*github\.event\.(?:issue|pull_request\.(?:title|body|head\.ref)|comment\.body|head_commit)", content):
                    findings.append(
                        {
                            "severity": "CRITICAL",
                            "code": "WORKFLOW_SCRIPT_INJECTION",
                            "file": fpath,
                            "line": line_num,
                            "detail": "Untrusted github.event expression interpolated inside workflow command/field.",
                        }
                    )
                uses_m = re.match(r"^\s*-?\s*uses:\s*([^\s#]+)", content)
                if uses_m:
                    action_ref = uses_m.group(1)
                    if (
                        not action_ref.startswith("./")
                        and not action_ref.startswith("actions/")
                        and not action_ref.startswith("github/")
                        and "@" in action_ref
                    ):
                        ref_part = action_ref.rsplit("@", 1)[1]
                        if not SHA_HEX_RE.match(ref_part):
                            findings.append(
                                {
                                    "severity": "MEDIUM",
                                    "code": "UNPINNED_ACTION",
                                    "file": fpath,
                                    "line": line_num,
                                    "detail": f"Third-party action not pinned to 40-char SHA: {action_ref}",
                                }
                            )

            if in_package_json and re.search(r'"(?:preinstall|install|postinstall|prepare)"\s*:', content):
                findings.append(
                    {
                        "severity": "HIGH",
                        "code": "PACKAGE_INSTALL_HOOK",
                        "file": fpath,
                        "line": line_num,
                        "detail": "Added npm lifecycle script hook inside package.json.",
                    }
                )

            if in_manifest:
                ver_m = re.match(r'^\s*"version"\s*:\s*"([^"]+)"', content)
                if ver_m:
                    parsed = parse_semver(ver_m.group(1))
                    if parsed:
                        added_versions[fpath] = parsed

            if not in_docs:
                for code, pat in TEST_SUPPRESSION_PATTERNS:
                    if pat.search(content):
                        findings.append(
                            {
                                "severity": "HIGH",
                                "code": "TEST_SUPPRESSION",
                                "file": fpath,
                                "line": line_num,
                                "detail": f"Added {code} marker suppressing verification coverage.",
                            }
                        )

                for g_label, g_re in DELETED_GUARD_MARKERS:
                    if g_re.search(content):
                        added_guards_by_file.setdefault(fpath, set()).add(g_label)

        elif raw_line.startswith("-"):
            deletions += 1
            content = raw_line[1:]
            fpath = current_file or "<unknown>"

            if in_manifest:
                ver_m = re.match(r'^\s*"version"\s*:\s*"([^"]+)"', content)
                if ver_m:
                    parsed = parse_semver(ver_m.group(1))
                    if parsed:
                        removed_versions[fpath] = parsed

            if not in_docs:
                for g_label, g_re in DELETED_GUARD_MARKERS:
                    if g_re.search(content):
                        removed_guards_by_file.append((fpath, g_label, idx, content.strip()[:120]))

        else:
            line_num += 1

    # Flag deleted guards not re-added in the same file.
    for fpath, g_label, idx, snippet in removed_guards_by_file:
        if g_label not in added_guards_by_file.get(fpath, set()):
            findings.append(
                {
                    "severity": "HIGH",
                    "code": "DELETED_GUARDRAIL",
                    "file": fpath,
                    "line": idx,
                    "detail": f"{g_label} removed without same-file replacement: {snippet}",
                }
            )

    # Detect manifest version downgrades (e.g. stale Release Please moving 1.3.3 -> 1.3.0).
    for fpath, old_ver in removed_versions.items():
        if fpath in added_versions and added_versions[fpath] < old_ver:
            findings.append(
                {
                    "severity": "HIGH",
                    "code": "VERSION_DOWNGRADE",
                    "file": fpath,
                    "line": 1,
                    "detail": (
                        f"Version downgraded from {'.'.join(map(str, old_ver))} "
                        f"to {'.'.join(map(str, added_versions[fpath]))}."
                    ),
                }
            )

    critical_count = sum(1 for f in findings if f["severity"] == "CRITICAL")
    high_count = sum(1 for f in findings if f["severity"] == "HIGH")
    is_empty = len(files_changed) == 0 and additions == 0 and deletions == 0 and len(binary_files) == 0

    if critical_count > 0:
        safety = "CATASTROPHIC"
    elif high_count > 0:
        safety = "UNSAFE"
    else:
        safety = "SAFE"

    return {
        "safety": safety,
        "is_empty_diff": is_empty,
        "files_changed": files_changed,
        "binary_files": binary_files,
        "additions": additions,
        "deletions": deletions,
        "findings": findings,
        "counts": {
            "critical": critical_count,
            "high": high_count,
            "medium": sum(1 for f in findings if f["severity"] == "MEDIUM"),
        },
    }


def cmd_scan_diff(args: argparse.Namespace) -> int:
    if args.diff_file:
        diff_text = (
            sys.stdin.read()
            if args.diff_file == "-"
            else read_text_auto(args.diff_file, replace_errors=True)
        )
    elif args.base and args.head:
        rc, out, err = run_cmd(["git", "diff", "--no-color", "-U3", f"{args.base}...{args.head}"])
        if rc != 0:
            sys.stderr.write(f"git diff failed: {err.strip()}\n")
            return 1
        diff_text = out
    else:
        sys.stderr.write("Provide --diff-file or --base <ref> --head <ref>.\n")
        return 1

    res = scan_diff_text(diff_text, ban_trailers=args.ban_trailers)
    print(json.dumps(res, indent=2))
    return 0 if res["safety"] == "SAFE" else 3


def discover_pr_workflows(workflows_dir: Path | None) -> list[dict[str, Any]]:
    if not workflows_dir or not workflows_dir.exists() or not workflows_dir.is_dir():
        return []
    discovered: list[dict[str, Any]] = []
    for wf_path in sorted(workflows_dir.iterdir()):
        if wf_path.suffix.lower() not in {".yml", ".yaml"} or not wf_path.is_file():
            continue
        text = wf_path.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        name_m = re.search(r"^name:\s*(.+)$", text, re.MULTILINE)
        wf_name = name_m.group(1).strip().strip("\"'") if name_m else wf_path.stem

        has_pr = False
        has_path_filter = False
        job_names: list[str] = []

        # Inspect top-level on: pull_request trigger block and jobs: job names.
        section: str | None = None
        pr_indent: int | None = None
        current_job_indent: int | None = None
        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            indent = len(line) - len(line.lstrip(" "))
            if indent == 0:
                pr_indent = None
                current_job_indent = None
                if stripped.startswith("on:"):
                    section = "on"
                    if re.search(r"\bpull_request(?:_target)?\b", stripped):
                        has_pr = True
                elif stripped.startswith("jobs:"):
                    section = "jobs"
                else:
                    section = None
                continue

            if section == "on":
                if pr_indent is not None and indent <= pr_indent:
                    pr_indent = None
                if pr_indent is not None and indent > pr_indent:
                    if re.match(r"^(?:paths|paths-ignore)\s*:", stripped):
                        has_path_filter = True
                if re.match(r"^pull_request(?:_target)?\s*:", stripped):
                    has_pr = True
                    pr_indent = indent
            elif section == "jobs":
                if current_job_indent is None or indent <= current_job_indent:
                    job_m = re.match(r"^([A-Za-z0-9_-]+)\s*:", stripped)
                    if job_m:
                        current_job_indent = indent
                        job_names.append(job_m.group(1))
                elif stripped.startswith("name:"):
                    raw_jn = stripped.split(":", 1)[1].strip().strip("\"'")
                    clean_jn = re.sub(r"\(\s*\$\{\{[^}]*\}\}\s*\)", "", raw_jn).strip()
                    clean_jn = re.sub(r"\$\{\{[^}]*\}\}", "", clean_jn).strip()
                    if clean_jn:
                        job_names.append(clean_jn)

        discovered.append(
            {
                "file": wf_path.name,
                "name": wf_name,
                "runs_on_pr": has_pr,
                "has_path_filter": has_path_filter,
                "job_names": sorted(set(job_names)),
            }
        )
    return discovered


def evaluate_ci_lock(
    pr: dict[str, Any],
    expected_head_sha: str | None = None,
    workflows_dir: Path | None = None,
    default_branch: str = "main",
    require_up_to_date: bool = True,
    ban_trailers: bool = False,
) -> dict[str, Any]:
    head_sha = str(pr.get("headRefOid") or "")
    base_ref = str(pr.get("baseRefName") or default_branch)
    mergeable = str(pr.get("mergeable") or "UNKNOWN").upper()
    merge_state = str(pr.get("mergeStateStatus") or "UNKNOWN").upper()
    review_decision = str(pr.get("reviewDecision") or "").upper()
    rollup = pr.get("statusCheckRollup") or []
    commits = pr.get("commits") or []

    passed: list[str] = []
    pending: list[str] = []
    failed: list[str] = []
    action_required: list[str] = []
    skipped: list[str] = []
    blockers: list[str] = []
    warnings: list[str] = []

    if expected_head_sha and head_sha and expected_head_sha != head_sha:
        blockers.append(f"HEAD_SHA_DRIFT: audited {expected_head_sha}, remote now {head_sha}")

    if base_ref != default_branch:
        blockers.append(f"NON_DEFAULT_BASE: targets '{base_ref}' instead of '{default_branch}'")

    if mergeable == "CONFLICTING" or merge_state == "DIRTY":
        blockers.append(f"MERGE_CONFLICT: mergeable={mergeable}, mergeStateStatus={merge_state}")

    if review_decision == "CHANGES_REQUESTED":
        blockers.append("CHANGES_REQUESTED on PR reviewDecision")

    if ban_trailers and isinstance(commits, list):
        for c in commits:
            msg = str(c.get("messageHeadline") or "") + "\n" + str(c.get("messageBody") or "")
            if CO_AUTHORED_BY_RE.search(msg):
                blockers.append(f"COMMIT_TRAILER_POLICY: Co-authored-by present in commit {c.get('oid', '')[:8]}")

    reported_names: set[str] = set()
    for item in rollup:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or item.get("context") or "unnamed-check")
        wf_label = str(item.get("workflowName") or "")
        for entry_val in (name, wf_label):
            normalized = entry_val.strip().lower()
            if normalized:
                reported_names.add(normalized)
                reported_names.add(normalized.split("(", 1)[0].strip())
        # CheckRun vs StatusContext handling
        if "state" in item and "status" not in item:
            state = str(item.get("state") or "").upper()
            if state == "SUCCESS":
                passed.append(name)
            elif state == "PENDING":
                pending.append(name)
            else:
                failed.append(f"{name} ({state})")
        else:
            status = str(item.get("status") or "").upper()
            conclusion = str(item.get("conclusion") or "").upper()
            if status in {"IN_PROGRESS", "QUEUED", "WAITING", "REQUESTED", "PENDING"} or not conclusion:
                pending.append(f"{name} ({status or 'PENDING'})")
            elif conclusion in {"SUCCESS", "NEUTRAL"}:
                passed.append(name)
            elif conclusion == "SKIPPED":
                skipped.append(name)
            elif conclusion == "ACTION_REQUIRED":
                action_required.append(name)
            else:
                failed.append(f"{name} ({conclusion})")

    pr_workflows = [w for w in discover_pr_workflows(workflows_dir) if w["runs_on_pr"]]
    if pr_workflows and len(rollup) == 0:
        blockers.append(
            "ZERO_CI_RUNS: repository declares PR workflows "
            f"({', '.join(w['name'] for w in pr_workflows)}) but zero checks reported on {head_sha[:8] or 'HEAD'}"
        )
    elif pr_workflows and len(pending) == 0:
        missing_wfs: list[str] = []
        for wf in pr_workflows:
            if wf["has_path_filter"]:
                continue
            candidates = {wf["name"].lower(), *(jn.lower() for jn in wf["job_names"])}
            if not any(c in reported_names for c in candidates):
                missing_wfs.append(wf["name"])
        if missing_wfs:
            blockers.append(
                "MISSING_WORKFLOW_RUN: unconditional pull_request workflow(s) missing from rollup: "
                + ", ".join(missing_wfs)
            )

    if merge_state == "BEHIND" and require_up_to_date:
        warnings.append("BRANCH_BEHIND_BASE: branch requires update/rebase before clean merge")

    if len(action_required) > 0:
        blockers.append(f"ACTION_REQUIRED: {', '.join(action_required)}")
    if len(failed) > 0:
        blockers.append(f"FAILED_CHECKS: {', '.join(failed)}")
    if len(pending) > 0:
        blockers.append(f"PENDING_CHECKS: {', '.join(pending)}")

    if merge_state == "BLOCKED" and len(pending) == 0:
        blockers.append("BLOCKED_BY_BRANCH_PROTECTION: GitHub mergeStateStatus is BLOCKED")

    # Strict exit decision priority: conflicts/grill > hard fails/draft > pending/wait > ready.
    has_conflict = mergeable == "CONFLICTING" or merge_state == "DIRTY"
    has_drift = any(b.startswith("HEAD_SHA_DRIFT") for b in blockers)
    has_non_default = any(b.startswith("NON_DEFAULT_BASE") for b in blockers)
    has_zero_runs = any(b.startswith("ZERO_CI_RUNS") for b in blockers)
    has_missing_wf = any(b.startswith("MISSING_WORKFLOW_RUN") for b in blockers)
    has_blocked = any(b.startswith("BLOCKED_BY_BRANCH_PROTECTION") for b in blockers)
    is_draft = bool(pr.get("isDraft", False))

    if has_conflict or len(action_required) > 0 or review_decision == "CHANGES_REQUESTED":
        verdict = "GRILL_CONFLICTS"
        exit_code = 4
    elif is_draft:
        verdict = "KEEP_IN_DRAFT"
        exit_code = 3
        blockers.append("PR_IS_DRAFT: PR is marked Draft and cannot merge without ready transition.")
    elif len(failed) > 0 or has_non_default or has_zero_runs or has_missing_wf or has_blocked:
        verdict = "CONVERT_TO_DRAFT"
        exit_code = 3
    elif has_drift or len(pending) > 0 or (merge_state == "BEHIND" and require_up_to_date):
        verdict = "WAIT_CI"
        exit_code = 2
    else:
        verdict = "ALLOW_MERGE"
        exit_code = 0

    return {
        "pr_number": pr.get("number"),
        "head_sha": head_sha,
        "verdict": verdict,
        "exit_code": exit_code,
        "counts": {
            "passed": len(passed),
            "pending": len(pending),
            "failed": len(failed),
            "action_required": len(action_required),
            "skipped": len(skipped),
        },
        "passed": passed,
        "pending": pending,
        "failed": failed,
        "action_required": action_required,
        "skipped": skipped,
        "blockers": blockers,
        "warnings": warnings,
    }


def cmd_ci_lock(args: argparse.Namespace) -> int:
    if args.repo and args.pr and not args.pr_json:
        fields = (
            "number,title,body,author,isDraft,baseRefName,headRefName,headRefOid,"
            "mergeable,mergeStateStatus,statusCheckRollup,reviewDecision,files,commits,url"
        )
        rc, out, err = run_cmd(["gh", "pr", "view", str(args.pr), "-R", args.repo, "--json", fields])
        if rc != 0:
            sys.stderr.write(f"Failed to query gh pr view: {err.strip()}\n")
            return 1
        pr_obj = json.loads(out)
    else:
        pr_obj = load_json_source(args.pr_json)

    wf_dir = Path(args.workflows_dir) if args.workflows_dir else None
    res = evaluate_ci_lock(
        pr_obj,
        expected_head_sha=args.expected_head_sha,
        workflows_dir=wf_dir,
        default_branch=args.default_branch,
        require_up_to_date=not args.allow_behind,
        ban_trailers=args.ban_trailers,
    )
    print(json.dumps(res, indent=2))
    return res["exit_code"]


def cmd_evaluate(args: argparse.Namespace) -> int:
    if args.repo and args.pr and not args.pr_json:
        fields = (
            "number,title,body,author,isDraft,baseRefName,headRefName,headRefOid,"
            "mergeable,mergeStateStatus,statusCheckRollup,reviewDecision,files,commits,url"
        )
        rc, out, err = run_cmd(["gh", "pr", "view", str(args.pr), "-R", args.repo, "--json", fields])
        if rc != 0:
            sys.stderr.write(f"Failed to query gh pr view: {err.strip()}\n")
            return 1
        pr_obj = json.loads(out)
    else:
        pr_obj = load_json_source(args.pr_json)

    if args.diff_file:
        diff_text = (
            sys.stdin.read()
            if args.diff_file == "-"
            else read_text_auto(args.diff_file, replace_errors=True)
        )
        diff_scan = scan_diff_text(diff_text, ban_trailers=args.ban_trailers)
    elif args.base and args.head:
        rc, out, err = run_cmd(["git", "diff", "--no-color", "-U3", f"{args.base}...{args.head}"])
        if rc != 0:
            sys.stderr.write(f"git diff failed: {err.strip()}\n")
            return 1
        diff_scan = scan_diff_text(out, ban_trailers=args.ban_trailers)
    else:
        diff_scan = {
            "safety": "SAFE",
            "is_empty_diff": False,
            "files_changed": extract_file_paths(pr_obj),
            "binary_files": [],
            "additions": 0,
            "deletions": 0,
            "findings": [],
            "counts": {"critical": 0, "high": 0, "medium": 0},
        }

    wf_dir = Path(args.workflows_dir) if args.workflows_dir else None
    ci_lock = evaluate_ci_lock(
        pr_obj,
        expected_head_sha=args.expected_head_sha,
        workflows_dir=wf_dir,
        default_branch=args.default_branch,
        require_up_to_date=not args.allow_behind,
        ban_trailers=args.ban_trailers,
    )

    safety = diff_scan["safety"]
    if any(b.startswith("COMMIT_TRAILER_POLICY") for b in ci_lock["blockers"]) and safety == "SAFE":
        safety = "UNSAFE"

    # Evaluate Productivity independently from Safety.
    productivity = "PRODUCTIVE"
    productivity_reasons: list[str] = []
    if args.superseded_by:
        productivity = "STALE_OR_REDUNDANT"
        productivity_reasons.append(f"Superseded on main by {args.superseded_by}.")
    elif args.duplicate_of:
        productivity = "STALE_OR_REDUNDANT"
        productivity_reasons.append(f"Duplicates open/merged PR #{args.duplicate_of}.")
    elif diff_scan["is_empty_diff"]:
        productivity = "STALE_OR_REDUNDANT"
        productivity_reasons.append("Diff contains zero net file, line, or binary changes against target branch.")
    elif any(f["code"] == "VERSION_DOWNGRADE" for f in diff_scan["findings"]):
        productivity = "NET_NEGATIVE"
        productivity_reasons.append("Reverts manifest SemVer version backward relative to target branch.")
    elif args.net_negative_reason:
        productivity = "NET_NEGATIVE"
        productivity_reasons.append(args.net_negative_reason)

    pr_num_raw = pr_obj.get("number")
    pr_num = int(pr_num_raw) if pr_num_raw is not None else 0
    is_draft = bool(pr_obj.get("isDraft", False))
    repo_flag = f" -R {args.repo}" if args.repo else ""
    cmds: list[str] = []

    if safety in {"UNSAFE", "CATASTROPHIC"} or productivity in {"STALE_OR_REDUNDANT", "NET_NEGATIVE"}:
        final_action = "KEEP_IN_DRAFT" if is_draft else "CONVERT_TO_DRAFT"
        exit_code = 3
        if not is_draft:
            cmds.append(f"gh pr merge {pr_num} --disable-auto{repo_flag}")
            cmds.append(f"gh pr ready {pr_num} --undo{repo_flag}")
        cmds.append(f"gh pr comment {pr_num} --body-file review.md{repo_flag}")
    elif ci_lock["verdict"] == "GRILL_CONFLICTS":
        final_action = "GRILL_CONFLICTS"
        exit_code = 4
    elif ci_lock["verdict"] in {"CONVERT_TO_DRAFT", "KEEP_IN_DRAFT"}:
        final_action = "KEEP_IN_DRAFT" if is_draft else "CONVERT_TO_DRAFT"
        exit_code = 3
        if not is_draft:
            cmds.append(f"gh pr merge {pr_num} --disable-auto{repo_flag}")
            cmds.append(f"gh pr ready {pr_num} --undo{repo_flag}")
        cmds.append(f"gh pr comment {pr_num} --body-file review.md{repo_flag}")
    elif ci_lock["verdict"] == "WAIT_CI":
        final_action = (
            "REAUDIT_SHA_DRIFT"
            if any(b.startswith("HEAD_SHA_DRIFT") for b in ci_lock["blockers"])
            else "WAIT_CI"
        )
        exit_code = 2
        cmds.append(f"gh pr checks {pr_num}{repo_flag} --watch")
    else:
        if args.mode == "audit":
            final_action = "AUDIT_APPROVED"
            cmds.append(f"gh pr comment {pr_num} --body-file review.md{repo_flag}")
        else:
            final_action = "MERGE_READY"
            method_flag = f"--{args.merge_method}"
            cmds.append(f"gh pr comment {pr_num} --body-file review.md{repo_flag}")
            cmds.append(f"gh pr merge {pr_num} {method_flag}{repo_flag}")
        exit_code = 0

    output = {
        "pr_number": pr_num,
        "head_sha": ci_lock["head_sha"],
        "mode": args.mode,
        "safety": safety,
        "productivity": productivity,
        "productivity_reasons": productivity_reasons,
        "ci_verdict": ci_lock["verdict"],
        "final_action": final_action,
        "exit_code": exit_code,
        "recommended_commands": cmds,
        "diff_summary": {
            "files": len(diff_scan["files_changed"]),
            "additions": diff_scan["additions"],
            "deletions": diff_scan["deletions"],
            "findings": diff_scan["findings"],
        },
        "ci_lock": ci_lock,
    }
    print(json.dumps(output, indent=2))
    return exit_code


def strip_markdown_code(text: str) -> str:
    without_fenced = re.sub(
        r"```[\s\S]*?```",
        lambda m: "\n" * m.group(0).count("\n"),
        text,
    )
    return re.sub(r"`[^`\n]+`", " ", without_fenced)


def check_comment_text(raw_text: str) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    lines = raw_text.splitlines()
    code_prose_lines = strip_markdown_code(raw_text).splitlines()

    for line_no, line in enumerate(lines, start=1):
        if "\u2014" in line:
            issues.append({"line": line_no, "code": "EM_DASH", "detail": "Contains em dash U+2014."})
        if "\u2013" in line:
            issues.append({"line": line_no, "code": "EN_DASH", "detail": "Contains en dash U+2013."})
        if any(q in line for q in ("\u201c", "\u201d", "\u2018", "\u2019")):
            issues.append({"line": line_no, "code": "CURLY_QUOTE", "detail": "Contains curly typography quotes."})
        if any(ord(ch) in TROJAN_CODEPOINTS for ch in line):
            issues.append({"line": line_no, "code": "INVISIBLE_UNICODE", "detail": "Contains zero-width or bidi char."})
        if LOCAL_PATH_LEAK_RE.search(line):
            issues.append({"line": line_no, "code": "LOCAL_PATH_LEAK", "detail": "Contains host user home path."})
        for rule_label, detector_re in REDACTION_DETECTORS:
            if detector_re.search(line):
                issues.append({"line": line_no, "code": "SECRET_EXPOSURE", "detail": f"Contains {rule_label}."})

    for line_no, prose_line in enumerate(code_prose_lines, start=1):
        if re.search(r"(?<=\S)\s+--\s+(?=\S)", prose_line):
            issues.append({"line": line_no, "code": "SPACED_DOUBLE_HYPHEN", "detail": "Contains spaced ' -- ' dash."})
        for label, fill_re in CHATBOT_FILLER_PATTERNS:
            if fill_re.search(prose_line):
                issues.append({"line": line_no, "code": "CHATBOT_FILLER", "detail": label})
        words = re.findall(r"\b[a-z]+\b", prose_line.lower())
        hits = sorted(set(w for w in words if w in PROSE_BANNED_WORDS))
        if hits:
            issues.append(
                {
                    "line": line_no,
                    "code": "AI_SLOP_WORD",
                    "detail": f"Avoid overused AI word(s): {', '.join(hits)}",
                }
            )

    return issues


def cmd_check_comment(args: argparse.Namespace) -> int:
    text = sys.stdin.read() if args.file == "-" else read_text_auto(args.file, replace_errors=True)
    issues = check_comment_text(text)
    if args.json:
        print(json.dumps({"clean": len(issues) == 0, "issues": issues}, indent=2))
    else:
        if not issues:
            print("Comment prose check passed (0 issues).")
        else:
            for item in issues:
                print(f"line {item['line']} [{item['code']}]: {item['detail']}")
    return 0 if not issues else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pr_pilot.py",
        description="Deterministic PR queue triage, supply-chain scan, head-SHA CI lock, Dual Safety+Productivity evaluation, and comment filter.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_triage = sub.add_parser("triage", help="Sort open PR queue by provenance, dependencies, and conflict overlaps.")
    p_triage.add_argument("--input", help="Path to JSON array of PR objects (or '-' for stdin).")
    p_triage.add_argument("--repo", help="GitHub OWNER/REPO to query via gh pr list.")
    p_triage.add_argument("--default-branch", default="main", help="Repository default branch (default: main).")
    p_triage.set_defaults(func=cmd_triage)

    p_scan = sub.add_parser("scan-diff", help="Inspect unified diff for workflow poisoning, Bidi chars, secret leaks, downgrades, and deleted guards.")
    p_scan.add_argument("--diff-file", help="Path to unified diff file (or '-' for stdin).")
    p_scan.add_argument("--base", help="Base git ref for git diff <base>...<head>.")
    p_scan.add_argument("--head", help="Head git ref for git diff <base>...<head>.")
    p_scan.add_argument("--ban-trailers", action="store_true", help="Flag added Co-authored-by attribution lines.")
    p_scan.set_defaults(func=cmd_scan_diff)

    p_ci = sub.add_parser("ci-lock", help="Verify exact headRefOid CI completeness against statusCheckRollup and workflows.")
    p_ci.add_argument("--pr-json", help="Path to JSON object from gh pr view (or '-' for stdin).")
    p_ci.add_argument("--repo", help="GitHub OWNER/REPO to query via gh pr view.")
    p_ci.add_argument("--pr", type=int, help="PR number when querying --repo.")
    p_ci.add_argument("--expected-head-sha", help="Head commit SHA recorded when code audit began.")
    p_ci.add_argument("--workflows-dir", help="Path to .github/workflows to detect zero-CI bypasses.")
    p_ci.add_argument("--default-branch", default="main", help="Expected target branch (default: main).")
    p_ci.add_argument("--allow-behind", action="store_true", help="Do not block WAIT_CI when branch is BEHIND.")
    p_ci.add_argument("--ban-trailers", action="store_true", help="Fail CI lock if commits carry Co-authored-by trailers.")
    p_ci.set_defaults(func=cmd_ci_lock)

    p_eval = sub.add_parser("evaluate", help="Run combined Safety + Productivity + CI Lock evaluation.")
    p_eval.add_argument("--pr-json", help="Path to JSON object from gh pr view (or '-' for stdin).")
    p_eval.add_argument("--repo", help="GitHub OWNER/REPO to query via gh pr view and format CLI commands.")
    p_eval.add_argument("--pr", type=int, help="PR number when querying --repo.")
    p_eval.add_argument("--diff-file", help="Optional unified diff file (or '-' for stdin).")
    p_eval.add_argument("--base", help="Base git ref if diffing locally.")
    p_eval.add_argument("--head", help="Head git ref if diffing locally.")
    p_eval.add_argument("--expected-head-sha", help="Head commit SHA recorded when audit started.")
    p_eval.add_argument("--workflows-dir", help="Path to .github/workflows.")
    p_eval.add_argument("--default-branch", default="main", help="Expected target branch (default: main).")
    p_eval.add_argument("--allow-behind", action="store_true", help="Allow BEHIND branches in CI lock.")
    p_eval.add_argument("--ban-trailers", action="store_true", help="Enforce zero Co-authored-by trailers.")
    p_eval.add_argument("--superseded-by", help="Evidence ref/commit showing PR changes are already on main.")
    p_eval.add_argument("--duplicate-of", type=int, help="PR number duplicated by this PR.")
    p_eval.add_argument("--net-negative-reason", help="Explicit reason PR causes negative productivity.")
    p_eval.add_argument("--mode", choices=["audit", "merge"], default="audit", help="Operation mode.")
    p_eval.add_argument("--merge-method", choices=["squash", "merge", "rebase"], default="squash")
    p_eval.set_defaults(func=cmd_evaluate)

    p_check = sub.add_parser("check-comment", help="Lint PR review or Draft comments for anti-slop prose and REDACT-01 secrets.")
    p_check.add_argument("file", help="Markdown comment file path (or '-' for stdin).")
    p_check.add_argument("--json", action="store_true", help="Emit JSON findings.")
    p_check.set_defaults(func=cmd_check_comment)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())

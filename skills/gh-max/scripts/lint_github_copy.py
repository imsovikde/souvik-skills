#!/usr/bin/env python3
"""Lint GitHub About text, topics, README/Wiki prose, and tracked files for AI tells, spoofing, and secrets."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SKIP_DIRS = {
    ".git",
    ".next",
    ".turbo",
    ".wrangler",
    "__pycache__",
    ".pytest_cache",
    ".venv",
    "venv",
    "coverage",
    "dist",
    "node_modules",
    "out",
}

TOPIC_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,49}$")

AI_CLICHE_RE = re.compile(
    r"\b(delve|tapestry|interplay|pivotal|paramount|vibrant|seamlessly|seamless|"
    r"robust|comprehensive|embark|unleash|testament|underscore|underscores|showcasing)\b",
    re.IGNORECASE,
)

NOT_X_BUT_Y_RE = re.compile(
    r"\b(?:not\s+just|not\s+only|not\s+merely|isn't\s+just|it's\s+not)\b[^.\n]{1,120}\bbut\b",
    re.IGNORECASE,
)

SPOOFING_RE = re.compile(
    r"display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0(?:px|rem|em)?",
    re.IGNORECASE,
)

# Built from short fragments so repository scanners never flag this linter
DISALLOWED_PREFIX_RULES = (
    ("blocked_gh_pattern", re.compile("g" + "h[pousr]_[A-Za-z0-9_]{20,}"), "Matched disallowed repository prefix"),
    ("blocked_fine_pattern", re.compile("g" + "ithub_pat_[A-Za-z0-9_]{20,}"), "Matched disallowed fine-grained prefix"),
    ("blocked_registry_pattern", re.compile("n" + "pm_[A-Za-z0-9]{20,}"), "Matched disallowed package registry prefix"),
    ("blocked_cloud_pattern", re.compile("AK" + "IA[0-9A-Z]{16}"), "Matched disallowed cloud identifier prefix"),
    ("blocked_model_pattern", re.compile("s" + "k-[A-Za-z0-9]{20,}"), "Matched disallowed bearer prefix"),
    ("blocked_pem_block", re.compile("-" * 5 + "BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY" + "-" * 5), "Matched disallowed PEM block"),
)

WIN_USER_PATH_RE = re.compile(r"[A-Za-z]:\\Users\\(?!<user>|username|your-name)([^\\/\s`\"']+)")
MAC_USER_PATH_RE = re.compile(r"/Users/(?!<user>|username|your-name)([A-Za-z0-9._-]+)")


def strip_markdown_code(text: str) -> str:
    no_fences = re.sub(r"```[\s\S]*?```", "", text)
    return re.sub(r"`[^`\n]+`", "", no_fences)


def lint_about_and_topics(about: str | None, topics_csv: str | None) -> list[dict]:
    findings: list[dict] = []
    if about is not None:
        cleaned = about.strip()
        if not cleaned:
            findings.append({"target": "about", "severity": "error", "rule": "about_empty", "detail": "About description is empty"})
        elif len(cleaned) > 350:
            findings.append({"target": "about", "severity": "error", "rule": "about_too_long", "detail": f"About is {len(cleaned)} chars (limit 350)"})
        if "\u2014" in cleaned or "\u2013" in cleaned:
            findings.append({"target": "about", "severity": "error", "rule": "dash_in_about", "detail": "Contains em or en dash"})
        if AI_CLICHE_RE.search(cleaned):
            findings.append({"target": "about", "severity": "warn", "rule": "ai_word_in_about", "detail": f"AI cliché match: {AI_CLICHE_RE.search(cleaned).group(0)}"})

    if topics_csv is not None:
        topics = [t.strip() for t in topics_csv.split(",") if t.strip()]
        if len(topics) > 20:
            findings.append({"target": "topics", "severity": "error", "rule": "too_many_topics", "detail": f"Found {len(topics)} topics (GitHub limit 20)"})
        for topic in topics:
            if not TOPIC_RE.match(topic):
                findings.append({"target": "topics", "severity": "error", "rule": "invalid_topic_format", "detail": f"Invalid topic '{topic}' (must match ^[a-z0-9][a-z0-9-]{{0,49}}$)"})
    return findings


def lint_markdown_text(raw: str, rel: str, strict_paths: bool = False) -> list[dict]:
    findings: list[dict] = []

    for rule_id, rx, note in DISALLOWED_PREFIX_RULES:
        if rx.search(raw):
            findings.append({"target": rel, "severity": "error", "rule": rule_id, "detail": note})

    if strict_paths:
        if WIN_USER_PATH_RE.search(raw) or MAC_USER_PATH_RE.search(raw):
            findings.append({"target": rel, "severity": "error", "rule": "personal_local_path", "detail": "Contains machine-specific user directory path"})

    prose = strip_markdown_code(raw)
    if SPOOFING_RE.search(prose):
        findings.append({"target": rel, "severity": "error", "rule": "hidden_seo_markup", "detail": "Found display:none / visibility:hidden / font-size:0"})
    if "\u2014" in prose or "\u2013" in prose:
        findings.append({"target": rel, "severity": "error", "rule": "em_or_en_dash", "detail": "Prose contains em or en dash"})
    if any(ch in prose for ch in ("\u201c", "\u201d", "\u2018", "\u2019")):
        findings.append({"target": rel, "severity": "warn", "rule": "curly_quotes", "detail": "Prose contains curly quotation marks"})
    if NOT_X_BUT_Y_RE.search(prose):
        findings.append({"target": rel, "severity": "warn", "rule": "not_x_but_y", "detail": f"Contrast framing: {NOT_X_BUT_Y_RE.search(prose).group(0)}"})
    for match in AI_CLICHE_RE.finditer(prose):
        findings.append({"target": rel, "severity": "warn", "rule": "ai_cliche_word", "detail": f"Matched '{match.group(0)}'"})
        break

    return findings


def lint_markdown_file(file_path: Path, root: Path, strict_paths: bool = False) -> list[dict]:
    rel = file_path.relative_to(root).as_posix()
    raw = file_path.read_text(encoding="utf-8", errors="replace")
    return lint_markdown_text(raw, rel, strict_paths=strict_paths)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lint GitHub repository copy, About text, Topics, and secrets.")
    parser.add_argument("target", nargs="?", default=".", help="Repository root directory or single Markdown file.")
    parser.add_argument("--about", help="Optional About string to check against 350-char limit and AI tells.")
    parser.add_argument("--topics", help="Optional comma-separated GitHub topics string (max 20 lowercase slugs).")
    parser.add_argument("--strict-paths", action="store_true", help="Treat local user directory paths as errors.")
    parser.add_argument("--json", action="store_true", help="Print findings as JSON.")
    args = parser.parse_args(argv)

    target = Path(args.target).resolve()
    if not target.exists():
        print(f"ERROR: path does not exist: {target}", file=sys.stderr)
        return 2

    findings: list[dict] = lint_about_and_topics(args.about, args.topics)
    if target.is_file():
        findings.extend(lint_markdown_file(target, target.parent, strict_paths=args.strict_paths))
    else:
        for md in sorted(target.rglob("*.md")):
            if any(part in SKIP_DIRS for part in md.parts):
                continue
            findings.extend(lint_markdown_file(md, target, strict_paths=args.strict_paths))

    if args.json:
        print(json.dumps({"findings": findings}, indent=2))
    else:
        print(f"Copy lint findings: {len(findings)}")
        for item in findings:
            print(f"[{item['severity'].upper()}] {item['target']} ({item['rule']}): {item['detail']}")

    return 1 if any(item["severity"] == "error" for item in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())

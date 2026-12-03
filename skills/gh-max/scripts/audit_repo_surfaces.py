#!/usr/bin/env python3
"""Audit a local GitHub repository across Code, AEO, Community, Agents, Actions, Security, and Wiki surfaces."""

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

SOCIAL_PREVIEW_CANDIDATES = (
    "social-preview.png",
    ".github/social-preview.png",
    "assets/social-preview.png",
    "public/og-image.png",
    "docs/social-preview.png",
    "og-image.png",
)


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def find_ci_file(root: Path, *names: str) -> Path | None:
    for rel in names:
        candidate = root / rel
        if candidate.is_file():
            return candidate
    return None


def check_readme(root: Path) -> list[dict]:
    readme = find_ci_file(root, "README.md", "readme.md", "README.MD")
    if not readme:
        return [{"id": "readme_exists", "surface": "Code & AEO", "status": "fail", "detail": "README.md missing"}]

    text = read_text(readme)
    lead_window = "\n".join(text.splitlines()[:45])
    has_h1 = bool(re.search(r"(?m)^#\s+\S+|<h1\b[^>]*>.*?</h1>", lead_window))
    has_summary_quote = bool(re.search(r"(?m)^>\s+.{20,}", lead_window))
    question_h2s = re.findall(r"(?m)^##\s+.+\?\s*$", text)
    has_code_fence = "```" in text
    has_dark = "prefers-color-scheme: dark" in text or "#gh-dark-mode-only" in text
    has_light = "prefers-color-scheme: light" in text or "#gh-light-mode-only" in text
    dual_theme_ok = has_dark and has_light
    img_badges = re.findall(r"img\.shields\.io|github\.com/.+/badge\.svg", text)
    badge_count_ok = len(img_badges) <= 8

    return [
        {
            "id": "readme_answer_lead",
            "surface": "Code & AEO",
            "status": "pass" if (has_h1 and has_summary_quote) else "warn",
            "detail": f"H1={'yes' if has_h1 else 'no'}, answer-first blockquote={'yes' if has_summary_quote else 'no'}",
        },
        {
            "id": "readme_question_h2",
            "surface": "Code & AEO",
            "status": "pass" if len(question_h2s) >= 2 else "warn",
            "detail": f"Found {len(question_h2s)} question H2 headings (target >= 2)",
        },
        {
            "id": "readme_dual_theme_visual",
            "surface": "Code & AEO",
            "status": "pass" if dual_theme_ok else "warn",
            "detail": "Dual-theme light/dark hero markup present" if dual_theme_ok else "Missing paired dark/light theme hero markup",
        },
        {
            "id": "readme_runnable_examples",
            "surface": "Code & AEO",
            "status": "pass" if has_code_fence else "warn",
            "detail": "Contains fenced code block" if has_code_fence else "No fenced code examples found",
        },
        {
            "id": "readme_badge_restraint",
            "surface": "Code & AEO",
            "status": "pass" if badge_count_ok else "warn",
            "detail": f"Badge count={len(img_badges)} (recommended <= 8)",
        },
    ]


def check_aeo_feeds(root: Path) -> list[dict]:
    results = []
    llms = root / "llms.txt"
    llms_full = root / "llms-full.txt"
    results.append({
        "id": "llms_txt",
        "surface": "Code & AEO",
        "status": "pass" if llms.is_file() else "fail",
        "detail": "llms.txt present" if llms.is_file() else "llms.txt missing at repository root",
    })
    results.append({
        "id": "llms_full_txt",
        "surface": "Code & AEO",
        "status": "pass" if llms_full.is_file() else "warn",
        "detail": "llms-full.txt present" if llms_full.is_file() else "llms-full.txt missing at repository root",
    })
    public_dir = root / "public"
    if public_dir.is_dir():
        pub_llms = public_dir / "llms.txt"
        parity = llms.is_file() and pub_llms.is_file() and read_text(llms) == read_text(pub_llms)
        results.append({
            "id": "public_llms_parity",
            "surface": "Code & AEO",
            "status": "pass" if parity else "warn",
            "detail": "public/llms.txt matches llms.txt" if parity else "public/ exists without matching public/llms.txt",
        })
    return results


def check_community_and_legal(root: Path) -> list[dict]:
    results = []
    license_file = find_ci_file(root, "LICENSE", "LICENSE.md", "LICENSE.txt")
    if not license_file:
        results.append({"id": "license_file", "surface": "Legal & Citation", "status": "fail", "detail": "LICENSE missing"})
    else:
        first_line = read_text(license_file).lstrip().splitlines()[0] if read_text(license_file).strip() else ""
        tampered = first_line.startswith("# ") and "license" not in first_line.lower()
        results.append({
            "id": "license_file",
            "surface": "Legal & Citation",
            "status": "warn" if tampered else "pass",
            "detail": "Custom markdown heading may confuse GitHub licensee" if tampered else f"{license_file.name} present",
        })

    citation = root / "CITATION.cff"
    cit_ok = citation.is_file() and "cff-version:" in read_text(citation)
    results.append({
        "id": "citation_cff",
        "surface": "Legal & Citation",
        "status": "pass" if cit_ok else "warn",
        "detail": "CITATION.cff (1.2.0) present" if cit_ok else "CITATION.cff missing (Cite this repository disabled)",
    })

    funding = find_ci_file(root, ".github/FUNDING.yml", ".github/funding.yml", "FUNDING.yml")
    results.append({
        "id": "funding_yml",
        "surface": "Legal & Citation",
        "status": "pass" if funding else "warn",
        "detail": f"{funding.relative_to(root).as_posix()} present" if funding else ".github/FUNDING.yml missing",
    })

    for key, paths in (
        ("code_of_conduct", ("CODE_OF_CONDUCT.md", ".github/CODE_OF_CONDUCT.md")),
        ("contributing", ("CONTRIBUTING.md", ".github/CONTRIBUTING.md")),
        ("security_policy", ("SECURITY.md", ".github/SECURITY.md")),
        ("support", ("SUPPORT.md", ".github/SUPPORT.md")),
        ("codeowners", (".github/CODEOWNERS", "CODEOWNERS")),
    ):
        found = find_ci_file(root, *paths)
        results.append({
            "id": key,
            "surface": "Community Health",
            "status": "pass" if found else "warn",
            "detail": f"{found.relative_to(root).as_posix()} present" if found else f"{paths[0]} missing",
        })
    return results


def check_templates_and_agents(root: Path) -> list[dict]:
    results = []
    issue_dir = root / ".github/ISSUE_TEMPLATE"
    yml_issues = list(issue_dir.glob("*.yml")) + list(issue_dir.glob("*.yaml")) if issue_dir.is_dir() else []
    non_config_forms = [p for p in yml_issues if p.name != "config.yml"]
    results.append({
        "id": "issue_forms",
        "surface": "Issues & PRs",
        "status": "pass" if non_config_forms else "warn",
        "detail": f"Found {len(non_config_forms)} YAML issue forms" if non_config_forms else "No YAML issue forms under .github/ISSUE_TEMPLATE/",
    })

    pr_tpl = find_ci_file(root, ".github/PULL_REQUEST_TEMPLATE.md", ".github/pull_request_template.md", "PULL_REQUEST_TEMPLATE.md")
    results.append({
        "id": "pr_template",
        "surface": "Issues & PRs",
        "status": "pass" if pr_tpl else "warn",
        "detail": f"{pr_tpl.relative_to(root).as_posix()} present" if pr_tpl else ".github/PULL_REQUEST_TEMPLATE.md missing",
    })

    copilot = root / ".github/copilot-instructions.md"
    agents_dir = root / ".github/agents"
    agent_profiles = list(agents_dir.glob("*.agent.md")) if agents_dir.is_dir() else []
    instructions_dir = root / ".github/instructions"
    scoped_instructions = list(instructions_dir.glob("*.instructions.md")) if instructions_dir.is_dir() else []

    results.append({
        "id": "copilot_instructions",
        "surface": "Agents",
        "status": "pass" if copilot.is_file() else "warn",
        "detail": ".github/copilot-instructions.md present" if copilot.is_file() else ".github/copilot-instructions.md missing",
    })
    results.append({
        "id": "copilot_agents_tab",
        "surface": "Agents",
        "status": "pass" if (agent_profiles or scoped_instructions) else "warn",
        "detail": f"Agents={len(agent_profiles)}, Scoped instructions={len(scoped_instructions)}",
    })
    return results


def check_actions_and_security(root: Path) -> list[dict]:
    results = []
    wf_dir = root / ".github/workflows"
    workflows = (list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml"))) if wf_dir.is_dir() else []
    results.append({
        "id": "workflows_present",
        "surface": "Actions & Security",
        "status": "pass" if workflows else "warn",
        "detail": f"Found {len(workflows)} workflow files",
    })

    combined = "\n".join(read_text(wf) for wf in workflows)
    has_codeql = "github/codeql-action" in combined
    has_dep_review = "actions/dependency-review-action" in combined
    has_permissions = all("permissions:" in read_text(wf) for wf in workflows) if workflows else False

    results.append({
        "id": "workflow_permissions",
        "surface": "Actions & Security",
        "status": "pass" if has_permissions else "warn",
        "detail": "All workflows declare permissions" if has_permissions else "One or more workflows omit explicit permissions block",
    })
    results.append({
        "id": "codeql_workflow",
        "surface": "Actions & Security",
        "status": "pass" if has_codeql else "warn",
        "detail": "CodeQL action referenced" if has_codeql else "No github/codeql-action workflow found",
    })
    results.append({
        "id": "dependency_review",
        "surface": "Actions & Security",
        "status": "pass" if has_dep_review else "warn",
        "detail": "Dependency review action referenced" if has_dep_review else "No dependency-review-action workflow found",
    })

    dep_bot = find_ci_file(root, ".github/dependabot.yml", ".github/dependabot.yaml")
    results.append({
        "id": "dependabot",
        "surface": "Actions & Security",
        "status": "pass" if dep_bot else "warn",
        "detail": ".github/dependabot.yml present" if dep_bot else ".github/dependabot.yml missing",
    })
    return results


def check_discussions_wiki_visuals(root: Path) -> list[dict]:
    results = []
    disc_dir = root / ".github/DISCUSSION_TEMPLATE"
    disc_forms = (list(disc_dir.glob("*.yml")) + list(disc_dir.glob("*.yaml"))) if disc_dir.is_dir() else []
    results.append({
        "id": "discussion_forms",
        "surface": "Discussions & Wiki",
        "status": "pass" if disc_forms else "warn",
        "detail": f"Found {len(disc_forms)} discussion templates" if disc_forms else "No .github/DISCUSSION_TEMPLATE/*.yml files",
    })

    wiki_home = find_ci_file(root, "docs/wiki/Home.md", "wiki/Home.md")
    results.append({
        "id": "wiki_mirror",
        "surface": "Discussions & Wiki",
        "status": "pass" if wiki_home else "warn",
        "detail": f"{wiki_home.relative_to(root).as_posix()} present" if wiki_home else "No docs/wiki/Home.md mirror found",
    })

    social_img = find_ci_file(root, *SOCIAL_PREVIEW_CANDIDATES)
    results.append({
        "id": "social_preview_asset",
        "surface": "Visuals",
        "status": "pass" if social_img else "warn",
        "detail": f"{social_img.relative_to(root).as_posix()} present" if social_img else "No social-preview.png or og-image.png asset found",
    })
    return results


def audit_repository(root: Path) -> dict:
    checks = []
    checks.extend(check_readme(root))
    checks.extend(check_aeo_feeds(root))
    checks.extend(check_community_and_legal(root))
    checks.extend(check_templates_and_agents(root))
    checks.extend(check_actions_and_security(root))
    checks.extend(check_discussions_wiki_visuals(root))

    passed = sum(1 for item in checks if item["status"] == "pass")
    warned = sum(1 for item in checks if item["status"] == "warn")
    failed = sum(1 for item in checks if item["status"] == "fail")
    return {
        "repository": str(root.resolve()),
        "summary": {
            "total": len(checks),
            "passed": passed,
            "warned": warned,
            "failed": failed,
        },
        "checks": checks,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit GitHub repository surfaces and AEO/security readiness.")
    parser.add_argument("repo_root", nargs="?", default=".", help="Path to repository root directory.")
    parser.add_argument("--json", action="store_true", help="Print JSON output.")
    parser.add_argument("--strict", action="store_true", help="Exit 1 on warnings as well as failures.")
    args = parser.parse_args(argv)

    root = Path(args.repo_root).resolve()
    if not root.is_dir():
        print(f"ERROR: directory does not exist: {root}", file=sys.stderr)
        return 2

    report = audit_repository(root)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        s = report["summary"]
        print(f"Repository: {report['repository']}")
        print(f"Summary: {s['passed']}/{s['total']} passed, {s['warned']} warnings, {s['failed']} failed\n")
        for item in report["checks"]:
            tag = item["status"].upper().ljust(4)
            print(f"[{tag}] {item['surface']} :: {item['id']} -> {item['detail']}")

    if report["summary"]["failed"] > 0:
        return 1
    if args.strict and report["summary"]["warned"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

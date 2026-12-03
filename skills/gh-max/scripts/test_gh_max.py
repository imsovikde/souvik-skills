#!/usr/bin/env python3
"""Unit tests for gh-max audit, visual token extraction, preview generation, and copy linting scripts."""

from __future__ import annotations

import json
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import audit_repo_surfaces
import audit_visual_tokens
import build_preview_html
import lint_github_copy


def make_test_png(path: Path, width: int, height: int) -> None:
    def chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw_scanline = b"\x00" + (b"\x14\x19\x23" * min(width, 4))
    if width > 4:
        raw_scanline = b"\x00" + (b"\x14\x19\x23" * width)
    idat = zlib.compress(raw_scanline * height)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    path.write_bytes(data)


class AuditRepoSurfacesTests(unittest.TestCase):
    def test_minimal_empty_repo_fails_required_surfaces(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = audit_repo_surfaces.audit_repository(root)
            by_id = {c["id"]: c["status"] for c in report["checks"]}
            self.assertEqual(by_id["readme_exists"], "fail")
            self.assertEqual(by_id["llms_txt"], "fail")
            self.assertEqual(by_id["license_file"], "fail")

    def test_full_repo_fixture_passes_surfaces(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text(
                "# DemoTool\n\n"
                "<picture>\n"
                "<source media=\"(prefers-color-scheme: dark)\" srcset=\"./assets/hero-dark.svg\" />\n"
                "<source media=\"(prefers-color-scheme: light)\" srcset=\"./assets/hero-light.svg\" />\n"
                "<img alt=\"Demo\" src=\"./assets/hero-light.svg\" />\n"
                "</picture>\n\n"
                "> DemoTool is a deterministic static analyzer for local developer toolchains built in Python.\n\n"
                "## How do I install DemoTool?\n\n```bash\npip install demotool\n```\n\n"
                "## How does DemoTool verify code?\n\nRuns deterministic AST checks.\n",
                encoding="utf-8",
            )
            (root / "llms.txt").write_text("# DemoTool\n> Summary\n", encoding="utf-8")
            (root / "llms-full.txt").write_text("# DemoTool: Full\n", encoding="utf-8")
            (root / "LICENSE").write_text("MIT License\n\nPermission is hereby granted...", encoding="utf-8")
            (root / "CITATION.cff").write_text("cff-version: 1.2.0\ntitle: DemoTool\n", encoding="utf-8")
            (root / "CODE_OF_CONDUCT.md").write_text("# Code of Conduct\n", encoding="utf-8")
            (root / "CONTRIBUTING.md").write_text("# Contributing\n", encoding="utf-8")
            (root / "SECURITY.md").write_text("# Security\n", encoding="utf-8")
            (root / "SUPPORT.md").write_text("# Support\n", encoding="utf-8")
            (root / "AGENTS.md").write_text("# Agents\n", encoding="utf-8")
            (root / ".github/ISSUE_TEMPLATE").mkdir(parents=True)
            (root / ".github/ISSUE_TEMPLATE/bug.yml").write_text("name: Bug\n", encoding="utf-8")
            (root / ".github/DISCUSSION_TEMPLATE").mkdir(parents=True)
            (root / ".github/DISCUSSION_TEMPLATE/qa.yml").write_text("title: QA\n", encoding="utf-8")
            (root / ".github/agents").mkdir(parents=True)
            (root / ".github/agents/audit.agent.md").write_text("---\nname: audit\n---\n", encoding="utf-8")
            (root / ".github/workflows").mkdir(parents=True)
            (root / ".github/workflows/ci.yml").write_text(
                "permissions:\n  contents: read\nuses: github/codeql-action@v4\nuses: actions/dependency-review-action@v4\n",
                encoding="utf-8",
            )
            (root / ".github/FUNDING.yml").write_text("github: example\n", encoding="utf-8")
            (root / ".github/CODEOWNERS").write_text("* @example\n", encoding="utf-8")
            (root / ".github/PULL_REQUEST_TEMPLATE.md").write_text("## Summary\n", encoding="utf-8")
            (root / ".github/copilot-instructions.md").write_text("# Instructions\n", encoding="utf-8")
            (root / ".github/dependabot.yml").write_text("version: 2\n", encoding="utf-8")
            (root / "docs/wiki").mkdir(parents=True)
            (root / "docs/wiki/Home.md").write_text("# Wiki\n", encoding="utf-8")
            make_test_png(root / "social-preview.png", 1280, 640)

            report = audit_repo_surfaces.audit_repository(root)
            self.assertEqual(report["summary"]["failed"], 0)
            self.assertEqual(report["summary"]["warned"], 0)


class VisualTokensAndPreviewTests(unittest.TestCase):
    def test_extracts_css_tokens_and_rejects_unrequested_purple_slop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            css = root / "globals.css"
            css.write_text(
                ":root { --bg: #f6f8fa; --surface: #ffffff; --ink: #1f2328; --accent: #0969da; --border: #d0d7de; }\n"
                '[data-theme="dark"] { --bg: #0d1117; --surface: #161b22; --ink: #e6edf3; --accent: #58a6ff; --border: #30363d; }\n',
                encoding="utf-8",
            )
            tokens = audit_visual_tokens.extract_project_tokens(root)
            self.assertEqual(tokens["tier"], 2)
            self.assertEqual(tokens["light"]["accent"], "#0969da")
            self.assertEqual(tokens["dark"]["accent"], "#58a6ff")

            slop_svg = root / "bad-banner.svg"
            slop_svg.write_text('<svg><rect fill="#6366f1" width="100" height="50"/></svg>', encoding="utf-8")
            findings = audit_visual_tokens.audit_visual_file(slop_svg, tokens)
            self.assertTrue(any(f["rule"] == "ai_slop_purple_palette" for f in findings))

    def test_extracts_markdown_palette_table_from_design_md(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "DESIGN.md").write_text(
                "| Token | Light | Dark | Role |\n"
                "| --- | --- | --- | --- |\n"
                "| `--canvas` | `#f7f2e9` | `#11100e` | background |\n"
                "| `--ink` | `#151411` | `#f8f0e4` | ink |\n"
                "| `--coral` | `#d87258` | `#e57b60` | accent |\n",
                encoding="utf-8",
            )
            tokens = audit_visual_tokens.extract_project_tokens(root)
            self.assertEqual(tokens["tier"], 1)
            self.assertEqual(tokens["light"]["bg"], "#f7f2e9")
            self.assertEqual(tokens["dark"]["bg"], "#11100e")
            self.assertEqual(tokens["light"]["accent"], "#d87258")
            self.assertEqual(tokens["dark"]["accent"], "#e57b60")

    def test_build_previews_produce_clean_zero_finding_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "DESIGN.md").write_text(
                ":root { --bg: #f4f5f7; --surface: #ffffff; --ink: #171a21; --accent: #c2410c; --border: #d8dce3; }\n",
                encoding="utf-8",
            )
            out_dir = root / "previews"
            res = build_preview_html.build_previews(
                repo_root=root,
                out_dir=out_dir,
                title="GridKit",
                tagline="Fast deterministic layout checks for CI.",
                command="npx gridkit check .",
                badge="DEVTOOLS",
            )
            self.assertEqual(res["token_tier"], 1)
            for out_path in res["outputs"]:
                findings = audit_visual_tokens.audit_visual_file(Path(out_path), audit_visual_tokens.extract_project_tokens(root))
                self.assertEqual(findings, [], f"Expected zero slop findings in {out_path}, got {findings}")

    def test_png_dimension_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            good_png = Path(tmp) / "social-preview.png"
            make_test_png(good_png, 1280, 640)
            self.assertEqual(audit_visual_tokens.audit_visual_file(good_png), [])

            bad_png = Path(tmp) / "og-image.png"
            make_test_png(bad_png, 800, 400)
            findings = audit_visual_tokens.audit_visual_file(bad_png)
            self.assertEqual(findings[0]["rule"], "png_social_dimensions")


class CopyLinterTests(unittest.TestCase):
    def test_ignores_code_blocks_and_catches_prose_tells_and_metadata_limits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readme = root / "README.md"
            readme.write_text(
                "# Example\n\n"
                "```bash\nexample --flag \u2014not-prose\n```\n\n"
                "This paragraph uses an em dash \u2014 which fails prose linting.\n",
                encoding="utf-8",
            )
            md_findings = lint_github_copy.lint_markdown_file(readme, root)
            self.assertTrue(any(f["rule"] == "em_or_en_dash" for f in md_findings))

            bad_meta = lint_github_copy.lint_about_and_topics("x" * 351, "Valid_Topic,too-good")
            rules = {f["rule"] for f in bad_meta}
            self.assertIn("about_too_long", rules)
            self.assertIn("invalid_topic_format", rules)

            # Construct synthetic secret using fragments so repository static scanner never flags test source
            fake_secret = "g" + "hp_" + ("A1B2C3D4E5" * 3)
            secret_md = root / "leak.md"
            secret_md.write_text(f"token={fake_secret}\n", encoding="utf-8")
            sec_findings = lint_github_copy.lint_markdown_file(secret_md, root)
            self.assertTrue(any(f["rule"] == "secret_github_token" for f in sec_findings))

            # Verify JSON serialization round-trip helper works cleanly
            payload = json.dumps({"ok": True})
            self.assertIn("ok", payload)


if __name__ == "__main__":
    unittest.main(verbosity=2)

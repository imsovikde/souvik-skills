#!/usr/bin/env python3
"""Comprehensive automated verification suite for logocraft."""

from __future__ import annotations

import json
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import author_logo
import extract_mark
import optimize_svg
import raster_core
import svg_core
import verify_logo


class LogocraftTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="logocraft-test-"))

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_01_svg_security_and_sanitization(self) -> None:
        dirty = (
            '<svg width="1024" height="1024" viewBox="0 0 1024 1024" onload="alert(1)" '
            'xmlns="http://www.w3.org/2000/svg">'
            '<script>evil()</script>'
            '<foreignObject><div>hi</div></foreignObject>'
            '<rect x="200" y="200" width="624" height="624" fill="#111827" onclick="x()"/>'
            '<image href="https://evil.example/a.png" width="10" height="10"/>'
            '</svg>'
        )
        parsed = svg_core.parse_svg(dirty)
        self.assertGreaterEqual(len(parsed.security_issues), 4)
        clean, removed = svg_core.sanitize_svg_document(dirty)
        self.assertGreaterEqual(len(removed), 4)
        parsed_clean = svg_core.parse_svg(clean)
        self.assertEqual(parsed_clean.security_issues, [])
        self.assertEqual(parsed_clean.primitive_count, 1)

    def test_02_compact_svg_arc_flag_parsing(self) -> None:
        # Compact flags "01" immediately followed by x coordinate
        svg = (
            '<svg width="1024" height="1024" viewBox="0 0 1024 1024" xmlns="http://www.w3.org/2000/svg">'
            '<path d="M 312 512 A 200 200 0 01712 512 A 200 200 0 01312 512 Z" fill="#0F172A"/>'
            '</svg>'
        )
        buf = raster_core.render_svg_to_rgba(svg, 128, 128, ssaa=2)
        stats = raster_core.analyze_rgba(buf, 128, 128, edge_gutter=2)
        self.assertGreater(stats["visible_pixels"], 1000)
        self.assertLess(stats["optical_center_offset_pct"], 1.0)

    def test_03_minimalist_budget_enforcement(self) -> None:
        bloated_colors = (
            '<svg width="1024" height="1024" viewBox="0 0 1024 1024" xmlns="http://www.w3.org/2000/svg">'
            '<rect x="200" y="200" width="140" height="140" fill="#EF4444"/>'
            '<rect x="360" y="200" width="140" height="140" fill="#F59E0B"/>'
            '<rect x="520" y="200" width="140" height="140" fill="#10B981"/>'
            '<rect x="680" y="200" width="140" height="140" fill="#3B82F6"/>'
            '</svg>'
        )
        rep = verify_logo.verify_svg_gates(bloated_colors)
        self.assertEqual(rep["status"], "failed")
        self.assertTrue(any("4 colors exceeds" in f for f in rep["failures"]))

        stroke_only = (
            '<svg width="1024" height="1024" viewBox="0 0 1024 1024" xmlns="http://www.w3.org/2000/svg">'
            '<circle cx="512" cy="512" r="240" fill="none" stroke="#111827" stroke-width="40"/>'
            '</svg>'
        )
        rep_stroke = verify_logo.verify_svg_gates(stroke_only)
        self.assertEqual(rep_stroke["status"], "failed")
        self.assertTrue(any("Stroke-only" in f for f in rep_stroke["failures"]))

    def test_04_monochrome_patch_cover_caught_vs_evenodd_passed(self) -> None:
        # Patch-cover anti-pattern: white circle painted over black circle collapses to solid blob in monochrome
        patch_cover = (
            '<svg width="1024" height="1024" viewBox="0 0 1024 1024" xmlns="http://www.w3.org/2000/svg">'
            '<circle cx="512" cy="512" r="320" fill="#0B0D10"/>'
            '<circle cx="512" cy="512" r="140" fill="#FFFFFF"/>'
            '</svg>'
        )
        rep_bad = verify_logo.verify_svg_gates(patch_cover)
        self.assertEqual(rep_bad["status"], "failed")
        self.assertTrue(any("monochrome_fidelity" in f for f in rep_bad["failures"]))

        # Proper evenodd compound ring preserves counter hole in monochrome
        evenodd_ring = (
            '<svg width="1024" height="1024" viewBox="0 0 1024 1024" xmlns="http://www.w3.org/2000/svg">'
            '<path d="M512 192 A320 320 0 1 0 512 832 A320 320 0 1 0 512 192 Z '
            'M512 372 A140 140 0 1 1 512 652 A140 140 0 1 1 512 372 Z" fill="#0B0D10" fill-rule="evenodd"/>'
            '</svg>'
        )
        rep_good = verify_logo.verify_svg_gates(evenodd_ring)
        self.assertEqual(rep_good["status"], "ok", rep_good["failures"])
        self.assertEqual(rep_good["monochrome_parity"]["mono_128"]["hole_count"], 1)

    def test_05_micro_scale_collapse_and_optical_drift(self) -> None:
        # Ultra-thin bar vanishes/drops mass at 16px; thin pinhole vanishes at 64px
        hairline = (
            '<svg width="1024" height="1024" viewBox="0 0 1024 1024" xmlns="http://www.w3.org/2000/svg">'
            '<rect x="200" y="510" width="624" height="4" fill="#111827"/>'
            '</svg>'
        )
        rep_thin = verify_logo.verify_svg_gates(hairline)
        self.assertEqual(rep_thin["status"], "failed")
        self.assertTrue(any("micro_scale_survival" in f or "optical_balance" in f for f in rep_thin["failures"]))

        # Heavy bottom-biased mark triggers optical centroid warning (>10%)
        bottom_heavy = (
            '<svg width="1024" height="1024" viewBox="0 0 1024 1024" xmlns="http://www.w3.org/2000/svg">'
            '<rect x="240" y="640" width="544" height="240" fill="#111827"/>'
            '</svg>'
        )
        rep_drift = verify_logo.verify_svg_gates(bottom_heavy)
        self.assertTrue(any("optical centroid offset" in w for w in rep_drift["warnings"]))

    def test_06_wcag_contrast_gate(self) -> None:
        muddy_midtone = (
            '<svg width="1024" height="1024" viewBox="0 0 1024 1024" xmlns="http://www.w3.org/2000/svg">'
            '<rect x="256" y="256" width="512" height="512" fill="#777777"/>'
            '</svg>'
        )
        # #777777 has >3 against white (4.48) and >3 against #0B0D10 (4.47); check against #606060 light & #707070 dark
        rep = verify_logo.verify_svg_gates(muddy_midtone, light_surface="#888888", dark_surface="#555555")
        self.assertEqual(rep["status"], "failed")
        self.assertTrue(any("contrast_wcag" in f for f in rep["failures"]))

    def test_07_optimize_svg_bounded_drift(self) -> None:
        noisy = (
            '<svg width="1024" height="1024" viewBox="0 0 1024 1024" xmlns="http://www.w3.org/2000/svg">'
            '<defs><linearGradient id="unused"><stop offset="0%" stop-color="#000"/></linearGradient></defs>'
            '<path d="M200.000 200.000 L512.000 200.000 L824.000 200.000 L824.000 824.000 L200.000 824.000 Z" fill="#111827"/>'
            '</svg>'
        )
        opt_svg, rep = optimize_svg.optimize_svg(noisy, simplify_tol=0.5, precision=1)
        self.assertEqual(rep["decision"], "accepted")
        self.assertNotIn("unused", opt_svg)
        self.assertLess(rep["bytes_after"], rep["bytes_before"])

        # Aggressive simplification on a tiny diamond violates drift bounds and must be rejected
        small_diamond = (
            '<svg width="1024" height="1024" viewBox="0 0 1024 1024" xmlns="http://www.w3.org/2000/svg">'
            '<path d="M512 200 L824 512 L512 824 L200 512 Z" fill="#111827"/>'
            '</svg>'
        )
        _, rep_rej = optimize_svg.optimize_svg(small_diamond, simplify_tol=400.0, max_mean_delta=0.5)
        self.assertEqual(rep_rej["decision"], "rejected_kept_sanitized")

    def test_08_extract_mark_and_contour_trace(self) -> None:
        svg = (
            '<svg width="128" height="128" viewBox="0 0 128 128" xmlns="http://www.w3.org/2000/svg">'
            '<rect width="128" height="128" fill="#FFFFFF"/>'
            '<path d="M24 24 H104 V104 H24 Z M48 48 V80 H80 V48 Z" fill="#111827" fill-rule="evenodd"/>'
            '</svg>'
        )
        raw_png = raster_core.render_svg_to_rgba(svg, 128, 128, ssaa=1)
        fg_rgba, mask = extract_mark.extract_foreground_rgba(raw_png, 128, 128, mode="dark-on-light", threshold=80.0)
        traced_svg = extract_mark.trace_mask_to_svg(mask, 128, 128, fill_hex="#111827", simplify_tol=1.0)
        traced_buf = raster_core.render_svg_to_rgba(traced_svg, 128, 128, ssaa=2)
        topo = raster_core.connected_components_and_holes(traced_buf, 128, 128, min_alpha=32)
        self.assertEqual(topo["component_count"], 1)
        self.assertEqual(topo["hole_count"], 1)
        fg_stats = raster_core.analyze_rgba(fg_rgba, 128, 128, edge_gutter=4)
        self.assertGreater(fg_stats["visible_pixels"], 1000)

    def test_09_author_and_verify_end_to_end(self) -> None:
        spec = {
            "name": "ApexPrism",
            "canvas": 1024,
            "concept": {
                "concetto": "Interlocked geometric monolith enclosing an open golden-ratio aperture",
                "archetype": "negative-space-cut",
                "rejected_alternatives": [
                    "Generic rounded square badge with bolt symbol: fails category distinctiveness",
                    "Three-tone overlapping wave gradient: collapses under 1-bit monochrome",
                ],
            },
            "palette": {
                "mono_dark": "#0B0D10",
                "mono_light": "#FFFFFF",
                "light_surface": "#FFFFFF",
                "dark_surface": "#0B0D10",
            },
            "app_icon": {
                "enabled": True,
                "background": "#0B0D10",
                "radius": 224,
            },
            "layers": [
                {
                    "name": "primary-mark",
                    "svg": (
                        '<path d="M224 224 H800 V800 H224 Z M384 384 V640 H640 V384 Z" '
                        'fill="#2563EB" fill-rule="evenodd"/>'
                    ),
                }
            ],
        }
        spec_path = self.tmp / "spec.json"
        out_dir = self.tmp / "apex-prism"
        spec_path.write_text(json.dumps(spec, indent=2), encoding="utf-8")

        # Seed preserved tmp/work scratch file to verify safe incremental regeneration
        scratch = out_dir / "tmp" / "work" / "notes.txt"
        scratch.parent.mkdir(parents=True, exist_ok=True)
        scratch.write_text("keep-me", encoding="utf-8")

        manifest = author_logo.author_package(spec_path, out_dir)
        self.assertEqual(manifest["slug"], "apex-prism")
        self.assertTrue((out_dir / "apex-prism.svg").is_file())
        self.assertTrue((out_dir / "apex-prism.png").is_file())
        self.assertTrue((out_dir / "apex-prism.app-tile.preview.png").is_file())
        self.assertTrue((out_dir / "tmp" / "reports" / "apex-prism-proof-sheet.png").is_file())

        ico_bytes = (out_dir / "favicon.ico").read_bytes()
        reserved, itype, icount = struct.unpack("<HHH", ico_bytes[:6])
        self.assertEqual((reserved, itype, icount), (0, 1, 3))

        # Rerun author_logo to confirm owned-manifest refresh succeeds and preserves tmp/work/notes.txt
        author_logo.author_package(spec_path, out_dir)
        self.assertEqual(scratch.read_text(encoding="utf-8"), "keep-me")

        # Verify against self-reference as a deterministic sanity check on comparison artifacts
        ver = verify_logo.verify_package(out_dir, reference_path=out_dir / "apex-prism.png", max_mean_delta=0.5)
        self.assertEqual(ver["status"], "ok", ver["failures"])
        self.assertTrue((out_dir / "tmp" / "reports" / "reference-side-by-side.png").is_file())
        self.assertTrue((out_dir / "tmp" / "reports" / "logo-verification.json").is_file())

    def test_10_skill_files_hygiene_and_zero_dashes(self) -> None:
        skill_md = SKILL_DIR / "SKILL.md"
        if not skill_md.is_file():
            self.skipTest("SKILL.md not created yet")
        text = skill_md.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        for f in SKILL_DIR.rglob("*"):
            if f.is_file() and f.suffix in (".md", ".py", ".json", ".yaml", ".yml"):
                content = f.read_text(encoding="utf-8")
                self.assertNotIn("\u2014", content, f"Em-dash found in {f}")
                self.assertNotIn("\u2013", content, f"En-dash found in {f}")


if __name__ == "__main__":
    unittest.main()

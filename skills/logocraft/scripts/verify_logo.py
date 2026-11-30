#!/usr/bin/env python3
"""Deterministic 9-gate verifier for logocraft SVG marks and logo delivery packages."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import raster_core
import svg_core


def verify_svg_gates(
    svg_text: str,
    *,
    max_colors: int = 3,
    max_primitives: int = 8,
    max_svg_bytes: int = 32768,
    max_commands_per_path: int = 120,
    allow_gradient: bool = False,
    allow_strokes: bool = False,
    light_surface: str = "#FFFFFF",
    dark_surface: str = "#0B0D10",
    edge_margin_required: bool = True,
) -> dict[str, Any]:
    """Run all deterministic vector, optical, scale, contrast, and monochrome checks on an SVG string."""
    failures: list[str] = []
    warnings: list[str] = []

    parsed = svg_core.parse_svg(svg_text)

    # Gate 1: SVG security & structural hygiene
    if parsed.security_issues:
        failures.extend(f"security: {msg}" for msg in parsed.security_issues)
    if parsed.has_text:
        failures.append("svg_hygiene: live <text> element found; outline typography to <path> for cross-machine portability")
    if not parsed.shapes:
        failures.append("svg_hygiene: SVG contains zero drawable vector shapes")

    # Gate 2: Minimalist budget
    svg_bytes = len(svg_text.encode("utf-8"))
    if svg_bytes > max_svg_bytes:
        failures.append(f"minimalist_budget: SVG size {svg_bytes}B exceeds {max_svg_bytes}B limit (avoid over-traced raster paths)")
    if parsed.primitive_count > max_primitives:
        failures.append(f"minimalist_budget: {parsed.primitive_count} primitives exceeds minimalist budget of {max_primitives}")
    if len(parsed.distinct_colors) > max_colors:
        failures.append(f"minimalist_budget: {len(parsed.distinct_colors)} colors exceeds {max_colors}-color economy limit")
    if parsed.gradients and not allow_gradient:
        warnings.append("minimalist_budget: gradient defs detected; confirm flat monochrome works before adding gradients")
    for mw in parsed.material_warnings:
        if "Stroke-only" in mw and not allow_strokes:
            failures.append(f"minimalist_budget: {mw}")
        elif "Partial opacity" in mw:
            warnings.append(f"minimalist_budget: {mw}")
        else:
            warnings.append(f"minimalist_budget: {mw}")

    # Gate 3: Geometry path audit
    for pm in parsed.path_metrics:
        if pm["command_count"] > max_commands_per_path:
            failures.append(
                f"geometry_quality: path[{pm['index']}] has {pm['command_count']} commands (limit {max_commands_per_path}); simplify curves"
            )
        if pm["line_ratio"] >= 0.8 and pm["line_command_count"] >= 16 and pm["curve_command_count"] == 0:
            warnings.append(
                f"geometry_quality: path[{pm['index']}] uses {pm['line_command_count']} line commands with 0 curves; inspect for stair-stepping"
            )
        if pm["micro_segments"] >= 8 or pm["micro_ratio"] >= 0.2:
            failures.append(
                f"geometry_quality: path[{pm['index']}] has {pm['micro_segments']} micro-segments ({pm['micro_ratio']*100:.1f}%); clean trace noise"
            )

    # Gate 4: Optical balance & canvas safe zone at 256x256
    buf_256 = raster_core.render_svg_to_rgba(svg_text, 256, 256, ssaa=2)
    stats_256 = raster_core.analyze_rgba(buf_256, 256, 256, edge_gutter=4)
    if stats_256["visible_pixels"] == 0:
        failures.append("optical_balance: rendered mark is blank")
    else:
        if edge_margin_required and stats_256["edge_visible_pixels"] > 0:
            failures.append(
                f"optical_balance: mark touches outer 4px safe margin ({stats_256['edge_visible_pixels']} edge pixels); add breathing room"
            )
        if stats_256["coverage_pct"] < 3.0:
            failures.append(f"optical_balance: mark visual mass too sparse ({stats_256['coverage_pct']}% < 3%)")
        elif stats_256["coverage_pct"] > 85.0:
            failures.append(f"optical_balance: mark overfills canvas ({stats_256['coverage_pct']}% > 85%)")
        if stats_256["optical_center_offset_pct"] > 10.0:
            warnings.append(
                f"optical_balance: optical centroid offset is {stats_256['optical_center_offset_pct']}% from center; verify intentional asymmetry"
            )

    topo_256 = raster_core.connected_components_and_holes(buf_256, 256, 256, min_alpha=32, min_component_pixels=4)

    # Gate 5: Micro-scale survival (64px, 32px, 16px)
    scale_reports: dict[str, Any] = {}
    base_mass = max(1e-6, stats_256["alpha_mass_pct"])
    for sz in (64, 32, 16):
        buf_s = raster_core.render_svg_to_rgba(svg_text, sz, sz, ssaa=4)
        st = raster_core.analyze_rgba(buf_s, sz, sz, edge_gutter=0)
        topo = raster_core.connected_components_and_holes(buf_s, sz, sz, min_alpha=24, min_component_pixels=1)
        retention = round(st["alpha_mass_pct"] / base_mass, 3) if stats_256["visible_pixels"] > 0 else 0.0
        scale_reports[f"{sz}px"] = {**st, **topo, "mass_retention_ratio": retention}
        if st["visible_pixels"] == 0:
            failures.append(f"micro_scale_survival: mark disappears completely at {sz}x{sz}")
        elif sz <= 32 and retention < 0.5:
            failures.append(
                f"micro_scale_survival: at {sz}x{sz} mark retains only {retention*100:.0f}% mass; strokes are too thin"
            )
        if sz == 64 and topo_256["hole_count"] > 0 and topo["hole_count"] == 0:
            failures.append(
                f"micro_scale_survival: {topo_256['hole_count']} interior negative-space hole(s) collapsed completely at 64x64"
            )
        elif sz == 32 and topo_256["hole_count"] > 0 and topo["hole_count"] == 0:
            warnings.append("micro_scale_survival: interior counter collapsed at 32x32; widen gap >= 5% for crisp favicons")

    # Gate 6: WCAG luminance contrast on light & dark grounds
    light_bg = svg_core.parse_color(light_surface) or (255, 255, 255, 255)
    dark_bg = svg_core.parse_color(dark_surface) or (11, 13, 16, 255)
    contrast_reports: list[dict[str, Any]] = []
    for hex_col in parsed.distinct_colors:
        rgba = svg_core.parse_color(hex_col)
        if not rgba:
            continue
        c_light = round(svg_core.wcag_contrast(rgba, light_bg), 2)
        c_dark = round(svg_core.wcag_contrast(rgba, dark_bg), 2)
        contrast_reports.append({"color": hex_col, "vs_light": c_light, "vs_dark": c_dark})
        if max(c_light, c_dark) < 3.0:
            failures.append(f"contrast_wcag: {hex_col} has < 3.0 contrast against both light ({c_light}) and dark ({c_dark}) grounds")

    # Gate 7: Monochrome silhouette preservation check (catches opaque cover patches!)
    mono_svg = svg_core.recolor_svg_monochrome(svg_text, "#0B0D10")
    buf_mono = raster_core.render_svg_to_rgba(mono_svg, 128, 128, ssaa=2)
    topo_mono = raster_core.connected_components_and_holes(buf_mono, 128, 128, min_alpha=32, min_component_pixels=2)
    buf_orig_128 = raster_core.render_svg_to_rgba(svg_text, 128, 128, ssaa=2)
    topo_orig_128 = raster_core.connected_components_and_holes(buf_orig_128, 128, 128, min_alpha=32, min_component_pixels=2)
    topo_light_128 = raster_core.perceptual_surface_topology(buf_orig_128, 128, 128, light_bg)
    topo_dark_128 = raster_core.perceptual_surface_topology(buf_orig_128, 128, 128, dark_bg)

    if (
        (topo_orig_128["hole_count"] > 0 and topo_mono["hole_count"] == 0)
        or (topo_light_128["hole_count"] > topo_orig_128["hole_count"] and topo_mono["hole_count"] < topo_light_128["hole_count"])
        or (topo_dark_128["hole_count"] > topo_orig_128["hole_count"] and topo_mono["hole_count"] < topo_dark_128["hole_count"])
    ):
        failures.append(
            "monochrome_fidelity: opaque cover shape simulates a cutout that disappears in transparent or 1-bit monochrome contexts; use fill-rule='evenodd' compound paths"
        )
    elif topo_orig_128["component_count"] > 1 and topo_mono["component_count"] != topo_orig_128["component_count"]:
        warnings.append(
            f"monochrome_fidelity: component count changed under 1-bit monochrome ({topo_orig_128['component_count']} -> {topo_mono['component_count']})"
        )

    return {
        "status": "ok" if not failures else "failed",
        "svg_bytes": svg_bytes,
        "primitive_count": parsed.primitive_count,
        "distinct_colors": parsed.distinct_colors,
        "path_metrics": parsed.path_metrics,
        "optical_256": {**stats_256, **topo_256},
        "micro_scales": scale_reports,
        "contrast": contrast_reports,
        "monochrome_parity": {
            "original_128": topo_orig_128,
            "mono_128": topo_mono,
        },
        "warnings": warnings,
        "failures": failures,
    }


def verify_package(out_dir: Path, reference_path: Path | None = None, max_mean_delta: float = 10.0) -> dict[str, Any]:
    """Verify an entire logocraft delivery directory against manifest, PNGs, and SVG gates."""
    manifest_path = out_dir / "tmp" / "reports" / "logo-manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing logo-manifest.json at {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    failures: list[str] = []
    warnings: list[str] = []

    master_svg_path = out_dir / manifest["master_svg"]
    master_svg_text = master_svg_path.read_text(encoding="utf-8")
    palette = manifest.get("palette") or {}

    svg_report = verify_svg_gates(
        master_svg_text,
        max_colors=99 if manifest.get("allow_multi_color") else 3,
        allow_gradient=bool(manifest.get("allow_gradient", False)),
        light_surface=palette.get("light_surface", "#FFFFFF"),
        dark_surface=palette.get("dark_surface", "#0B0D10"),
    )
    failures.extend(svg_report["failures"])
    warnings.extend(svg_report["warnings"])

    # Gate 8: Check expected PNGs and ICO container integrity
    expected_pngs = [
        (manifest["master_png"], int(manifest["canvas"]), True),
        (manifest["light_card_png"], 512, False),
        (manifest["dark_card_png"], 512, False),
        (f"variants/{manifest['slug']}-mono-dark.png", 512, True),
        (f"variants/{manifest['slug']}-mono-light.png", 512, True),
        (manifest["proof_sheet"], 1280, False),
    ]
    png_checks: list[dict[str, Any]] = []
    for rel, exp_w, check_transparent_margin in expected_pngs:
        fpath = out_dir / rel
        if not fpath.is_file():
            failures.append(f"png_hygiene: missing expected PNG {rel}")
            continue
        w, h, buf = raster_core.load_image_rgba(fpath)
        if w != exp_w:
            failures.append(f"png_hygiene: {rel} width {w} != expected {exp_w}")
        st = raster_core.analyze_rgba(buf, w, h, edge_gutter=4 if check_transparent_margin else 0)
        if st["visible_pixels"] == 0:
            failures.append(f"png_hygiene: {rel} has zero visible pixels")
        if check_transparent_margin and st["edge_visible_pixels"] > 0:
            failures.append(f"png_hygiene: {rel} touches outer 4px canvas border")
        png_checks.append({"file": rel, "width": w, "height": h, "visible_pixels": st["visible_pixels"]})

    ico_path = out_dir / manifest["favicon_ico"]
    if not ico_path.is_file() or ico_path.read_bytes()[:4] != b"\x00\x00\x01\x00":
        failures.append("png_hygiene: favicon.ico missing or invalid ICO header")

    # Gate 9: Optional pixel reference comparison
    ref_report = None
    if reference_path is not None:
        rw, rh, ref_buf = raster_core.load_image_rgba(reference_path)
        cand_buf = raster_core.render_svg_to_rgba(master_svg_text, rw, rh, ssaa=2)
        metrics, diff_buf, ovl_buf, sbs_buf = raster_core.compare_rgba(cand_buf, ref_buf, rw, rh)
        reports_dir = out_dir / "tmp" / "reports"
        (reports_dir / "reference-diff.png").write_bytes(raster_core.encode_png_rgba(diff_buf, rw, rh))
        (reports_dir / "reference-overlay.png").write_bytes(raster_core.encode_png_rgba(ovl_buf, rw, rh))
        (reports_dir / "reference-side-by-side.png").write_bytes(
            raster_core.encode_png_rgba(sbs_buf, rw * 2 + max(16, rw // 16), rh)
        )
        ref_report = {**metrics, "max_mean_delta": max_mean_delta}
        if metrics["mean_rgb_delta"] > max_mean_delta:
            failures.append(
                f"reference_comparison: mean RGB delta {metrics['mean_rgb_delta']} exceeds target {max_mean_delta}"
            )

    result = {
        "status": "ok" if not failures else "failed",
        "out": str(out_dir),
        "slug": manifest["slug"],
        "svg_gates": svg_report,
        "png_checks": png_checks,
        "reference_comparison": ref_report,
        "warnings": warnings,
        "failures": failures,
    }
    report_out = out_dir / "tmp" / "reports" / "logo-verification.json"
    report_out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify minimalist logo package or standalone SVG")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", help="Delivery directory built by author_logo.py")
    group.add_argument("--svg", help="Standalone SVG file to audit")
    parser.add_argument("--reference", help="Optional reference PNG for comparison")
    parser.add_argument("--max-mean-delta", type=float, default=10.0)
    parser.add_argument("--allow-gradient", action="store_true")
    parser.add_argument("--allow-strokes", action="store_true")
    args = parser.parse_args()

    if args.out:
        res = verify_package(
            Path(args.out).resolve(),
            reference_path=Path(args.reference).resolve() if args.reference else None,
            max_mean_delta=args.max_mean_delta,
        )
    else:
        svg_text = Path(args.svg).resolve().read_text(encoding="utf-8")
        res = verify_svg_gates(
            svg_text,
            allow_gradient=args.allow_gradient,
            allow_strokes=args.allow_strokes,
        )

    print(json.dumps(res, indent=2))
    return 0 if res["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())

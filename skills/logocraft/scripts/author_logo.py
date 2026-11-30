#!/usr/bin/env python3
"""Deterministic minimalist logo and brand-mark package builder for logocraft."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import raster_core
import svg_core

EXPORT_PNG_SIZES = (
    ("exports/favicon-16.png", 16, 4),
    ("exports/favicon-32.png", 32, 4),
    ("exports/icon-64.png", 64, 4),
    ("exports/apple-touch-180.png", 180, 2),
    ("exports/pwa-192.png", 192, 2),
    ("exports/pwa-512.png", 512, 2),
)


def to_kebab(value: str) -> str:
    """Convert any identifier or display name into safe lowercase kebab-case."""
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", str(value).strip())
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return s or "brand-mark"


def sha256_bytes(data: bytes) -> str:
    """Compute SHA-256 hex digest."""
    return hashlib.sha256(data).hexdigest()


def build_svg_doc(content: str, defs: str = "", canvas: int = 1024, viewbox: str | None = None) -> str:
    """Wrap raw SVG child markup inside a clean canonical <svg> root."""
    vb = viewbox or f"0 0 {canvas} {canvas}"
    defs_block = f"<defs>{defs}</defs>\n" if defs.strip() else ""
    return (
        f'<svg width="{canvas}" height="{canvas}" viewBox="{vb}" '
        f'fill="none" xmlns="http://www.w3.org/2000/svg">\n'
        f"{defs_block}{content.strip()}\n</svg>\n"
    )


def build_padded_card_svg(
    inner_content: str,
    inner_defs: str,
    canvas: int,
    bg_hex: str,
    padding_pct: float = 16.0,
) -> str:
    """Wrap mark markup centered over a solid card surface with safe padding."""
    pad = canvas * (padding_pct / 100.0)
    scale = (canvas - 2.0 * pad) / canvas
    return (
        f'<svg width="{canvas}" height="{canvas}" viewBox="0 0 {canvas} {canvas}" '
        f'fill="none" xmlns="http://www.w3.org/2000/svg">\n'
        f"{f'<defs>{inner_defs}</defs>' if inner_defs.strip() else ''}"
        f'<rect width="{canvas}" height="{canvas}" fill="{bg_hex}"/>\n'
        f'<g transform="translate({pad:.3f},{pad:.3f}) scale({scale:.6f})">\n'
        f"{inner_content.strip()}\n</g>\n</svg>\n"
    )


def build_app_tile_svgs(
    spec: dict[str, Any],
    mark_content: str,
    mark_defs: str,
    canvas: int,
) -> tuple[str, str, list[tuple[str, str]]]:
    """Build unrounded tile, rounded preview tile, and separated layer SVGs for optional app-icon output."""
    app_cfg = spec.get("app_icon") or {}
    bg_spec = app_cfg.get("background", "#0B0D10")
    radius = int(app_cfg.get("radius", round(224 * canvas / 1024)))
    pad_pct = float(app_cfg.get("padding_pct", 10.0))
    pad = canvas * (pad_pct / 100.0)
    scale = (canvas - 2.0 * pad) / canvas

    bg_defs = ""
    if isinstance(bg_spec, dict) and "linear_gradient" in bg_spec:
        stops = bg_spec["linear_gradient"]
        if not isinstance(stops, list) or len(stops) < 2:
            raise ValueError("app_icon.background.linear_gradient must have at least 2 colors")
        bg_defs = (
            f'<linearGradient id="app-tile-bg" x1="0" y1="0" x2="{canvas}" y2="{canvas}" gradientUnits="userSpaceOnUse">'
            f'<stop offset="0%" stop-color="{stops[0]}"/><stop offset="100%" stop-color="{stops[-1]}"/></linearGradient>'
        )
        bg_rect = f'<rect width="{canvas}" height="{canvas}" fill="url(#app-tile-bg)"/>'
    else:
        bg_hex = str(bg_spec)
        svg_core.parse_color(bg_hex)
        bg_rect = f'<rect width="{canvas}" height="{canvas}" fill="{bg_hex}"/>'

    fg_wrapped = f'<g transform="translate({pad:.3f},{pad:.3f}) scale({scale:.6f})">\n{mark_content.strip()}\n</g>'
    combined_defs = f"{bg_defs}{mark_defs}"
    app_tile_svg = build_svg_doc(f"{bg_rect}\n{fg_wrapped}", combined_defs, canvas)

    clip_def = f'<clipPath id="app-squircle"><rect width="{canvas}" height="{canvas}" rx="{radius}"/></clipPath>'
    preview_svg = build_svg_doc(f'<g clip-path="url(#app-squircle)">\n{bg_rect}\n{fg_wrapped}\n</g>', combined_defs + clip_def, canvas)

    layers = [
        ("layers/01-background.svg", build_svg_doc(bg_rect, bg_defs, canvas)),
        ("layers/02-mark.svg", build_svg_doc(fg_wrapped, mark_defs, canvas)),
    ]
    return app_tile_svg, preview_svg, layers


def validate_spec(spec: dict[str, Any]) -> dict[str, Any]:
    """Validate spec.json structure and minimalist design constraints."""
    if not isinstance(spec, dict):
        raise ValueError("spec must be a JSON object")
    raw_name = str(spec.get("name", "")).strip()
    if not raw_name:
        raise ValueError("spec.name is required")
    slug = to_kebab(raw_name)

    canvas = int(spec.get("canvas", 1024))
    if canvas < 64 or canvas > 4096:
        raise ValueError("spec.canvas must be between 64 and 4096")

    layers = spec.get("layers")
    if not isinstance(layers, list) or len(layers) == 0:
        raise ValueError("spec.layers must be a non-empty list")

    concept = spec.get("concept")
    if not isinstance(concept, dict) or not str(concept.get("concetto", "")).strip():
        raise ValueError("spec.concept.concetto is required to document the governing visual thesis")

    palette = spec.get("palette") or {}
    mono_dark = str(palette.get("mono_dark", "#0B0D10"))
    mono_light = str(palette.get("mono_light", "#FFFFFF"))
    light_surface = str(palette.get("light_surface", "#FFFFFF"))
    dark_surface = str(palette.get("dark_surface", "#0B0D10"))
    for col_label, col_val in (
        ("mono_dark", mono_dark),
        ("mono_light", mono_light),
        ("light_surface", light_surface),
        ("dark_surface", dark_surface),
    ):
        if svg_core.parse_color(col_val) is None:
            raise ValueError(f"palette.{col_label} must be a valid color: {col_val}")

    normalized_layers = []
    for idx, layer in enumerate(layers):
        if not isinstance(layer, dict):
            raise ValueError(f"layers[{idx}] must be an object")
        lname = str(layer.get("name", f"layer-{idx + 1}")).strip()
        lsvg = layer.get("svg")
        ldefs = str(layer.get("defs", ""))
        if not isinstance(lsvg, str) or not lsvg.strip():
            raise ValueError(f"layers[{idx}] ({lname}) must define svg markup string")
        normalized_layers.append({"name": lname, "slug": to_kebab(lname), "svg": lsvg.strip(), "defs": ldefs.strip()})

    return {
        "name": raw_name,
        "slug": slug,
        "canvas": canvas,
        "concept": concept,
        "palette": {
            "mono_dark": mono_dark,
            "mono_light": mono_light,
            "light_surface": light_surface,
            "dark_surface": dark_surface,
        },
        "layers": normalized_layers,
        "app_icon": spec.get("app_icon") or {"enabled": False},
        "allow_multi_color": bool(spec.get("allow_multi_color", False)),
        "allow_gradient": bool(spec.get("allow_gradient", False)),
    }


def _safe_rel(rel_path: str) -> str:
    norm = rel_path.replace("\\", "/").strip("/")
    if not norm or ".." in norm.split("/") or Path(norm).is_absolute():
        raise ValueError(f"Unsafe relative output path: {rel_path}")
    return norm


def _is_preserved(rel_path: str, slug: str) -> bool:
    norm = _safe_rel(rel_path)
    return norm == "tmp/work" or norm.startswith("tmp/work/") or norm in (f"{slug}.origin.svg", f"{slug}.origin.png")


def prepare_owned_output(out_dir: Path, slug: str) -> None:
    """Safely clean previously owned generated leaves while protecting unowned directories and tmp/work."""
    if out_dir.is_symlink():
        raise RuntimeError(f"Refusing symlink output directory: {out_dir}")
    if not out_dir.exists():
        out_dir.mkdir(parents=True, exist_ok=True)
        return
    if not out_dir.is_dir():
        raise RuntimeError(f"Output path is not a directory: {out_dir}")

    entries = list(out_dir.iterdir())
    if not entries:
        return

    manifest_path = out_dir / "tmp" / "reports" / "logo-manifest.json"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("mode") == "logocraft-authoring" and isinstance(manifest.get("generated_files"), list):
            for rel in manifest["generated_files"]:
                norm = _safe_rel(str(rel))
                if _is_preserved(norm, slug):
                    continue
                target = (out_dir / norm).resolve()
                if not str(target).startswith(str(out_dir.resolve())):
                    raise RuntimeError(f"Manifest path escapes output directory: {norm}")
                if target.is_file() or target.is_symlink():
                    target.unlink()
            for rel_dir in sorted(manifest.get("generated_directories", []), key=lambda d: len(str(d).split("/")), reverse=True):
                norm_dir = _safe_rel(str(rel_dir))
                if _is_preserved(norm_dir, slug):
                    continue
                dpath = (out_dir / norm_dir).resolve()
                if dpath.is_dir() and not any(dpath.iterdir()):
                    dpath.rmdir()
            return

    # Allow if directory holds only preserved tmp/work or .origin.*
    for item in out_dir.rglob("*"):
        if item.is_file():
            rel = item.relative_to(out_dir).as_posix()
            if not _is_preserved(rel, slug):
                raise RuntimeError(
                    f"Refusing to overwrite non-empty unowned output directory: {out_dir} (found {rel})"
                )


def write_output(out_dir: Path, rel_path: str, data: bytes | str) -> str:
    """Write a text or binary output file safely inside out_dir and return normalized relative path."""
    norm = _safe_rel(rel_path)
    full = out_dir / norm
    full.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        full.write_text(data, encoding="utf-8")
    else:
        full.write_bytes(data)
    return norm


def author_package(spec_path: Path, out_dir: Path) -> dict[str, Any]:
    """Build complete minimalist logo package from spec.json into out_dir."""
    raw_text = spec_path.read_text(encoding="utf-8")
    raw_spec = json.loads(raw_text)
    spec = validate_spec(raw_spec)
    slug = spec["slug"]
    canvas = spec["canvas"]

    prepare_owned_output(out_dir, slug)

    # Persist current spec inside tmp/work/spec.json
    work_spec = out_dir / "tmp" / "work" / "spec.json"
    work_spec.parent.mkdir(parents=True, exist_ok=True)
    work_spec.write_text(raw_text if raw_text.endswith("\n") else raw_text + "\n", encoding="utf-8")

    all_defs = "\n".join(l["defs"] for l in spec["layers"] if l["defs"])
    all_content = "\n".join(l["svg"] for l in spec["layers"])
    raw_master_svg = build_svg_doc(all_content, all_defs, canvas)

    # Sanitize SVG against script/foreignObject/external URI hazards
    master_svg, stripped = svg_core.sanitize_svg_document(raw_master_svg)
    parsed_master = svg_core.parse_svg(master_svg)
    if parsed_master.security_issues:
        raise ValueError(f"Security violations in SVG spec: {'; '.join(parsed_master.security_issues)}")
    if not parsed_master.shapes:
        raise ValueError("Spec produced zero drawable SVG shapes")

    mono_dark_svg = svg_core.recolor_svg_monochrome(master_svg, spec["palette"]["mono_dark"])
    mono_light_svg = svg_core.recolor_svg_monochrome(master_svg, spec["palette"]["mono_light"])

    # Card previews with balanced safe padding
    light_card_svg = build_padded_card_svg(all_content, all_defs, canvas, spec["palette"]["light_surface"], padding_pct=16.0)
    dark_card_svg = build_padded_card_svg(all_content, all_defs, canvas, spec["palette"]["dark_surface"], padding_pct=16.0)

    # Check if monochrome recolors to single opaque blob when overlaid layers exist
    generated_files: list[str] = []
    file_hashes: dict[str, str] = {}

    def record(rel: str, payload: bytes | str) -> None:
        norm = write_output(out_dir, rel, payload)
        generated_files.append(norm)
        raw_b = payload.encode("utf-8") if isinstance(payload, str) else payload
        file_hashes[norm] = sha256_bytes(raw_b)

    record(f"{slug}.svg", master_svg)
    master_rgba = raster_core.render_svg_to_rgba(master_svg, canvas, canvas, ssaa=2)
    record(f"{slug}.png", raster_core.encode_png_rgba(master_rgba, canvas, canvas))

    # Monochrome and surface variants (512px PNGs + SVG)
    record(f"variants/{slug}-mono-dark.svg", mono_dark_svg)
    md_rgba = raster_core.render_svg_to_rgba(mono_dark_svg, 512, 512, ssaa=2)
    record(f"variants/{slug}-mono-dark.png", raster_core.encode_png_rgba(md_rgba, 512, 512))

    record(f"variants/{slug}-mono-light.svg", mono_light_svg)
    ml_rgba = raster_core.render_svg_to_rgba(mono_light_svg, 512, 512, ssaa=2)
    record(f"variants/{slug}-mono-light.png", raster_core.encode_png_rgba(ml_rgba, 512, 512))

    record(f"variants/{slug}-light-card.svg", light_card_svg)
    lc_rgba = raster_core.render_svg_to_rgba(light_card_svg, 512, 512, ssaa=2)
    record(f"variants/{slug}-light-card.png", raster_core.encode_png_rgba(lc_rgba, 512, 512))

    record(f"variants/{slug}-dark-card.svg", dark_card_svg)
    dc_rgba = raster_core.render_svg_to_rgba(dark_card_svg, 512, 512, ssaa=2)
    record(f"variants/{slug}-dark-card.png", raster_core.encode_png_rgba(dc_rgba, 512, 512))

    # Web/PWA multi-scale PNGs + multi-res ICO
    ico_frames: list[tuple[int, bytes]] = []
    for rel_png, sz, ss in EXPORT_PNG_SIZES:
        scaled_rgba = raster_core.render_svg_to_rgba(master_svg, sz, sz, ssaa=ss)
        png_bytes = raster_core.encode_png_rgba(scaled_rgba, sz, sz)
        record(rel_png, png_bytes)
        if sz in (16, 32):
            ico_frames.append((sz, png_bytes))
    png_48 = raster_core.encode_png_rgba(raster_core.render_svg_to_rgba(master_svg, 48, 48, ssaa=4), 48, 48)
    ico_frames.append((48, png_48))
    record("favicon.ico", raster_core.build_ico(ico_frames))

    # Optional App-Icon Tile adapter
    app_tile_meta = None
    if bool(spec["app_icon"].get("enabled")):
        tile_svg, preview_svg, tile_layers = build_app_tile_svgs(spec, all_content, all_defs, canvas)
        record(f"{slug}.app-tile.svg", tile_svg)
        tile_rgba = raster_core.render_svg_to_rgba(tile_svg, canvas, canvas, ssaa=2)
        record(f"{slug}.app-tile.png", raster_core.encode_png_rgba(tile_rgba, canvas, canvas))
        record(f"{slug}.app-tile.preview.svg", preview_svg)
        prev_rgba = raster_core.render_svg_to_rgba(preview_svg, canvas, canvas, ssaa=2)
        record(f"{slug}.app-tile.preview.png", raster_core.encode_png_rgba(prev_rgba, canvas, canvas))
        for lrel, lsvg in tile_layers:
            record(lrel, lsvg)
        app_tile_meta = {
            "enabled": True,
            "tile_svg": f"{slug}.app-tile.svg",
            "tile_png": f"{slug}.app-tile.png",
            "preview_svg": f"{slug}.app-tile.preview.svg",
            "preview_png": f"{slug}.app-tile.preview.png",
            "layers": [l[0] for l in tile_layers],
        }

    # Proof sheet
    pw, ph, sheet_rgba = raster_core.build_proof_sheet(master_svg, mono_dark_svg, mono_light_svg)
    proof_rel = f"tmp/reports/{slug}-proof-sheet.png"
    record(proof_rel, raster_core.encode_png_rgba(sheet_rgba, pw, ph))

    # Include report files managed by verify_logo.py in ownership manifest
    report_leaves = [
        "tmp/reports/logo-manifest.json",
        "tmp/reports/logo-verification.json",
        "tmp/reports/reference-diff.png",
        "tmp/reports/reference-overlay.png",
        "tmp/reports/reference-side-by-side.png",
    ]
    all_owned = sorted(set(generated_files + report_leaves))
    owned_dirs = sorted(
        {str(Path(f).parent.as_posix()) for f in all_owned if str(Path(f).parent.as_posix()) != "."},
        key=lambda d: len(d.split("/")),
        reverse=True,
    )

    manifest = {
        "mode": "logocraft-authoring",
        "name": spec["name"],
        "slug": slug,
        "canvas": canvas,
        "concept": spec["concept"],
        "palette": spec["palette"],
        "distinct_colors": parsed_master.distinct_colors,
        "primitive_count": parsed_master.primitive_count,
        "allow_multi_color": spec["allow_multi_color"],
        "allow_gradient": spec["allow_gradient"],
        "master_svg": f"{slug}.svg",
        "master_png": f"{slug}.png",
        "mono_dark_svg": f"variants/{slug}-mono-dark.svg",
        "mono_light_svg": f"variants/{slug}-mono-light.svg",
        "light_card_png": f"variants/{slug}-light-card.png",
        "dark_card_png": f"variants/{slug}-dark-card.png",
        "favicon_ico": "favicon.ico",
        "exports": [item[0] for item in EXPORT_PNG_SIZES],
        "app_tile": app_tile_meta,
        "proof_sheet": proof_rel,
        "sanitized_removals": stripped,
        "sha256": file_hashes,
        "generated_files": all_owned,
        "generated_directories": owned_dirs,
    }
    write_output(out_dir, "tmp/reports/logo-manifest.json", json.dumps(manifest, indent=2) + "\n")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a minimalist logo package from spec.json")
    parser.add_argument("--spec", required=True, help="Path to input spec.json")
    parser.add_argument("--out", required=True, help="Delivery output directory")
    args = parser.parse_args()

    manifest = author_package(Path(args.spec).resolve(), Path(args.out).resolve())
    print(json.dumps({"status": "ok", "slug": manifest["slug"], "out": str(Path(args.out).resolve()), "files": len(manifest["sha256"])}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

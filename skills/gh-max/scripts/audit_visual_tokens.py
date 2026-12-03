#!/usr/bin/env python3
"""Extract 5-tier project design tokens and audit HTML/SVG/CSS/PNG visual assets for AI slop."""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from pathlib import Path

SKIP_DIRS = {
    ".git",
    ".next",
    ".turbo",
    ".wrangler",
    "__pycache__",
    ".pytest_cache",
    "coverage",
    "dist",
    "node_modules",
    "out",
}

SLOP_PURPLE_HEXES = {"#6366f1", "#8b5cf6", "#a855f7", "#7c3aed", "#4f46e5", "#ec4899"}
SLOP_CREAM_HEX = "#f6efe4"
SLOP_BRASS_HEX = "#a3843c"
MACOS_DOT_HEXES = {"#ff5f56", "#ffbd2e", "#27c93f"}

DEFAULT_LIGHT = {
    "bg": "#fafafa",
    "surface": "#ffffff",
    "ink": "#111318",
    "muted": "#525866",
    "accent": "#0f62fe",
    "border": "#e2e6ee",
}
DEFAULT_DARK = {
    "bg": "#0c0f14",
    "surface": "#141923",
    "ink": "#f1f5f9",
    "muted": "#94a3b8",
    "accent": "#38bdf8",
    "border": "#242c3d",
}

HEX_RE = re.compile(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
CSS_VAR_RE = re.compile(r"(--[a-zA-Z0-9_-]+)\s*:\s*([^;}{]+);")


def normalize_hex(value: str) -> str:
    value = value.strip().lower()
    if len(value) == 4 and value.startswith("#"):
        return "#" + "".join(ch * 2 for ch in value[1:])
    return value


def iter_repo_files(root: Path, suffixes: tuple[str, ...]) -> list[Path]:
    found = []
    for path in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.is_file() and path.suffix.lower() in suffixes:
            found.append(path)
    return found


def pick_semantic_token(vars_map: dict[str, str], exact_names: tuple[str, ...], fallback_keywords: tuple[str, ...]) -> str | None:
    normalized = {key.strip("-").lower(): val for key, val in vars_map.items()}
    for name in exact_names:
        if name in normalized:
            m = HEX_RE.search(normalized[name])
            if m:
                return normalize_hex(m.group(0))
    for kw in fallback_keywords:
        for key, val in vars_map.items():
            if kw in key.lower():
                m = HEX_RE.search(val)
                if m:
                    return normalize_hex(m.group(0))
    return None


def parse_markdown_token_table(text: str) -> tuple[dict[str, str], dict[str, str]]:
    light_vars: dict[str, str] = {}
    dark_vars: dict[str, str] = {}
    for line in text.splitlines():
        if "|" not in line or "--" not in line:
            continue
        cells = [cell.strip().strip("`") for cell in line.strip().strip("|").split("|")]
        if len(cells) < 3:
            continue
        token = cells[0]
        if not token.startswith("--"):
            continue
        light_hex = HEX_RE.search(cells[1])
        dark_hex = HEX_RE.search(cells[2])
        if light_hex:
            light_vars[token] = normalize_hex(light_hex.group(0))
        if dark_hex:
            dark_vars[token] = normalize_hex(dark_hex.group(0))
    return light_vars, dark_vars


def parse_css_blocks(text: str) -> tuple[dict[str, str], dict[str, str]]:
    light_vars: dict[str, str] = {}
    dark_vars: dict[str, str] = {}

    for block_match in re.finditer(r"([^{}]+)\{([^{}]+)\}", text):
        selector = block_match.group(1).strip().lower()
        body = block_match.group(2)
        pairs = {k.strip(): v.strip() for k, v in CSS_VAR_RE.findall(body)}
        if not pairs:
            continue
        if "dark" in selector:
            dark_vars.update(pairs)
        elif ":root" in selector or "light" in selector or "@theme" in selector:
            light_vars.update(pairs)
    return light_vars, dark_vars


def map_vars_to_theme(vars_map: dict[str, str], base: dict[str, str]) -> dict[str, str]:
    theme = dict(base)
    bg = pick_semantic_token(vars_map, ("bg", "background", "canvas"), ("canvas", "background", "bg"))
    surface = pick_semantic_token(vars_map, ("surface", "canvas-deep", "panel", "card"), ("surface", "canvas-deep", "card", "panel"))
    ink = pick_semantic_token(vars_map, ("ink", "foreground", "text-primary", "body"), ("ink", "foreground", "body"))
    muted = pick_semantic_token(vars_map, ("muted", "subtle", "secondary"), ("muted", "subtle"))
    accent = pick_semantic_token(vars_map, ("accent", "primary", "brand", "coral"), ("accent", "primary", "brand", "coral"))
    border = pick_semantic_token(vars_map, ("border", "line", "line-dark", "stroke"), ("border", "line", "stroke", "divider"))

    if bg:
        theme["bg"] = bg
    if surface:
        theme["surface"] = surface
    if ink:
        theme["ink"] = ink
    if muted:
        theme["muted"] = muted
    if accent:
        theme["accent"] = accent
    if border:
        theme["border"] = border
    return theme


def extract_project_tokens(repo_root: Path) -> dict:
    repo_root = repo_root.resolve()
    all_hexes: set[str] = set()

    # Tier 1: DESIGN.md (CSS blocks or Markdown palette tables) or token JSON
    for name in ("DESIGN.md", "design-tokens.json", "tokens.json"):
        candidate = repo_root / name
        if candidate.is_file():
            text = candidate.read_text(encoding="utf-8", errors="replace")
            hexes = [normalize_hex(h) for h in HEX_RE.findall(text)]
            all_hexes.update(hexes)
            light_vars, dark_vars = parse_css_blocks(text)
            tbl_light, tbl_dark = parse_markdown_token_table(text)
            merged_light = {**tbl_light, **light_vars}
            merged_dark = {**tbl_dark, **dark_vars}
            if merged_light or merged_dark or len(hexes) >= 3:
                light = map_vars_to_theme(merged_light, DEFAULT_LIGHT)
                dark = map_vars_to_theme(merged_dark, DEFAULT_DARK)
                if not merged_light and hexes:
                    light["accent"] = hexes[0]
                    if len(hexes) > 1:
                        dark["accent"] = hexes[1]
                return {
                    "tier": 1,
                    "source": name,
                    "hexes": sorted(all_hexes),
                    "light": light,
                    "dark": dark,
                }

    # Tier 2: CSS / SCSS variables
    css_files = iter_repo_files(repo_root, (".css", ".scss"))
    combined_light: dict[str, str] = {}
    combined_dark: dict[str, str] = {}
    css_sources: list[str] = []
    for cf in css_files:
        text = cf.read_text(encoding="utf-8", errors="replace")
        l_vars, d_vars = parse_css_blocks(text)
        if l_vars or d_vars:
            css_sources.append(cf.relative_to(repo_root).as_posix())
            combined_light.update(l_vars)
            combined_dark.update(d_vars)
            for val in list(l_vars.values()) + list(d_vars.values()):
                for h in HEX_RE.findall(val):
                    all_hexes.add(normalize_hex(h))
    if combined_light or combined_dark:
        return {
            "tier": 2,
            "source": css_sources[0],
            "hexes": sorted(all_hexes),
            "light": map_vars_to_theme(combined_light, DEFAULT_LIGHT),
            "dark": map_vars_to_theme(combined_dark, DEFAULT_DARK),
        }

    # Tier 3: Framework config themes
    for fw_name in ("tailwind.config.js", "tailwind.config.ts", "tailwind.config.mjs", "theme.json"):
        candidate = repo_root / fw_name
        if candidate.is_file():
            text = candidate.read_text(encoding="utf-8", errors="replace")
            hexes = [normalize_hex(h) for h in HEX_RE.findall(text)]
            if hexes:
                all_hexes.update(hexes)
                light = dict(DEFAULT_LIGHT, accent=hexes[0])
                dark = dict(DEFAULT_DARK, accent=hexes[min(1, len(hexes) - 1)])
                return {
                    "tier": 3,
                    "source": fw_name,
                    "hexes": sorted(all_hexes),
                    "light": light,
                    "dark": dark,
                }

    # Tier 5: Neutral fallback (Tier 4 visual inspection handled externally if PNG exists)
    return {
        "tier": 5,
        "source": "neutral-monochrome-fallback",
        "hexes": sorted(set(DEFAULT_LIGHT.values()) | set(DEFAULT_DARK.values())),
        "light": dict(DEFAULT_LIGHT),
        "dark": dict(DEFAULT_DARK),
    }


def read_png_dimensions(png_path: Path) -> tuple[int, int, int] | None:
    try:
        data = png_path.read_bytes()
    except OSError:
        return None
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        return None
    width, height = struct.unpack(">II", data[16:24])
    return width, height, len(data)


def audit_visual_file(file_path: Path, project_tokens: dict | None = None, allow_window_dots: bool = False) -> list[dict]:
    findings: list[dict] = []
    suffix = file_path.suffix.lower()
    allowed_hexes = set(project_tokens.get("hexes", [])) if project_tokens else set()
    rel = file_path.name

    if suffix == ".png":
        info = read_png_dimensions(file_path)
        if not info:
            findings.append({"file": rel, "severity": "error", "rule": "png_invalid_header", "detail": "Not a valid PNG image"})
            return findings
        w, h, size_bytes = info
        if "social" in rel.lower() or "og-image" in rel.lower():
            if w != 1280 or h != 640:
                findings.append({"file": rel, "severity": "error", "rule": "png_social_dimensions", "detail": f"Expected 1280x640, got {w}x{h}"})
            if size_bytes >= 1_048_576:
                findings.append({"file": rel, "severity": "error", "rule": "png_size_limit", "detail": f"PNG is {size_bytes} bytes (must be < 1 MB)"})
        elif h == 0 or w == 0:
            findings.append({"file": rel, "severity": "error", "rule": "png_empty", "detail": "Zero-dimension PNG"})
        return findings

    if suffix not in {".html", ".htm", ".svg", ".css"}:
        return findings

    text = file_path.read_text(encoding="utf-8", errors="replace")
    found_hexes = {normalize_hex(h) for h in HEX_RE.findall(text)}

    unrequested_purple = sorted((found_hexes & SLOP_PURPLE_HEXES) - allowed_hexes)
    if unrequested_purple:
        findings.append({
            "file": rel,
            "severity": "error",
            "rule": "ai_slop_purple_palette",
            "detail": f"Unrequested SaaS purple/pink hexes: {', '.join(unrequested_purple)}",
        })

    if SLOP_CREAM_HEX in found_hexes and SLOP_BRASS_HEX in found_hexes and not ({SLOP_CREAM_HEX, SLOP_BRASS_HEX} <= allowed_hexes):
        findings.append({
            "file": rel,
            "severity": "error",
            "rule": "ai_slop_cream_brass",
            "detail": "Unrequested cream (#f6efe4) + brass (#a3843c) fallback combination",
        })

    if not allow_window_dots and MACOS_DOT_HEXES <= found_hexes:
        findings.append({
            "file": rel,
            "severity": "warn",
            "rule": "fake_macos_window_dots",
            "detail": "Contains red/yellow/green window chrome dots; remove unless depicting a real terminal card",
        })

    for size_match in re.finditer(r"font-size\s*:\s*([0-9]+(?:\.[0-9]+)?)px", text, re.IGNORECASE):
        px = float(size_match.group(1))
        if px < 11.5:
            findings.append({
                "file": rel,
                "severity": "warn",
                "rule": "micro_font_size",
                "detail": f"Font size {px}px may be illegible inside social preview exports",
            })
            break

    if suffix == ".svg":
        has_shapes = bool(re.search(r"<(path|rect|circle|polygon|line|text|g)\b", text, re.IGNORECASE))
        if not has_shapes:
            findings.append({"file": rel, "severity": "error", "rule": "empty_svg", "detail": "SVG lacks geometry or text nodes"})

    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract design tokens and check visual assets for AI slop.")
    parser.add_argument("repo_root", nargs="?", default=".", help="Repository root for token extraction.")
    parser.add_argument("--extract", action="store_true", help="Print extracted 5-tier project design tokens as JSON.")
    parser.add_argument("--check-assets", help="File or directory of HTML/SVG/CSS/PNG visual assets to audit.")
    parser.add_argument("--allow-window-dots", action="store_true", help="Permit macOS window chrome dots if intentional.")
    parser.add_argument("--json", action="store_true", help="Emit JSON findings.")
    args = parser.parse_args(argv)

    repo_root = Path(args.repo_root).resolve()
    if not repo_root.is_dir():
        print(f"ERROR: invalid repository path: {repo_root}", file=sys.stderr)
        return 2

    tokens = extract_project_tokens(repo_root)
    if args.extract and not args.check_assets:
        print(json.dumps(tokens, indent=2))
        return 0

    target = Path(args.check_assets).resolve() if args.check_assets else repo_root
    files = [target] if target.is_file() else iter_repo_files(target, (".html", ".htm", ".svg", ".css", ".png"))

    findings = []
    for path in files:
        findings.extend(audit_visual_file(path, tokens, allow_window_dots=args.allow_window_dots))

    if args.json:
        print(json.dumps({"tokens": tokens, "findings": findings}, indent=2))
    else:
        print(f"Token source: Tier {tokens['tier']} ({tokens['source']})")
        print(f"Checked {len(files)} visual asset files -> {len(findings)} findings")
        for f in findings:
            print(f"[{f['severity'].upper()}] {f['file']} ({f['rule']}): {f['detail']}")

    return 1 if any(f["severity"] == "error" for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())

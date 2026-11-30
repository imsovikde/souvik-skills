#!/usr/bin/env python3
"""Clean-room raster mark extractor (alpha matte PNG and optional vector contour tracing) for logocraft."""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import deque
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import optimize_svg
import raster_core
import svg_core


def _smoothstep(edge0: float, edge1: float, val: float) -> float:
    if edge1 <= edge0:
        return 1.0 if val >= edge1 else 0.0
    t = max(0.0, min(1.0, (val - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _luminance_255(r: int, g: int, b: int) -> float:
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _color_distance(r: int, g: int, b: int, bg: tuple[int, int, int, int]) -> float:
    return math.sqrt((r - bg[0]) ** 2 + (g - bg[1]) ** 2 + (b - bg[2]) ** 2)


def _keep_components_mask(mask: bytearray, width: int, height: int, mode: str, min_pixels: int = 8) -> bytearray:
    visited = bytearray(width * height)
    comps: list[list[int]] = []
    for start in range(width * height):
        if not mask[start] or visited[start]:
            continue
        q: deque[int] = deque([start])
        visited[start] = 1
        pts: list[int] = []
        while q:
            cur = q.popleft()
            pts.append(cur)
            x, y = cur % width, cur // width
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < width and 0 <= ny < height:
                    ni = ny * width + nx
                    if mask[ni] and not visited[ni]:
                        visited[ni] = 1
                        q.append(ni)
        if len(pts) >= min_pixels:
            comps.append(pts)

    if not comps:
        raise ValueError("No foreground components exceeded minimum pixel threshold")
    comps.sort(key=len, reverse=True)
    kept = comps[:1] if mode == "largest" else comps
    out = bytearray(width * height)
    for comp in kept:
        for idx in comp:
            out[idx] = 1
    return out


def extract_foreground_rgba(
    src_rgba: bytearray,
    width: int,
    height: int,
    *,
    mode: str = "dark-on-light",
    bg_hex: str = "#FFFFFF",
    tint_hex: str | None = None,
    threshold: float = 90.0,
    soft_band: float = 32.0,
    keep_components: str = "all",
) -> tuple[bytearray, bytearray]:
    """Extract clean foreground RGBA buffer and binary 0/1 mask from a raster source."""
    bg = svg_core.parse_color(bg_hex) or (255, 255, 255, 255)
    tint = svg_core.parse_color(tint_hex) if tint_hex else None
    scores = [0.0] * (width * height)
    raw_mask = bytearray(width * height)

    for i in range(width * height):
        off = i * 4
        r, g, b, a = src_rgba[off], src_rgba[off + 1], src_rgba[off + 2], src_rgba[off + 3]
        if a < 8:
            continue
        if mode == "dark-on-light":
            sc = 255.0 - _luminance_255(r, g, b)
        elif mode == "light-on-dark":
            sc = _luminance_255(r, g, b)
        else:
            sc = _color_distance(r, g, b, bg)
        scores[i] = sc
        if sc >= threshold:
            raw_mask[i] = 1

    clean_mask = _keep_components_mask(raw_mask, width, height, keep_components)
    out = bytearray(width * height * 4)
    low = max(0.0, threshold - soft_band)
    high = min(255.0, threshold + soft_band)

    for i in range(width * height):
        if not clean_mask[i]:
            continue
        off = i * 4
        src_a = src_rgba[off + 3] / 255.0
        alpha = svg_core.clamp_byte(255.0 * _smoothstep(low, high, scores[i]) * src_a)
        if alpha < 4:
            continue
        if tint is not None:
            out[off], out[off + 1], out[off + 2] = tint[0], tint[1], tint[2]
        else:
            out[off], out[off + 1], out[off + 2] = src_rgba[off], src_rgba[off + 1], src_rgba[off + 2]
        out[off + 3] = alpha
    return out, clean_mask


def trace_mask_to_svg(
    mask: bytearray,
    width: int,
    height: int,
    *,
    fill_hex: str = "#0B0D10",
    simplify_tol: float = 1.2,
    canvas: int = 1024,
) -> str:
    """Extract orthogonal boundary loops from binary mask and simplify into an evenodd SVG path."""
    # Directed boundary edges around filled pixels so interior holes form closed inner loops
    next_edges: dict[tuple[int, int], list[tuple[int, int]]] = {}

    def add_edge(p0: tuple[int, int], p1: tuple[int, int]) -> None:
        next_edges.setdefault(p0, []).append(p1)

    for y in range(height):
        for x in range(width):
            if not mask[y * width + x]:
                continue
            if y == 0 or not mask[(y - 1) * width + x]:
                add_edge((x, y), (x + 1, y))
            if x == width - 1 or not mask[y * width + (x + 1)]:
                add_edge((x + 1, y), (x + 1, y + 1))
            if y == height - 1 or not mask[(y + 1) * width + x]:
                add_edge((x + 1, y + 1), (x, y + 1))
            if x == 0 or not mask[y * width + (x - 1)]:
                add_edge((x, y + 1), (x, y))

    loops: list[list[tuple[float, float]]] = []
    sx = canvas / max(1, width)
    sy = canvas / max(1, height)

    while next_edges:
        start = next(iter(next_edges))
        cur = start
        prev_dir = (1, 0)
        loop: list[tuple[int, int]] = [start]
        while True:
            outs = next_edges.get(cur)
            if not outs:
                break
            if len(outs) == 1:
                nxt = outs.pop()
            else:
                # Prefer tightest right-hand turn to prevent figure-8 crossings at diagonal corners
                px, py = prev_dir
                right_turn = (py, -px)
                best_idx = 0
                for cand_i, cand in enumerate(outs):
                    if (cand[0] - cur[0], cand[1] - cur[1]) == right_turn:
                        best_idx = cand_i
                        break
                nxt = outs.pop(best_idx)
            if not outs:
                del next_edges[cur]
            prev_dir = (nxt[0] - cur[0], nxt[1] - cur[1])
            cur = nxt
            if cur == start:
                break
            loop.append(cur)
        if len(loop) >= 4:
            # Remove collinear axis-aligned midpoints before Douglas-Peucker
            compact: list[tuple[float, float]] = []
            for idx, pt in enumerate(loop):
                prev_pt = loop[idx - 1]
                next_pt = loop[(idx + 1) % len(loop)]
                if (prev_pt[0] == pt[0] == next_pt[0]) or (prev_pt[1] == pt[1] == next_pt[1]):
                    continue
                compact.append((pt[0] * sx, pt[1] * sy))
            if len(compact) >= 3:
                simp = optimize_svg._douglas_peucker(compact + [compact[0]], simplify_tol)[:-1]
                if len(simp) >= 3:
                    loops.append(simp)

    d_parts: list[str] = []
    for lp in loops:
        cmds = [f"M{lp[0][0]:.1f} {lp[0][1]:.1f}"]
        for px, py in lp[1:]:
            cmds.append(f"L{px:.1f} {py:.1f}")
        cmds.append("Z")
        d_parts.append(" ".join(cmds))

    d_str = " ".join(d_parts)
    return (
        f'<svg width="{canvas}" height="{canvas}" viewBox="0 0 {canvas} {canvas}" '
        f'fill="none" xmlns="http://www.w3.org/2000/svg">\n'
        f'<path d="{d_str}" fill="{fill_hex}" fill-rule="evenodd"/>\n</svg>\n'
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract clean transparent mark PNG and optional vector trace SVG")
    parser.add_argument("--input", required=True)
    parser.add_argument("--out-png", required=True)
    parser.add_argument("--trace-svg", help="Optional path to output simplified evenodd SVG contour")
    parser.add_argument("--mode", choices=("dark-on-light", "light-on-dark", "non-background"), default="dark-on-light")
    parser.add_argument("--background", default="#FFFFFF")
    parser.add_argument("--tint", help="Optional flat hex tint color for extracted foreground")
    parser.add_argument("--threshold", type=float, default=90.0)
    parser.add_argument("--keep-components", choices=("largest", "all"), default="all")
    parser.add_argument("--trace-tol", type=float, default=1.5)
    args = parser.parse_args()

    w, h, src = raster_core.load_image_rgba(Path(args.input).resolve())
    fg_rgba, mask = extract_foreground_rgba(
        src,
        w,
        h,
        mode=args.mode,
        bg_hex=args.background,
        tint_hex=args.tint,
        threshold=args.threshold,
        keep_components=args.keep_components,
    )
    out_png = Path(args.out_png).resolve()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    out_png.write_bytes(raster_core.encode_png_rgba(fg_rgba, w, h))

    result: dict[str, Any] = {
        "out_png": str(out_png),
        "width": w,
        "height": h,
        "mode": args.mode,
    }
    if args.trace_svg:
        fill_hex = args.tint or "#0B0D10"
        traced = trace_mask_to_svg(mask, w, h, fill_hex=fill_hex, simplify_tol=args.trace_tol)
        svg_path = Path(args.trace_svg).resolve()
        svg_path.parent.mkdir(parents=True, exist_ok=True)
        svg_path.write_text(traced, encoding="utf-8")
        result["trace_svg"] = str(svg_path)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

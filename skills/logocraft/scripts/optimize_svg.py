#!/usr/bin/env python3
"""Bounded-drift SVG sanitizer, canonicalizer, and polyline simplifier for logocraft."""

from __future__ import annotations

import argparse
import json
import math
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


def _fmt_num(val: float, precision: int) -> str:
    rounded = round(val, precision)
    if rounded == 0.0:
        return "0"
    if float(rounded).is_integer():
        return str(int(rounded))
    text = f"{rounded:.{precision}f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def _douglas_peucker(pts: list[tuple[float, float]], tol: float) -> list[tuple[float, float]]:
    if len(pts) <= 2:
        return pts
    ax, ay = pts[0]
    bx, by = pts[-1]
    abx, aby = bx - ax, by - ay
    ab_len = math.hypot(abx, aby)
    max_dist = -1.0
    max_idx = 0
    for i in range(1, len(pts) - 1):
        px, py = pts[i]
        if ab_len < 1e-9:
            dist = math.hypot(px - ax, py - ay)
        else:
            dist = abs((px - ax) * aby - (py - ay) * abx) / ab_len
        if dist > max_dist:
            max_dist = dist
            max_idx = i
    if max_dist > tol:
        left = _douglas_peucker(pts[: max_idx + 1], tol)
        right = _douglas_peucker(pts[max_idx:], tol)
        return left[:-1] + right
    return [pts[0], pts[-1]]


def simplify_polyline_path(d: str, tol: float, precision: int) -> str:
    """Simplify contiguous straight-line L runs in pure M/L/H/V/Z paths; preserve curved paths via precision rounding."""
    tokens = svg_core._tokenize_path(d)
    if any(t.upper() in ("C", "S", "Q", "T", "A") for t in tokens if t.isalpha()):
        return re.sub(
            r"[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?",
            lambda m: _fmt_num(float(m.group(0)), precision),
            d,
        )

    subpaths, _ = svg_core.parse_path_to_subpaths(d, tol=0.25)
    parts: list[str] = []
    for sp in subpaths:
        pts = sp.points
        if len(pts) < 2:
            continue
        simplified = _douglas_peucker(pts, tol) if tol > 0 and len(pts) > 3 else pts
        if sp.closed and len(simplified) >= 3 and math.hypot(simplified[0][0] - simplified[-1][0], simplified[0][1] - simplified[-1][1]) < 1e-6:
            simplified = simplified[:-1]
        if not simplified:
            continue
        p0 = simplified[0]
        segs = [f"M{_fmt_num(p0[0], precision)} {_fmt_num(p0[1], precision)}"]
        for px, py in simplified[1:]:
            segs.append(f"L{_fmt_num(px, precision)} {_fmt_num(py, precision)}")
        if sp.closed:
            segs.append("Z")
        parts.append(" ".join(segs))
    return " ".join(parts)


def prune_unused_defs(root: ET.Element) -> list[str]:
    """Remove gradient or clipPath definitions whose id is not referenced anywhere in the SVG."""
    xml_blob = ET.tostring(root, encoding="unicode")
    referenced = set(re.findall(r"url\(#([^)]+)\)", xml_blob))
    referenced.update(re.findall(r'href\s*=\s*["\']#([^"\']+)["\']', xml_blob))
    removed: list[str] = []
    for parent in list(root.iter()):
        if svg_core.local_tag(parent.tag).lower() == "defs":
            for child in list(parent):
                cid = child.attrib.get("id")
                if cid and cid not in referenced:
                    parent.remove(child)
                    removed.append(f"pruned unused #{cid}")
            if len(parent) == 0:
                root.remove(parent) if parent in list(root) else None
    return removed


def optimize_svg(
    svg_text: str,
    *,
    simplify_tol: float = 0.0,
    precision: int = 2,
    max_mean_delta: float = 1.2,
    max_bbox_drift: float = 2.0,
    max_centroid_drift: float = 2.0,
) -> tuple[str, dict[str, Any]]:
    """Sanitize, prune, simplify, and verify rendered drift bounds against original SVG."""
    sanitized, sec_notes = svg_core.sanitize_svg_document(svg_text)
    ET.register_namespace("", svg_core.SVG_NS)
    root = ET.fromstring(sanitized)
    prune_notes = prune_unused_defs(root)

    for el in root.iter():
        if svg_core.local_tag(el.tag).lower() == "path" and "d" in el.attrib:
            el.attrib["d"] = simplify_polyline_path(el.attrib["d"], simplify_tol, precision)

    candidate_svg = ET.tostring(root, encoding="unicode") + "\n"

    ref_buf = raster_core.render_svg_to_rgba(sanitized, 256, 256, ssaa=2)
    cand_buf = raster_core.render_svg_to_rgba(candidate_svg, 256, 256, ssaa=2)
    ref_stats = raster_core.analyze_rgba(ref_buf, 256, 256, edge_gutter=0)
    cand_stats = raster_core.analyze_rgba(cand_buf, 256, 256, edge_gutter=0)
    cmp_metrics, _, _, _ = raster_core.compare_rgba(cand_buf, ref_buf, 256, 256)

    bbox_drift = 0.0
    if ref_stats["bbox"] and cand_stats["bbox"]:
        rb, cb = ref_stats["bbox"], cand_stats["bbox"]
        bbox_drift = float(
            max(
                abs(rb["min_x"] - cb["min_x"]),
                abs(rb["min_y"] - cb["min_y"]),
                abs(rb["max_x"] - cb["max_x"]),
                abs(rb["max_y"] - cb["max_y"]),
            )
        )
    elif bool(ref_stats["bbox"]) != bool(cand_stats["bbox"]):
        bbox_drift = 256.0

    oc_r = ref_stats["optical_centroid"]
    oc_c = cand_stats["optical_centroid"]
    centroid_drift = math.hypot(oc_r["x"] - oc_c["x"], oc_r["y"] - oc_c["y"])

    reasons: list[str] = []
    if cmp_metrics["mean_rgb_delta"] > max_mean_delta:
        reasons.append(f"mean_rgb_delta {cmp_metrics['mean_rgb_delta']} > {max_mean_delta}")
    if bbox_drift > max_bbox_drift:
        reasons.append(f"bbox_drift {bbox_drift}px > {max_bbox_drift}px")
    if centroid_drift > max_centroid_drift:
        reasons.append(f"centroid_drift {centroid_drift:.2f}px > {max_centroid_drift}px")

    accepted = len(reasons) == 0
    final_svg = candidate_svg if accepted else sanitized
    report = {
        "decision": "accepted" if accepted else "rejected_kept_sanitized",
        "reasons": reasons,
        "bytes_before": len(svg_text.encode("utf-8")),
        "bytes_after": len(final_svg.encode("utf-8")),
        "sanitized_actions": sec_notes + prune_notes,
        "drift": {
            "mean_rgb_delta": cmp_metrics["mean_rgb_delta"],
            "bbox_drift_px": bbox_drift,
            "centroid_drift_px": round(centroid_drift, 3),
        },
    }
    return final_svg, report


def main() -> int:
    parser = argparse.ArgumentParser(description="Optimize and sanitize SVG with bounded pixel-drift verification")
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--simplify-tol", type=float, default=0.0)
    parser.add_argument("--precision", type=int, default=2)
    parser.add_argument("--max-mean-delta", type=float, default=1.2)
    parser.add_argument("--max-bbox-drift", type=float, default=2.0)
    parser.add_argument("--max-centroid-drift", type=float, default=2.0)
    args = parser.parse_args()

    src_text = Path(args.input).resolve().read_text(encoding="utf-8")
    out_svg, report = optimize_svg(
        src_text,
        simplify_tol=args.simplify_tol,
        precision=args.precision,
        max_mean_delta=args.max_mean_delta,
        max_bbox_drift=args.max_bbox_drift,
        max_centroid_drift=args.max_centroid_drift,
    )
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(out_svg, encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Pure-stdlib SVG parser, geometry analyzer, security sanitizer, and color math for logocraft."""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Any

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"

NAMED_COLORS: dict[str, tuple[int, int, int, int]] = {
    "black": (0, 0, 0, 255),
    "white": (255, 255, 255, 255),
    "red": (255, 0, 0, 255),
    "green": (0, 128, 0, 255),
    "blue": (0, 0, 255, 255),
    "yellow": (255, 255, 0, 255),
    "cyan": (0, 255, 255, 255),
    "magenta": (255, 0, 255, 255),
    "gray": (128, 128, 128, 255),
    "grey": (128, 128, 128, 255),
    "silver": (192, 192, 192, 255),
    "navy": (0, 0, 128, 255),
    "teal": (0, 128, 128, 255),
    "orange": (255, 165, 0, 255),
    "transparent": (0, 0, 0, 0),
}

BANNED_TAGS = {"script", "foreignobject", "animate", "animatetransform", "animatemotion", "set"}
BANNED_ATTR_PREFIXES = ("on",)
MATERIAL_CLASS_TOKENS = (
    "glass",
    "highlight",
    "shine",
    "sheen",
    "bevel",
    "shadow",
    "glow",
    "specular",
    "blur",
)


def local_tag(tag: str) -> str:
    """Strip XML namespace prefix from an ElementTree tag."""
    return tag.split("}", 1)[-1] if "}" in tag else tag


def clamp_byte(value: float) -> int:
    """Clamp a float into 0..255 integer byte range."""
    return max(0, min(255, int(round(value))))


def parse_color(
    raw: str | None,
    current_color: tuple[int, int, int, int] = (0, 0, 0, 255),
) -> tuple[int, int, int, int] | None:
    """Parse CSS hex, rgb/rgba, or named color to (r, g, b, a), or None for 'none'."""
    if raw is None:
        return None
    val = raw.strip()
    if not val or val.lower() == "none":
        return None
    low = val.lower()
    if low == "currentcolor":
        return current_color
    if low in NAMED_COLORS:
        return NAMED_COLORS[low]
    if val.startswith("#"):
        hex_part = val[1:]
        if len(hex_part) == 3:
            r, g, b = (int(c * 2, 16) for c in hex_part)
            return (r, g, b, 255)
        if len(hex_part) == 4:
            r, g, b, a = (int(c * 2, 16) for c in hex_part)
            return (r, g, b, a)
        if len(hex_part) == 6:
            return (
                int(hex_part[0:2], 16),
                int(hex_part[2:4], 16),
                int(hex_part[4:6], 16),
                255,
            )
        if len(hex_part) == 8:
            return (
                int(hex_part[0:2], 16),
                int(hex_part[2:4], 16),
                int(hex_part[4:6], 16),
                int(hex_part[6:8], 16),
            )
        raise ValueError(f"Unsupported hex color: {raw}")

    rgb_match = re.match(r"^rgba?\(([^)]+)\)$", low)
    if rgb_match:
        parts = [p.strip() for p in rgb_match.group(1).split(",")]
        if len(parts) not in (3, 4):
            raise ValueError(f"Invalid rgb/rgba color: {raw}")
        comps = []
        for idx, p in enumerate(parts):
            if idx < 3:
                if p.endswith("%"):
                    comps.append(clamp_byte(float(p[:-1]) * 2.55))
                else:
                    comps.append(clamp_byte(float(p)))
            else:
                a_val = float(p[:-1]) / 100.0 if p.endswith("%") else float(p)
                comps.append(clamp_byte(a_val * 255.0))
        if len(comps) == 3:
            comps.append(255)
        return (comps[0], comps[1], comps[2], comps[3])
    return None


def rgba_to_hex(rgba: tuple[int, int, int, int]) -> str:
    """Format an (r, g, b, a) tuple as #RRGGBB."""
    return f"#{rgba[0]:02X}{rgba[1]:02X}{rgba[2]:02X}"


def srgb_channel_to_linear(channel_0_255: float) -> float:
    """Convert sRGB 0..255 value to linear luminance component."""
    c = channel_0_255 / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(rgba: tuple[int, int, int, int]) -> float:
    """Compute WCAG 2.1 relative luminance in [0, 1]."""
    r = srgb_channel_to_linear(rgba[0])
    g = srgb_channel_to_linear(rgba[1])
    b = srgb_channel_to_linear(rgba[2])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def wcag_contrast(fg: tuple[int, int, int, int], bg: tuple[int, int, int, int]) -> float:
    """Compute WCAG 2.1 contrast ratio between two opaque colors."""
    l1 = relative_luminance(fg)
    l2 = relative_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


# 2D affine matrix [a, b, c, d, e, f] mapping (x, y) -> (a*x + c*y + e, b*x + d*y + f)
Matrix = tuple[float, float, float, float, float, float]
IDENTITY_MATRIX: Matrix = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def mat_mul(m1: Matrix, m2: Matrix) -> Matrix:
    """Multiply two 2D affine transform matrices."""
    a1, b1, c1, d1, e1, f1 = m1
    a2, b2, c2, d2, e2, f2 = m2
    return (
        a1 * a2 + c1 * b2,
        b1 * a2 + d1 * b2,
        a1 * c2 + c1 * d2,
        b1 * c2 + d1 * d2,
        a1 * e2 + c1 * f2 + e1,
        b1 * e2 + d1 * f2 + f1,
    )


def apply_matrix(m: Matrix, x: float, y: float) -> tuple[float, float]:
    """Transform a 2D point by affine matrix m."""
    a, b, c, d, e, f = m
    return (a * x + c * y + e, b * x + d * y + f)


def parse_transform(raw: str | None) -> Matrix:
    """Parse an SVG transform attribute string into a single affine matrix."""
    if not raw:
        return IDENTITY_MATRIX
    mat = IDENTITY_MATRIX
    for fn, args_str in re.findall(r"([a-zA-Z]+)\s*\(([^)]*)\)", raw):
        nums = [float(x) for x in re.findall(r"[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?", args_str)]
        op = fn.lower()
        step = IDENTITY_MATRIX
        if op == "matrix" and len(nums) >= 6:
            step = (nums[0], nums[1], nums[2], nums[3], nums[4], nums[5])
        elif op == "translate" and len(nums) >= 1:
            tx = nums[0]
            ty = nums[1] if len(nums) > 1 else 0.0
            step = (1.0, 0.0, 0.0, 1.0, tx, ty)
        elif op == "scale" and len(nums) >= 1:
            sx = nums[0]
            sy = nums[1] if len(nums) > 1 else sx
            step = (sx, 0.0, 0.0, sy, 0.0, 0.0)
        elif op == "rotate" and len(nums) >= 1:
            rad = math.radians(nums[0])
            cos_a, sin_a = math.cos(rad), math.sin(rad)
            rot = (cos_a, sin_a, -sin_a, cos_a, 0.0, 0.0)
            if len(nums) >= 3:
                cx, cy = nums[1], nums[2]
                step = mat_mul((1.0, 0.0, 0.0, 1.0, cx, cy), mat_mul(rot, (1.0, 0.0, 0.0, 1.0, -cx, -cy)))
            else:
                step = rot
        elif op == "skewx" and len(nums) >= 1:
            step = (1.0, 0.0, math.tan(math.radians(nums[0])), 1.0, 0.0, 0.0)
        elif op == "skewy" and len(nums) >= 1:
            step = (1.0, math.tan(math.radians(nums[0])), 0.0, 1.0, 0.0, 0.0)
        mat = mat_mul(mat, step)
    return mat


def _tokenize_path(d: str) -> list[str]:
    """Tokenize SVG path d attribute into command letters and float strings."""
    return re.findall(r"[AaCcHhLlMmQqSsTtVvZz]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?", d)


def _flatten_cubic(
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    p3: tuple[float, float],
    tol: float = 0.25,
    depth: int = 0,
) -> list[tuple[float, float]]:
    """Adaptively flatten a cubic Bezier curve into polyline points (excluding p0)."""
    dx = p3[0] - p0[0]
    dy = p3[1] - p0[1]
    d1 = abs((p1[0] - p3[0]) * dy - (p1[1] - p3[1]) * dx)
    d2 = abs((p2[0] - p3[0]) * dy - (p2[1] - p3[1]) * dx)
    denom = math.hypot(dx, dy)
    flat_err = (d1 + d2) / denom if denom > 1e-9 else max(
        math.hypot(p1[0] - p0[0], p1[1] - p0[1]),
        math.hypot(p2[0] - p0[0], p2[1] - p0[1]),
    )
    if flat_err <= tol or depth >= 10:
        return [p3]
    p01 = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5)
    p12 = ((p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5)
    p23 = ((p2[0] + p3[0]) * 0.5, (p2[1] + p3[1]) * 0.5)
    p012 = ((p01[0] + p12[0]) * 0.5, (p01[1] + p12[1]) * 0.5)
    p123 = ((p12[0] + p23[0]) * 0.5, (p12[1] + p23[1]) * 0.5)
    mid = ((p012[0] + p123[0]) * 0.5, (p012[1] + p123[1]) * 0.5)
    return _flatten_cubic(p0, p01, p012, mid, tol, depth + 1) + _flatten_cubic(mid, p123, p23, p3, tol, depth + 1)


def _flatten_quad(
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    tol: float = 0.25,
) -> list[tuple[float, float]]:
    """Convert quadratic Bezier to exact degree-elevated cubic and flatten."""
    c1 = (p0[0] + (2.0 / 3.0) * (p1[0] - p0[0]), p0[1] + (2.0 / 3.0) * (p1[1] - p0[1]))
    c2 = (p2[0] + (2.0 / 3.0) * (p1[0] - p2[0]), p2[1] + (2.0 / 3.0) * (p1[1] - p2[1]))
    return _flatten_cubic(p0, c1, c2, p2, tol)


def _flatten_arc(
    p0: tuple[float, float],
    rx: float,
    ry: float,
    x_rot_deg: float,
    large_arc: int,
    sweep: int,
    p1: tuple[float, float],
    tol: float = 0.25,
) -> list[tuple[float, float]]:
    """Implement W3C SVG elliptical arc parameterization and flatten to points."""
    x1, y1 = p0
    x2, y2 = p1
    if math.hypot(x2 - x1, y2 - y1) < 1e-9:
        return []
    rx, ry = abs(rx), abs(ry)
    if rx < 1e-9 or ry < 1e-9:
        return [p1]

    phi = math.radians(x_rot_deg % 360.0)
    cos_p, sin_p = math.cos(phi), math.sin(phi)
    dx2, dy2 = (x1 - x2) * 0.5, (y1 - y2) * 0.5
    x1p = cos_p * dx2 + sin_p * dy2
    y1p = -sin_p * dx2 + cos_p * dy2

    lam = (x1p * x1p) / (rx * rx) + (y1p * y1p) / (ry * ry)
    if lam > 1.0:
        scale = math.sqrt(lam)
        rx *= scale
        ry *= scale

    rx2, ry2 = rx * rx, ry * ry
    x1p2, y1p2 = x1p * x1p, y1p * y1p
    num = max(0.0, rx2 * ry2 - rx2 * y1p2 - ry2 * x1p2)
    den = rx2 * y1p2 + ry2 * x1p2
    factor = math.sqrt(num / den) if den > 1e-12 else 0.0
    if large_arc == sweep:
        factor = -factor

    cxp = factor * (rx * y1p) / ry
    cyp = factor * (-ry * x1p) / rx
    cx = cos_p * cxp - sin_p * cyp + (x1 + x2) * 0.5
    cy = sin_p * cxp + cos_p * cyp + (y1 + y2) * 0.5

    def vec_angle(ux: float, uy: float, vx: float, vy: float) -> float:
        dot = ux * vx + uy * vy
        mag = math.hypot(ux, uy) * math.hypot(vx, vy)
        cos_v = max(-1.0, min(1.0, dot / mag)) if mag > 1e-12 else 1.0
        ang = math.acos(cos_v)
        return -ang if (ux * vy - uy * vx) < 0 else ang

    theta1 = vec_angle(1.0, 0.0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dtheta = vec_angle((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not sweep and dtheta > 0:
        dtheta -= 2.0 * math.pi
    elif sweep and dtheta < 0:
        dtheta += 2.0 * math.pi

    steps = max(4, int(math.ceil(abs(dtheta) / (math.pi / 16.0))))
    if tol < 0.2:
        steps = max(steps, 16)
    pts: list[tuple[float, float]] = []
    for i in range(1, steps + 1):
        t = theta1 + dtheta * (i / steps)
        ex = rx * math.cos(t)
        ey = ry * math.sin(t)
        pts.append((cos_p * ex - sin_p * ey + cx, sin_p * ex + cos_p * ey + cy))
    pts[-1] = p1
    return pts


def _read_arc_args(tokens: list[str], idx: int) -> tuple[list[float], int]:
    """Parse 7 SVG arc parameters, splitting compact '01' flag pairs if unspaced."""
    vals: list[float] = []
    while len(vals) < 7 and idx < len(tokens):
        tok = tokens[idx]
        if tok[0].isalpha():
            raise ValueError(f"Incomplete arc command near token {tok}")
        idx += 1
        # Flag arguments are at positions 3 and 4; SVG allows compressed flags like '01' or '0150'
        if len(vals) in (3, 4) and len(tok) > 1 and tok[0] in "01" and "." not in tok and tok[0] not in "+-":
            vals.append(float(tok[0]))
            rest = tok[1:]
            if len(vals) == 4 and len(rest) >= 1 and rest[0] in "01":
                vals.append(float(rest[0]))
                rem = rest[1:]
                if rem:
                    vals.append(float(rem))
            else:
                vals.append(float(rest))
        else:
            vals.append(float(tok))
    if len(vals) < 7:
        raise ValueError("Truncated arc command")
    return vals[:7], idx


@dataclass
class Subpath:
    points: list[tuple[float, float]] = field(default_factory=list)
    closed: bool = False


def parse_path_to_subpaths(d: str, tol: float = 0.25) -> tuple[list[Subpath], dict[str, int]]:
    """Parse SVG path data into flattened Subpath list and raw command histogram."""
    tokens = _tokenize_path(d)
    counts: dict[str, int] = {}
    subpaths: list[Subpath] = []
    curr_sp: Subpath | None = None
    cx, cy = 0.0, 0.0
    sx, sy = 0.0, 0.0
    last_ctrl_c: tuple[float, float] | None = None
    last_ctrl_q: tuple[float, float] | None = None
    last_cmd = ""

    idx = 0
    cmd = ""
    while idx < len(tokens):
        tok = tokens[idx]
        if tok.isalpha():
            cmd = tok
            idx += 1
            counts[cmd.upper()] = counts.get(cmd.upper(), 0) + 1
            if cmd in ("Z", "z"):
                if curr_sp is not None:
                    curr_sp.closed = True
                cx, cy = sx, sy
                last_ctrl_c = None
                last_ctrl_q = None
                last_cmd = cmd
                continue
        else:
            if not cmd:
                raise ValueError(f"Path starts with number instead of command: {tok}")
            if cmd == "M":
                cmd = "L"
            elif cmd == "m":
                cmd = "l"
            counts[cmd.upper()] = counts.get(cmd.upper(), 0) + 1

        is_rel = cmd.islower()
        ucmd = cmd.upper()

        def next_float() -> float:
            nonlocal idx
            if idx >= len(tokens) or tokens[idx].isalpha():
                raise ValueError(f"Expected numeric argument for {cmd}")
            v = float(tokens[idx])
            idx += 1
            return v

        if ucmd == "M":
            x, y = next_float(), next_float()
            if is_rel and (curr_sp is not None or last_cmd != ""):
                x += cx
                y += cy
            curr_sp = Subpath(points=[(x, y)], closed=False)
            subpaths.append(curr_sp)
            cx, cy = x, y
            sx, sy = x, y
            last_ctrl_c = None
            last_ctrl_q = None
        elif ucmd == "L":
            x, y = next_float(), next_float()
            if is_rel:
                x += cx
                y += cy
            if curr_sp is None:
                curr_sp = Subpath(points=[(cx, cy)], closed=False)
                subpaths.append(curr_sp)
            curr_sp.points.append((x, y))
            cx, cy = x, y
            last_ctrl_c = None
            last_ctrl_q = None
        elif ucmd == "H":
            x = next_float()
            if is_rel:
                x += cx
            if curr_sp is None:
                curr_sp = Subpath(points=[(cx, cy)], closed=False)
                subpaths.append(curr_sp)
            curr_sp.points.append((x, cy))
            cx = x
            last_ctrl_c = None
            last_ctrl_q = None
        elif ucmd == "V":
            y = next_float()
            if is_rel:
                y += cy
            if curr_sp is None:
                curr_sp = Subpath(points=[(cx, cy)], closed=False)
                subpaths.append(curr_sp)
            curr_sp.points.append((cx, y))
            cy = y
            last_ctrl_c = None
            last_ctrl_q = None
        elif ucmd == "C":
            x1, y1, x2, y2, x, y = next_float(), next_float(), next_float(), next_float(), next_float(), next_float()
            if is_rel:
                x1, y1, x2, y2, x, y = x1 + cx, y1 + cy, x2 + cx, y2 + cy, x + cx, y + cy
            if curr_sp is None:
                curr_sp = Subpath(points=[(cx, cy)], closed=False)
                subpaths.append(curr_sp)
            curr_sp.points.extend(_flatten_cubic((cx, cy), (x1, y1), (x2, y2), (x, y), tol))
            last_ctrl_c = (x2, y2)
            last_ctrl_q = None
            cx, cy = x, y
        elif ucmd == "S":
            x2, y2, x, y = next_float(), next_float(), next_float(), next_float()
            if is_rel:
                x2, y2, x, y = x2 + cx, y2 + cy, x + cx, y + cy
            if last_cmd.upper() in ("C", "S") and last_ctrl_c is not None:
                x1, y1 = 2 * cx - last_ctrl_c[0], 2 * cy - last_ctrl_c[1]
            else:
                x1, y1 = cx, cy
            if curr_sp is None:
                curr_sp = Subpath(points=[(cx, cy)], closed=False)
                subpaths.append(curr_sp)
            curr_sp.points.extend(_flatten_cubic((cx, cy), (x1, y1), (x2, y2), (x, y), tol))
            last_ctrl_c = (x2, y2)
            last_ctrl_q = None
            cx, cy = x, y
        elif ucmd == "Q":
            x1, y1, x, y = next_float(), next_float(), next_float(), next_float()
            if is_rel:
                x1, y1, x, y = x1 + cx, y1 + cy, x + cx, y + cy
            if curr_sp is None:
                curr_sp = Subpath(points=[(cx, cy)], closed=False)
                subpaths.append(curr_sp)
            curr_sp.points.extend(_flatten_quad((cx, cy), (x1, y1), (x, y), tol))
            last_ctrl_q = (x1, y1)
            last_ctrl_c = None
            cx, cy = x, y
        elif ucmd == "T":
            x, y = next_float(), next_float()
            if is_rel:
                x, y = x + cx, y + cy
            if last_cmd.upper() in ("Q", "T") and last_ctrl_q is not None:
                x1, y1 = 2 * cx - last_ctrl_q[0], 2 * cy - last_ctrl_q[1]
            else:
                x1, y1 = cx, cy
            if curr_sp is None:
                curr_sp = Subpath(points=[(cx, cy)], closed=False)
                subpaths.append(curr_sp)
            curr_sp.points.extend(_flatten_quad((cx, cy), (x1, y1), (x, y), tol))
            last_ctrl_q = (x1, y1)
            last_ctrl_c = None
            cx, cy = x, y
        elif ucmd == "A":
            vals, idx = _read_arc_args(tokens, idx)
            rx, ry, xrot, la, sw, x, y = vals
            if is_rel:
                x += cx
                y += cy
            if curr_sp is None:
                curr_sp = Subpath(points=[(cx, cy)], closed=False)
                subpaths.append(curr_sp)
            curr_sp.points.extend(_flatten_arc((cx, cy), rx, ry, xrot, int(la != 0), int(sw != 0), (x, y), tol))
            cx, cy = x, y
            last_ctrl_c = None
            last_ctrl_q = None
        last_cmd = cmd

    return subpaths, counts


def _parse_num_attr(attrib: dict[str, str], key: str, default: float = 0.0) -> float:
    raw = attrib.get(key)
    if raw is None or not raw.strip():
        return default
    m = re.match(r"^\s*([-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?)", raw)
    return float(m.group(1)) if m else default


def _rect_subpaths(attrib: dict[str, str]) -> list[Subpath]:
    x = _parse_num_attr(attrib, "x", 0.0)
    y = _parse_num_attr(attrib, "y", 0.0)
    w = _parse_num_attr(attrib, "width", 0.0)
    h = _parse_num_attr(attrib, "height", 0.0)
    if w <= 0 or h <= 0:
        return []
    rx = _parse_num_attr(attrib, "rx", -1.0)
    ry = _parse_num_attr(attrib, "ry", -1.0)
    if rx < 0 and ry < 0:
        return [Subpath(points=[(x, y), (x + w, y), (x + w, y + h), (x, y + h)], closed=True)]
    if rx < 0:
        rx = ry
    elif ry < 0:
        ry = rx
    rx = min(rx, w * 0.5)
    ry = min(ry, h * 0.5)
    if rx <= 1e-6 or ry <= 1e-6:
        return [Subpath(points=[(x, y), (x + w, y), (x + w, y + h), (x, y + h)], closed=True)]
    pts: list[tuple[float, float]] = [(x + rx, y), (x + w - rx, y)]
    pts.extend(_flatten_arc((x + w - rx, y), rx, ry, 0, 0, 1, (x + w, y + ry)))
    pts.append((x + w, y + h - ry))
    pts.extend(_flatten_arc((x + w, y + h - ry), rx, ry, 0, 0, 1, (x + w - rx, y + h)))
    pts.append((x + rx, y + h))
    pts.extend(_flatten_arc((x + rx, y + h), rx, ry, 0, 0, 1, (x, y + h - ry)))
    pts.append((x, y + ry))
    pts.extend(_flatten_arc((x, y + ry), rx, ry, 0, 0, 1, (x + rx, y)))
    return [Subpath(points=pts, closed=True)]


def _ellipse_subpaths(cx: float, cy: float, rx: float, ry: float, segments: int = 64) -> list[Subpath]:
    if rx <= 0 or ry <= 0:
        return []
    pts = [
        (cx + rx * math.cos(2.0 * math.pi * i / segments), cy + ry * math.sin(2.0 * math.pi * i / segments))
        for i in range(segments)
    ]
    return [Subpath(points=pts, closed=True)]


def _points_attr_subpaths(raw: str, closed: bool) -> list[Subpath]:
    nums = [float(v) for v in re.findall(r"[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?", raw or "")]
    pts = [(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
    return [Subpath(points=pts, closed=closed)] if pts else []


@dataclass
class GradientStop:
    offset: float
    color: tuple[int, int, int, int]


@dataclass
class GradientDef:
    kind: str  # "linear" or "radial"
    units: str  # "objectBoundingBox" or "userSpaceOnUse"
    coords: tuple[float, ...]  # (x1, y1, x2, y2) or (cx, cy, r, fx, fy)
    stops: list[GradientStop]


@dataclass
class DrawableShape:
    tag: str
    subpaths: list[Subpath]
    fill: str | None
    fill_rule: str
    fill_opacity: float
    stroke: str | None
    stroke_width: float
    stroke_opacity: float
    opacity: float
    clip_id: str | None
    command_counts: dict[str, int] = field(default_factory=dict)


@dataclass
class ParsedSvg:
    width: float
    height: float
    viewbox: tuple[float, float, float, float]
    shapes: list[DrawableShape]
    gradients: dict[str, GradientDef]
    clips: dict[str, list[DrawableShape]]
    security_issues: list[str]
    material_warnings: list[str]
    has_text: bool
    primitive_count: int
    distinct_colors: list[str]
    path_metrics: list[dict[str, Any]]


def _parse_style(style_str: str | None) -> dict[str, str]:
    out: dict[str, str] = {}
    if not style_str:
        return out
    for decl in style_str.split(";"):
        if ":" in decl:
            k, v = decl.split(":", 1)
            out[k.strip().lower()] = v.strip()
    return out


def _resolve_paint_attr(el_attrib: dict[str, str], style: dict[str, str], parent_props: dict[str, str], key: str, default: str | None = None) -> str | None:
    if key in style:
        return style[key]
    if key in el_attrib:
        return el_attrib[key]
    return parent_props.get(key, default)


def _extract_url_id(val: str | None) -> str | None:
    if not val:
        return None
    m = re.match(r"^\s*url\(#([^)]+)\)\s*$", val.strip())
    return m.group(1) if m else None


def _parse_gradient(el: ET.Element) -> GradientDef | None:
    tag = local_tag(el.tag).lower()
    units = el.attrib.get("gradientUnits", "objectBoundingBox")
    stops: list[GradientStop] = []
    for child in el:
        if local_tag(child.tag).lower() == "stop":
            st = _parse_style(child.attrib.get("style"))
            raw_off = child.attrib.get("offset", "0").strip()
            off = float(raw_off[:-1]) / 100.0 if raw_off.endswith("%") else float(raw_off)
            raw_col = st.get("stop-color", child.attrib.get("stop-color", "#000000"))
            raw_op = float(st.get("stop-opacity", child.attrib.get("stop-opacity", "1")))
            rgba = parse_color(raw_col) or (0, 0, 0, 255)
            stops.append(GradientStop(offset=max(0.0, min(1.0, off)), color=(rgba[0], rgba[1], rgba[2], clamp_byte(rgba[3] * raw_op))))
    stops.sort(key=lambda s: s.offset)
    if not stops:
        return None
    if tag == "lineargradient":
        def pct_or_num(attr: str, default: float) -> float:
            raw = el.attrib.get(attr)
            if raw is None:
                return default
            raw = raw.strip()
            if raw.endswith("%"):
                return float(raw[:-1]) / 100.0
            return float(raw)

        coords = (
            pct_or_num("x1", 0.0),
            pct_or_num("y1", 0.0),
            pct_or_num("x2", 1.0 if units == "objectBoundingBox" else 1024.0),
            pct_or_num("y2", 0.0),
        )
        return GradientDef(kind="linear", units=units, coords=coords, stops=stops)
    if tag == "radialgradient":
        def pct_or_num_r(attr: str, default: float) -> float:
            raw = el.attrib.get(attr)
            if raw is None:
                return default
            raw = raw.strip()
            return float(raw[:-1]) / 100.0 if raw.endswith("%") else float(raw)

        cx = pct_or_num_r("cx", 0.5)
        cy = pct_or_num_r("cy", 0.5)
        r = pct_or_num_r("r", 0.5)
        fx = pct_or_num_r("fx", cx)
        fy = pct_or_num_r("fy", cy)
        return GradientDef(kind="radial", units=units, coords=(cx, cy, r, fx, fy), stops=stops)
    return None


def parse_svg(svg_text: str, flatten_tol: float = 0.25) -> ParsedSvg:
    """Parse an SVG document string into structured shapes, defs, metrics, and security/material findings."""
    root = ET.fromstring(svg_text)
    if local_tag(root.tag).lower() != "svg":
        raise ValueError("Root element must be <svg>")

    vb_raw = root.attrib.get("viewBox")
    if vb_raw:
        vb_parts = [float(v) for v in re.split(r"[,\s]+", vb_raw.strip()) if v]
        if len(vb_parts) != 4 or vb_parts[2] <= 0 or vb_parts[3] <= 0:
            raise ValueError(f"Invalid viewBox: {vb_raw}")
        vx, vy, vw, vh = vb_parts
    else:
        vx, vy = 0.0, 0.0
        vw = _parse_num_attr(root.attrib, "width", 1024.0)
        vh = _parse_num_attr(root.attrib, "height", vw)

    width = _parse_num_attr(root.attrib, "width", vw)
    height = _parse_num_attr(root.attrib, "height", vh)
    base_matrix: Matrix = (1.0, 0.0, 0.0, 1.0, -vx, -vy)

    security_issues: list[str] = []
    material_warnings: list[str] = []
    gradients: dict[str, GradientDef] = {}
    clips: dict[str, list[DrawableShape]] = {}
    shapes: list[DrawableShape] = []
    path_metrics: list[dict[str, Any]] = []
    has_text = False
    distinct_colors: set[str] = set()

    def scan_security(el: ET.Element) -> None:
        tag = local_tag(el.tag).lower()
        if tag in BANNED_TAGS:
            security_issues.append(f"Disallowed element <{tag}>")
        if tag in ("image", "use"):
            href = el.attrib.get("href") or el.attrib.get(f"{{{XLINK_NS}}}href") or ""
            if re.match(r"^\s*(?:https?:|file:|data:|javascript:)", href, re.I):
                security_issues.append(f"External or embedded URI href in <{tag}>: {href[:40]}")
            elif tag == "image":
                security_issues.append("Embedded raster <image> inside vector mark")
        for attr_name, attr_val in el.attrib.items():
            aname = local_tag(attr_name).lower()
            if any(aname.startswith(p) for p in BANNED_ATTR_PREFIXES):
                security_issues.append(f"Inline script handler attribute '{aname}'")
            if aname == "href" and re.match(r"^\s*(?:https?:|file:|javascript:)", attr_val, re.I):
                security_issues.append(f"External URI attribute {aname}='{attr_val[:40]}'")
        if tag in ("filter", "mask"):
            material_warnings.append(f"Filter or raster mask <{tag}> reduces vector portability")
        id_cls = f"{el.attrib.get('id', '')} {el.attrib.get('class', '')}".lower()
        if any(tok in id_cls for tok in MATERIAL_CLASS_TOKENS):
            material_warnings.append(f"Material-named element id/class '{id_cls.strip()}'")

    def collect_shape(
        el: ET.Element,
        cur_mat: Matrix,
        parent_props: dict[str, str],
        clip_id: str | None,
        target_list: list[DrawableShape],
        record_metrics: bool,
    ) -> None:
        nonlocal has_text
        scan_security(el)
        tag = local_tag(el.tag).lower()
        style = _parse_style(el.attrib.get("style"))
        el_mat = mat_mul(cur_mat, parse_transform(el.attrib.get("transform")))

        props = dict(parent_props)
        for prop_key in ("fill", "fill-rule", "fill-opacity", "stroke", "stroke-width", "stroke-opacity", "opacity", "color"):
            val = _resolve_paint_attr(el.attrib, style, parent_props, prop_key)
            if val is not None:
                props[prop_key] = val

        local_clip = _extract_url_id(_resolve_paint_attr(el.attrib, style, {}, "clip-path")) or clip_id

        if tag in ("defs",):
            for child in el:
                scan_security(child)
                ctag = local_tag(child.tag).lower()
                cid = child.attrib.get("id")
                if ctag in ("lineargradient", "radialgradient") and cid:
                    grad = _parse_gradient(child)
                    if grad:
                        gradients[cid] = grad
                elif ctag == "clippath" and cid:
                    clip_shapes: list[DrawableShape] = []
                    for cnode in child:
                        collect_shape(cnode, base_matrix, {}, None, clip_shapes, False)
                    clips[cid] = clip_shapes
            return

        if tag in ("lineargradient", "radialgradient"):
            cid = el.attrib.get("id")
            if cid:
                grad = _parse_gradient(el)
                if grad:
                    gradients[cid] = grad
            return

        if tag == "clippath":
            cid = el.attrib.get("id")
            if cid:
                clip_shapes = []
                for cnode in el:
                    collect_shape(cnode, base_matrix, {}, None, clip_shapes, False)
                clips[cid] = clip_shapes
            return

        if tag == "text":
            has_text = True
            return

        if tag in ("g", "svg", "a"):
            for child in el:
                collect_shape(child, el_mat, props, local_clip, target_list, record_metrics)
            return

        raw_subpaths: list[Subpath] = []
        cmd_counts: dict[str, int] = {}
        if tag == "path":
            d = el.attrib.get("d", "")
            raw_subpaths, cmd_counts = parse_path_to_subpaths(d, flatten_tol)
        elif tag == "rect":
            raw_subpaths = _rect_subpaths(el.attrib)
        elif tag == "circle":
            cx = _parse_num_attr(el.attrib, "cx", 0.0)
            cy = _parse_num_attr(el.attrib, "cy", 0.0)
            r = _parse_num_attr(el.attrib, "r", 0.0)
            raw_subpaths = _ellipse_subpaths(cx, cy, r, r)
        elif tag == "ellipse":
            cx = _parse_num_attr(el.attrib, "cx", 0.0)
            cy = _parse_num_attr(el.attrib, "cy", 0.0)
            rx = _parse_num_attr(el.attrib, "rx", 0.0)
            ry = _parse_num_attr(el.attrib, "ry", 0.0)
            raw_subpaths = _ellipse_subpaths(cx, cy, rx, ry)
        elif tag == "polygon":
            raw_subpaths = _points_attr_subpaths(el.attrib.get("points", ""), closed=True)
        elif tag == "polyline":
            raw_subpaths = _points_attr_subpaths(el.attrib.get("points", ""), closed=False)
        elif tag == "line":
            x1 = _parse_num_attr(el.attrib, "x1", 0.0)
            y1 = _parse_num_attr(el.attrib, "y1", 0.0)
            x2 = _parse_num_attr(el.attrib, "x2", 0.0)
            y2 = _parse_num_attr(el.attrib, "y2", 0.0)
            raw_subpaths = [Subpath(points=[(x1, y1), (x2, y2)], closed=False)]
        else:
            return

        transformed: list[Subpath] = [
            Subpath(points=[apply_matrix(el_mat, px, py) for px, py in sp.points], closed=sp.closed)
            for sp in raw_subpaths
            if sp.points
        ]
        if not transformed:
            return

        fill_val = props.get("fill", "#000000")
        stroke_val = props.get("stroke", "none")
        fill_rule = props.get("fill-rule", "nonzero").strip().lower()
        fill_op = _parse_num_attr({"v": props.get("fill-opacity", "1")}, "v", 1.0)
        stroke_w = _parse_num_attr({"v": props.get("stroke-width", "1")}, "v", 1.0)
        stroke_op = _parse_num_attr({"v": props.get("stroke-opacity", "1")}, "v", 1.0)
        op = _parse_num_attr({"v": props.get("opacity", "1")}, "v", 1.0)

        if record_metrics:
            for col_candidate in (fill_val, stroke_val):
                if col_candidate and col_candidate.lower() not in ("none", "transparent") and not col_candidate.startswith("url("):
                    rgba = parse_color(col_candidate)
                    if rgba and rgba[3] > 0:
                        distinct_colors.add(rgba_to_hex(rgba))
            if op < 1.0 or fill_op < 1.0 or stroke_op < 1.0:
                material_warnings.append(f"Partial opacity on <{tag}> can vary across surfaces")
            if stroke_val and stroke_val.lower() != "none" and stroke_w > 0:
                if fill_val and fill_val.lower() == "none":
                    material_warnings.append(f"Stroke-only <{tag}> (stroke-width={stroke_w}); outline marks should be expanded to fills for scale invariance")

            if tag == "path":
                seg_lengths = []
                for sp in transformed:
                    pts = sp.points
                    for i in range(1, len(pts)):
                        seg_lengths.append(math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
                    if sp.closed and len(pts) > 1:
                        seg_lengths.append(math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]))
                nonzero_segs = [s for s in seg_lengths if s > 0]
                micro_thresh = max(1.0, vw * (2.0 / 1024.0))
                micro = [s for s in nonzero_segs if s < micro_thresh]
                total_cmds = sum(cmd_counts.values())
                drawing_cmds = max(0, total_cmds - cmd_counts.get("M", 0) - cmd_counts.get("Z", 0))
                line_cmds = cmd_counts.get("L", 0) + cmd_counts.get("H", 0) + cmd_counts.get("V", 0)
                curve_cmds = sum(cmd_counts.get(k, 0) for k in ("C", "S", "Q", "T", "A"))
                path_metrics.append({
                    "index": len(path_metrics),
                    "command_count": total_cmds,
                    "drawing_command_count": drawing_cmds,
                    "line_command_count": line_cmds,
                    "curve_command_count": curve_cmds,
                    "line_ratio": round(line_cmds / drawing_cmds, 4) if drawing_cmds else 0.0,
                    "flattened_segments": len(nonzero_segs),
                    "micro_segments": len(micro),
                    "micro_ratio": round(len(micro) / len(nonzero_segs), 4) if nonzero_segs else 0.0,
                })

        target_list.append(
            DrawableShape(
                tag=tag,
                subpaths=transformed,
                fill=fill_val,
                fill_rule=fill_rule,
                fill_opacity=fill_op,
                stroke=stroke_val,
                stroke_width=stroke_w,
                stroke_opacity=stroke_op,
                opacity=op,
                clip_id=local_clip,
                command_counts=cmd_counts,
            )
        )

    init_props: dict[str, str] = {}
    if "fill" in root.attrib:
        init_props["fill"] = root.attrib["fill"]
    for child in root:
        collect_shape(child, base_matrix, init_props, None, shapes, True)

    return ParsedSvg(
        width=width,
        height=height,
        viewbox=(vx, vy, vw, vh),
        shapes=shapes,
        gradients=gradients,
        clips=clips,
        security_issues=security_issues,
        material_warnings=material_warnings,
        has_text=has_text,
        primitive_count=len(shapes),
        distinct_colors=sorted(distinct_colors),
        path_metrics=path_metrics,
    )


def sanitize_svg_document(svg_text: str) -> tuple[str, list[str]]:
    """Remove unsafe elements/attributes from an SVG string and return (clean_svg, removed_notes)."""
    ET.register_namespace("", SVG_NS)
    ET.register_namespace("xlink", XLINK_NS)
    root = ET.fromstring(svg_text)
    removed: list[str] = []

    def strip_node(parent: ET.Element) -> None:
        to_remove = []
        for child in list(parent):
            tag = local_tag(child.tag).lower()
            if tag in BANNED_TAGS or tag == "image":
                to_remove.append(child)
                removed.append(f"removed <{tag}>")
                continue
            for attr_key in list(child.attrib.keys()):
                aname = local_tag(attr_key).lower()
                aval = child.attrib[attr_key]
                if any(aname.startswith(p) for p in BANNED_ATTR_PREFIXES):
                    del child.attrib[attr_key]
                    removed.append(f"removed {aname} on <{tag}>")
                elif aname == "href" and re.match(r"^\s*(?:https?:|file:|javascript:|data:)", aval, re.I):
                    del child.attrib[attr_key]
                    removed.append(f"removed external {aname} on <{tag}>")
            strip_node(child)
        for child in to_remove:
            parent.remove(child)

    for attr_key in list(root.attrib.keys()):
        if any(local_tag(attr_key).lower().startswith(p) for p in BANNED_ATTR_PREFIXES):
            del root.attrib[attr_key]
            removed.append(f"removed {local_tag(attr_key)} on <svg>")
    strip_node(root)
    return ET.tostring(root, encoding="unicode") + "\n", removed


def recolor_svg_monochrome(svg_text: str, target_hex: str) -> str:
    """Recolor all visible fills and strokes in an SVG to a single solid hex color."""
    ET.register_namespace("", SVG_NS)
    root = ET.fromstring(svg_text)

    def paint_node(el: ET.Element) -> None:
        tag = local_tag(el.tag).lower()
        if tag in ("defs", "clippath", "mask"):
            return
        style = _parse_style(el.attrib.get("style"))
        if "fill" in style and style["fill"].lower() not in ("none", "transparent"):
            style["fill"] = target_hex
        if "stroke" in style and style["stroke"].lower() not in ("none", "transparent"):
            style["stroke"] = target_hex
        if style:
            el.attrib["style"] = ";".join(f"{k}:{v}" for k, v in style.items())
        if "fill" in el.attrib and el.attrib["fill"].lower() not in ("none", "transparent"):
            el.attrib["fill"] = target_hex
        if "stroke" in el.attrib and el.attrib["stroke"].lower() not in ("none", "transparent"):
            el.attrib["stroke"] = target_hex
        if tag in ("path", "rect", "circle", "ellipse", "polygon", "polyline", "line"):
            if "fill" not in el.attrib and "fill" not in style:
                el.attrib["fill"] = target_hex
        for child in el:
            paint_node(child)

    if "fill" in root.attrib and root.attrib["fill"].lower() not in ("none", "transparent"):
        root.attrib["fill"] = target_hex
    for child in root:
        paint_node(child)
    return ET.tostring(root, encoding="unicode") + "\n"

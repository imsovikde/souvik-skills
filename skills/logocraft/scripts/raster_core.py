#!/usr/bin/env python3
"""Pure-stdlib PNG/ICO codec, supersampled SVG rasterizer, and optical/scale analyzer for logocraft."""

from __future__ import annotations

import math
import struct
import zlib
from collections import deque
from pathlib import Path
from typing import Any

from svg_core import (
    DrawableShape,
    GradientDef,
    ParsedSvg,
    clamp_byte,
    parse_color,
    parse_svg,
)

PNG_SIG = b"\x89PNG\r\n\x1a\n"


def _png_chunk(tag: bytes, payload: bytes) -> bytes:
    crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
    return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)


def encode_png_rgba(rgba: bytes | bytearray, width: int, height: int) -> bytes:
    """Encode tight RGBA8 pixel buffer into a valid PNG byte stream."""
    stride = width * 4
    if len(rgba) != stride * height:
        raise ValueError(f"Expected {stride * height} bytes, got {len(rgba)}")
    raw_rows = bytearray()
    for y in range(height):
        raw_rows.append(0)  # Filter type 0 (None)
        raw_rows.extend(rgba[y * stride : (y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=6)
    return PNG_SIG + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", idat) + _png_chunk(b"IEND", b"")


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def decode_png_rgba(data: bytes) -> tuple[int, int, bytearray]:
    """Decode non-interlaced PNG (color types 0, 2, 3, 4, 6; 8-bit) into RGBA8 bytearray."""
    if not data.startswith(PNG_SIG):
        raise ValueError("Invalid PNG signature")
    pos = 8
    width = height = bit_depth = color_type = interlace = 0
    palette: list[tuple[int, int, int]] = []
    trns = b""
    idat_parts: list[bytes] = []

    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        payload = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _, _, interlace = struct.unpack(">IIBBBBB", payload)
        elif ctype == b"PLTE":
            palette = [(payload[i], payload[i + 1], payload[i + 2]) for i in range(0, len(payload), 3)]
        elif ctype == b"tRNS":
            trns = payload
        elif ctype == b"IDAT":
            idat_parts.append(payload)
        elif ctype == b"IEND":
            break

    if bit_depth != 8 or interlace != 0:
        try:
            from PIL import Image  # optional fallback only for 16-bit/interlaced PNGs
            import io

            im = Image.open(io.BytesIO(data)).convert("RGBA")
            return im.width, im.height, bytearray(im.tobytes())
        except Exception as exc:
            raise ValueError(f"Unsupported PNG bit_depth={bit_depth} interlace={interlace}") from exc

    bpp_map = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
    if color_type not in bpp_map:
        raise ValueError(f"Unsupported PNG color_type={color_type}")
    bpp = bpp_map[color_type]
    raw = zlib.decompress(b"".join(idat_parts))
    stride = width * bpp
    recon = bytearray(height * stride)

    for y in range(height):
        row_in = y * (stride + 1)
        ftype = raw[row_in]
        src = raw[row_in + 1 : row_in + 1 + stride]
        row_out = y * stride
        prev_out = (y - 1) * stride
        for x in range(stride):
            a = recon[row_out + x - bpp] if x >= bpp else 0
            b = recon[prev_out + x] if y > 0 else 0
            c = recon[prev_out + x - bpp] if (y > 0 and x >= bpp) else 0
            val = src[x]
            if ftype == 1:
                val = (val + a) & 0xFF
            elif ftype == 2:
                val = (val + b) & 0xFF
            elif ftype == 3:
                val = (val + ((a + b) >> 1)) & 0xFF
            elif ftype == 4:
                val = (val + _paeth(a, b, c)) & 0xFF
            elif ftype != 0:
                raise ValueError(f"Unsupported PNG filter {ftype}")
            recon[row_out + x] = val

    if color_type == 6:
        return width, height, recon

    out = bytearray(width * height * 4)
    if color_type == 2:
        for i in range(width * height):
            si, di = i * 3, i * 4
            out[di], out[di + 1], out[di + 2], out[di + 3] = recon[si], recon[si + 1], recon[si + 2], 255
    elif color_type == 0:
        for i in range(width * height):
            g = recon[i]
            di = i * 4
            out[di], out[di + 1], out[di + 2], out[di + 3] = g, g, g, 255
    elif color_type == 4:
        for i in range(width * height):
            g, a = recon[i * 2], recon[i * 2 + 1]
            di = i * 4
            out[di], out[di + 1], out[di + 2], out[di + 3] = g, g, g, a
    elif color_type == 3:
        for i in range(width * height):
            idx = recon[i]
            r, g, b = palette[idx] if idx < len(palette) else (0, 0, 0)
            a = trns[idx] if idx < len(trns) else 255
            di = i * 4
            out[di], out[di + 1], out[di + 2], out[di + 3] = r, g, b, a
    return width, height, out


def load_image_rgba(path: Path) -> tuple[int, int, bytearray]:
    """Load PNG (or JPEG/WebP when Pillow is present) into (width, height, RGBA bytearray)."""
    raw = path.read_bytes()
    if raw.startswith(PNG_SIG):
        return decode_png_rgba(raw)
    try:
        from PIL import Image
        import io

        im = Image.open(io.BytesIO(raw)).convert("RGBA")
        return im.width, im.height, bytearray(im.tobytes())
    except Exception as exc:
        raise ValueError(f"Unsupported image format at {path}: {exc}") from exc


def build_ico(png_frames: list[tuple[int, bytes]]) -> bytes:
    """Package [(size_px, png_bytes), ...] into a valid Windows multi-resolution ICO file."""
    count = len(png_frames)
    header = struct.pack("<HHH", 0, 1, count)
    offset = 6 + 16 * count
    entries = bytearray()
    payload = bytearray()
    for size_px, frame_bytes in png_frames:
        dim = 0 if size_px >= 256 else size_px
        entries.extend(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(frame_bytes), offset))
        payload.extend(frame_bytes)
        offset += len(frame_bytes)
    return header + bytes(entries) + bytes(payload)


def _eval_gradient(grad: GradientDef, x: float, y: float, bbox: tuple[float, float, float, float]) -> tuple[int, int, int, int]:
    """Evaluate a linearGradient or radialGradient at canvas point (x, y)."""
    min_x, min_y, max_x, max_y = bbox
    bw = max(1e-6, max_x - min_x)
    bh = max(1e-6, max_y - min_y)

    if grad.kind == "linear":
        x1, y1, x2, y2 = grad.coords
        if grad.units == "objectBoundingBox":
            x1, y1 = min_x + x1 * bw, min_y + y1 * bh
            x2, y2 = min_x + x2 * bw, min_y + y2 * bh
        dx, dy = x2 - x1, y2 - y1
        denom = dx * dx + dy * dy
        t = ((x - x1) * dx + (y - y1) * dy) / denom if denom > 1e-9 else 0.0
    else:
        cx, cy, r, fx, fy = grad.coords
        if grad.units == "objectBoundingBox":
            cx, cy = min_x + cx * bw, min_y + cy * bh
            fx, fy = min_x + fx * bw, min_y + fy * bh
            r = r * max(bw, bh)
        t = math.hypot(x - fx, y - fy) / max(1e-6, r)

    t = max(0.0, min(1.0, t))
    stops = grad.stops
    if t <= stops[0].offset:
        return stops[0].color
    if t >= stops[-1].offset:
        return stops[-1].color
    for i in range(1, len(stops)):
        s0, s1 = stops[i - 1], stops[i]
        if t <= s1.offset:
            span = max(1e-9, s1.offset - s0.offset)
            u = (t - s0.offset) / span
            return tuple(clamp_byte(s0.color[c] + (s1.color[c] - s0.color[c]) * u) for c in range(4))  # type: ignore[return-value]
    return stops[-1].color


def _shape_bbox(shape: DrawableShape) -> tuple[float, float, float, float]:
    xs = [p[0] for sp in shape.subpaths for p in sp.points]
    ys = [p[1] for sp in shape.subpaths for p in sp.points]
    if not xs or not ys:
        return (0.0, 0.0, 0.0, 0.0)
    return (min(xs), min(ys), max(xs), max(ys))


def _blend_pixel(buf: bytearray, offset: int, sr: int, sg: int, sb: int, sa: int) -> None:
    """Alpha-composite straight RGBA pixel (sr, sg, sb, sa) over straight RGBA destination."""
    if sa <= 0:
        return
    if sa >= 255:
        buf[offset] = sr
        buf[offset + 1] = sg
        buf[offset + 2] = sb
        buf[offset + 3] = 255
        return
    da = buf[offset + 3]
    if da == 0:
        buf[offset] = sr
        buf[offset + 1] = sg
        buf[offset + 2] = sb
        buf[offset + 3] = sa
        return
    af = sa / 255.0
    inv = 1.0 - af
    daf = da / 255.0
    out_a = af + daf * inv
    if out_a <= 1e-6:
        buf[offset] = buf[offset + 1] = buf[offset + 2] = buf[offset + 3] = 0
        return
    buf[offset] = clamp_byte((sr * af + buf[offset] * daf * inv) / out_a)
    buf[offset + 1] = clamp_byte((sg * af + buf[offset + 1] * daf * inv) / out_a)
    buf[offset + 2] = clamp_byte((sb * af + buf[offset + 2] * daf * inv) / out_a)
    buf[offset + 3] = clamp_byte(out_a * 255.0)


def _rasterize_shape_mask(
    shape: DrawableShape,
    scale_x: float,
    scale_y: float,
    rw: int,
    rh: int,
) -> tuple[int, int, int, int, bytearray]:
    """Scanline-fill shape subpaths into a tight binary alpha mask (0 or 255) on supersampled grid."""
    b_min_x, b_min_y, b_max_x, b_max_y = _shape_bbox(shape)
    pad = max(2, int(math.ceil(shape.stroke_width * max(scale_x, scale_y))))
    x0 = max(0, int(math.floor(b_min_x * scale_x)) - pad)
    y0 = max(0, int(math.floor(b_min_y * scale_y)) - pad)
    x1 = min(rw - 1, int(math.ceil(b_max_x * scale_x)) + pad)
    y1 = min(rh - 1, int(math.ceil(b_max_y * scale_y)) + pad)
    if x1 < x0 or y1 < y0:
        return (0, 0, 0, 0, bytearray())

    bw = x1 - x0 + 1
    bh = y1 - y0 + 1
    mask = bytearray(bw * bh)

    edges: list[tuple[float, float, float, float, int]] = []
    for sp in shape.subpaths:
        pts = [(px * scale_x, py * scale_y) for px, py in sp.points]
        n = len(pts)
        if n < 2:
            continue
        limit = n if sp.closed or n >= 3 else n - 1
        for i in range(limit):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            if abs(ay - by) < 1e-9:
                continue
            if ay < by:
                edges.append((ay, by, ax, (bx - ax) / (by - ay), 1))
            else:
                edges.append((by, ay, bx, (ax - bx) / (ay - by), -1))

    is_evenodd = shape.fill_rule == "evenodd"
    for row in range(bh):
        py = y0 + row + 0.5
        hits: list[tuple[float, int]] = []
        for ey0, ey1, ex0, inv_slope, dir_sign in edges:
            if ey0 <= py < ey1:
                ix = ex0 + (py - ey0) * inv_slope
                hits.append((ix, dir_sign))
        if not hits:
            continue
        hits.sort(key=lambda h: h[0])
        row_off = row * bw
        if is_evenodd:
            for k in range(0, len(hits) - 1, 2):
                sx = max(0, int(math.ceil(hits[k][0] - 0.5)) - x0)
                ex = min(bw, int(math.ceil(hits[k + 1][0] - 0.5)) - x0)
                if ex > sx:
                    mask[row_off + sx : row_off + ex] = b"\xff" * (ex - sx)
        else:
            winding = 0
            for k in range(len(hits) - 1):
                winding += hits[k][1]
                if winding != 0:
                    sx = max(0, int(math.ceil(hits[k][0] - 0.5)) - x0)
                    ex = min(bw, int(math.ceil(hits[k + 1][0] - 0.5)) - x0)
                    if ex > sx:
                        mask[row_off + sx : row_off + ex] = b"\xff" * (ex - sx)

    return (x0, y0, bw, bh, mask)


def _rasterize_stroke_mask(
    shape: DrawableShape,
    scale_x: float,
    scale_y: float,
    rw: int,
    rh: int,
) -> tuple[int, int, int, int, bytearray]:
    """Rasterize shape stroke segments as filled circular capsules on the supersampled grid."""
    radius = max(0.5, shape.stroke_width * 0.5 * ((scale_x + scale_y) * 0.5))
    b_min_x, b_min_y, b_max_x, b_max_y = _shape_bbox(shape)
    pad = int(math.ceil(radius)) + 2
    x0 = max(0, int(math.floor(b_min_x * scale_x)) - pad)
    y0 = max(0, int(math.floor(b_min_y * scale_y)) - pad)
    x1 = min(rw - 1, int(math.ceil(b_max_x * scale_x)) + pad)
    y1 = min(rh - 1, int(math.ceil(b_max_y * scale_y)) + pad)
    if x1 < x0 or y1 < y0:
        return (0, 0, 0, 0, bytearray())

    bw = x1 - x0 + 1
    bh = y1 - y0 + 1
    mask = bytearray(bw * bh)
    r2 = radius * radius

    for sp in shape.subpaths:
        pts = [(px * scale_x, py * scale_y) for px, py in sp.points]
        n = len(pts)
        if n < 2:
            continue
        seg_count = n if sp.closed else n - 1
        for i in range(seg_count):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            abx, aby = bx - ax, by - ay
            ab2 = abx * abx + aby * aby
            sy_min = max(0, int(math.floor(min(ay, by) - radius)) - y0)
            sy_max = min(bh - 1, int(math.ceil(max(ay, by) + radius)) - y0)
            sx_min = max(0, int(math.floor(min(ax, bx) - radius)) - x0)
            sx_max = min(bw - 1, int(math.ceil(max(ax, bx) + radius)) - x0)
            for row in range(sy_min, sy_max + 1):
                py = y0 + row + 0.5
                row_off = row * bw
                for col in range(sx_min, sx_max + 1):
                    if mask[row_off + col]:
                        continue
                    px = x0 + col + 0.5
                    if ab2 < 1e-9:
                        d2 = (px - ax) ** 2 + (py - ay) ** 2
                    else:
                        t = max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / ab2))
                        dx = px - (ax + t * abx)
                        dy = py - (ay + t * aby)
                        d2 = dx * dx + dy * dy
                    if d2 <= r2:
                        mask[row_off + col] = 255
    return (x0, y0, bw, bh, mask)


def _paint_shape(
    canvas: bytearray,
    rw: int,
    rh: int,
    shape: DrawableShape,
    parsed: ParsedSvg,
    scale_x: float,
    scale_y: float,
    clip_masks: dict[str, bytearray],
) -> None:
    """Paint one shape (fill + optional stroke) onto the supersampled RGBA buffer."""
    _, _, vw, vh = parsed.viewbox
    clip_mask = clip_masks.get(shape.clip_id) if shape.clip_id else None

    def apply_mask_paint(x0: int, y0: int, bw: int, bh: int, mask: bytearray, paint: str, paint_opacity: float) -> None:
        if bw <= 0 or bh <= 0:
            return
        total_op = max(0.0, min(1.0, shape.opacity * paint_opacity))
        if total_op <= 0:
            return
        grad_id = None
        solid_rgba: tuple[int, int, int, int] | None = None
        if paint.startswith("url(#"):
            grad_id = paint[5:-1].strip()
        else:
            solid_rgba = parse_color(paint)
        if grad_id and grad_id not in parsed.gradients:
            return
        if not grad_id and (solid_rgba is None or solid_rgba[3] == 0):
            return
        bbox = _shape_bbox(shape)
        grad = parsed.gradients.get(grad_id) if grad_id else None

        if solid_rgba is not None:
            sr, sg, sb, sa = solid_rgba
            eff_a = clamp_byte(sa * total_op)
            if eff_a == 0:
                return
            for row in range(bh):
                cy = y0 + row
                row_off = row * bw
                canv_row = cy * rw
                for col in range(bw):
                    if not mask[row_off + col]:
                        continue
                    cx = x0 + col
                    if clip_mask is not None and not clip_mask[canv_row + cx]:
                        continue
                    _blend_pixel(canvas, (canv_row + cx) * 4, sr, sg, sb, eff_a)
        elif grad is not None:
            inv_sx, inv_sy = 1.0 / scale_x, 1.0 / scale_y
            for row in range(bh):
                cy = y0 + row
                sy_svg = (cy + 0.5) * inv_sy
                row_off = row * bw
                canv_row = cy * rw
                for col in range(bw):
                    if not mask[row_off + col]:
                        continue
                    cx = x0 + col
                    if clip_mask is not None and not clip_mask[canv_row + cx]:
                        continue
                    sr, sg, sb, sa = _eval_gradient(grad, (cx + 0.5) * inv_sx, sy_svg, bbox)
                    eff_a = clamp_byte(sa * total_op)
                    _blend_pixel(canvas, (canv_row + cx) * 4, sr, sg, sb, eff_a)

    if shape.fill and shape.fill.lower() not in ("none", "transparent"):
        x0, y0, bw, bh, fmask = _rasterize_shape_mask(shape, scale_x, scale_y, rw, rh)
        apply_mask_paint(x0, y0, bw, bh, fmask, shape.fill, shape.fill_opacity)

    if shape.stroke and shape.stroke.lower() not in ("none", "transparent") and shape.stroke_width > 0:
        x0, y0, bw, bh, smask = _rasterize_stroke_mask(shape, scale_x, scale_y, rw, rh)
        apply_mask_paint(x0, y0, bw, bh, smask, shape.stroke, shape.stroke_opacity)


def render_svg_to_rgba(
    svg_text: str,
    width: int,
    height: int,
    ssaa: int = 2,
    background_rgba: tuple[int, int, int, int] | None = None,
) -> bytearray:
    """Render an SVG string into an anti-aliased RGBA8 bytearray of dimensions width x height."""
    parsed = parse_svg(svg_text)
    _, _, vw, vh = parsed.viewbox
    rw, rh = width * ssaa, height * ssaa
    scale_x = rw / max(1e-6, vw)
    scale_y = rh / max(1e-6, vh)

    canvas = bytearray(rw * rh * 4)
    if background_rgba is not None and background_rgba[3] > 0:
        r, g, b, a = background_rgba
        px = bytes((r, g, b, a))
        canvas[:] = px * (rw * rh)

    clip_masks: dict[str, bytearray] = {}
    for cid, clip_shapes in parsed.clips.items():
        cmask = bytearray(rw * rh)
        for cshape in clip_shapes:
            x0, y0, bw, bh, smask = _rasterize_shape_mask(cshape, scale_x, scale_y, rw, rh)
            for row in range(bh):
                dst_row = (y0 + row) * rw + x0
                src_row = row * bw
                for col in range(bw):
                    if smask[src_row + col]:
                        cmask[dst_row + col] = 255
        clip_masks[cid] = cmask

    for shape in parsed.shapes:
        _paint_shape(canvas, rw, rh, shape, parsed, scale_x, scale_y, clip_masks)

    if ssaa == 1:
        return canvas

    out = bytearray(width * height * 4)
    if background_rgba is not None and background_rgba[3] > 0:
        out[:] = bytes(background_rgba) * (width * height)
    zero_row = b"\x00" * (rw * 4)
    is_bg_solid = background_rgba is not None and background_rgba[3] > 0
    bg_row_ssaa = bytes(background_rgba) * rw if is_bg_solid else zero_row

    if ssaa == 2:
        for y in range(height):
            r0 = (y * 2) * rw * 4
            r1 = r0 + rw * 4
            if canvas[r0 : r0 + rw * 4] == bg_row_ssaa and canvas[r1 : r1 + rw * 4] == bg_row_ssaa:
                continue
            row_out = y * width * 4
            for x in range(width):
                i00 = r0 + x * 8
                i01 = i00 + 4
                i10 = r1 + x * 8
                i11 = i10 + 4
                a00 = canvas[i00 + 3]
                a01 = canvas[i01 + 3]
                a10 = canvas[i10 + 3]
                a11 = canvas[i11 + 3]
                a_sum = a00 + a01 + a10 + a11
                if a_sum == 0:
                    continue
                di = row_out + x * 4
                if a00 == 255 and a01 == 255 and a10 == 255 and a11 == 255:
                    out[di] = (canvas[i00] + canvas[i01] + canvas[i10] + canvas[i11] + 2) >> 2
                    out[di + 1] = (canvas[i00 + 1] + canvas[i01 + 1] + canvas[i10 + 1] + canvas[i11 + 1] + 2) >> 2
                    out[di + 2] = (canvas[i00 + 2] + canvas[i01 + 2] + canvas[i10 + 2] + canvas[i11 + 2] + 2) >> 2
                    out[di + 3] = 255
                else:
                    sum_r = canvas[i00] * a00 + canvas[i01] * a01 + canvas[i10] * a10 + canvas[i11] * a11
                    sum_g = canvas[i00 + 1] * a00 + canvas[i01 + 1] * a01 + canvas[i10 + 1] * a10 + canvas[i11 + 1] * a11
                    sum_b = canvas[i00 + 2] * a00 + canvas[i01 + 2] * a01 + canvas[i10 + 2] * a10 + canvas[i11 + 2] * a11
                    out[di] = clamp_byte(sum_r / a_sum)
                    out[di + 1] = clamp_byte(sum_g / a_sum)
                    out[di + 2] = clamp_byte(sum_b / a_sum)
                    out[di + 3] = (a_sum + 2) >> 2
        return out

    samples = ssaa * ssaa
    for y in range(height):
        for x in range(width):
            sum_r = sum_g = sum_b = sum_a = 0.0
            for sy in range(ssaa):
                row_base = (y * ssaa + sy) * rw + x * ssaa
                for sx in range(ssaa):
                    off = (row_base + sx) * 4
                    a = canvas[off + 3] / 255.0
                    sum_r += canvas[off] * a
                    sum_g += canvas[off + 1] * a
                    sum_b += canvas[off + 2] * a
                    sum_a += a
            avg_a = sum_a / samples
            di = (y * width + x) * 4
            if avg_a <= 1e-6:
                out[di] = out[di + 1] = out[di + 2] = out[di + 3] = 0
            else:
                out[di] = clamp_byte((sum_r / samples) / avg_a)
                out[di + 1] = clamp_byte((sum_g / samples) / avg_a)
                out[di + 2] = clamp_byte((sum_b / samples) / avg_a)
                out[di + 3] = clamp_byte(avg_a * 255.0)
    return out


def composite_over_solid(rgba: bytearray, width: int, height: int, bg_rgba: tuple[int, int, int, int]) -> bytearray:
    """Composite straight RGBA image over a solid opaque background color."""
    out = bytearray(width * height * 4)
    br, bg, bb, _ = bg_rgba
    for i in range(width * height):
        off = i * 4
        af = rgba[off + 3] / 255.0
        inv = 1.0 - af
        out[off] = clamp_byte(rgba[off] * af + br * inv)
        out[off + 1] = clamp_byte(rgba[off + 1] * af + bg * inv)
        out[off + 2] = clamp_byte(rgba[off + 2] * af + bb * inv)
        out[off + 3] = 255
    return out


def analyze_rgba(rgba: bytearray, width: int, height: int, edge_gutter: int = 8) -> dict[str, Any]:
    """Compute alpha coverage, bbox, alpha-weighted optical centroid, and edge-gutter metrics."""
    visible = 0
    alpha_mass = 0.0
    sum_x = 0.0
    sum_y = 0.0
    edge_visible = 0
    semi_transparent = 0
    min_x, min_y = width, height
    max_x, max_y = -1, -1

    for y in range(height):
        for x in range(width):
            a = rgba[(y * width + x) * 4 + 3]
            if a > 0:
                visible += 1
                af = a / 255.0
                alpha_mass += af
                sum_x += x * af
                sum_y += y * af
                min_x = min(min_x, x)
                min_y = min(min_y, y)
                max_x = max(max_x, x)
                max_y = max(max_y, y)
                if a < 250:
                    semi_transparent += 1
                if x < edge_gutter or y < edge_gutter or x >= width - edge_gutter or y >= height - edge_gutter:
                    edge_visible += 1

    bbox = (
        {"min_x": min_x, "min_y": min_y, "max_x": max_x, "max_y": max_y, "width": max_x - min_x + 1, "height": max_y - min_y + 1}
        if visible > 0
        else None
    )
    opt_cx = (sum_x / alpha_mass) if alpha_mass > 0 else width * 0.5
    opt_cy = (sum_y / alpha_mass) if alpha_mass > 0 else height * 0.5
    geo_cx = ((min_x + max_x) * 0.5) if bbox else width * 0.5
    geo_cy = ((min_y + max_y) * 0.5) if bbox else height * 0.5
    drift_pct = math.hypot(opt_cx - width * 0.5, opt_cy - height * 0.5) / max(1.0, width) * 100.0
    total = width * height
    return {
        "width": width,
        "height": height,
        "visible_pixels": visible,
        "coverage_pct": round((visible / total) * 100.0, 4) if total else 0.0,
        "alpha_mass_pct": round((alpha_mass / total) * 100.0, 4) if total else 0.0,
        "semi_transparent_pixels": semi_transparent,
        "edge_visible_pixels": edge_visible,
        "bbox": bbox,
        "optical_centroid": {"x": round(opt_cx, 2), "y": round(opt_cy, 2)},
        "geometric_bbox_center": {"x": round(geo_cx, 2), "y": round(geo_cy, 2)},
        "optical_center_offset_pct": round(drift_pct, 3),
    }


def _topology_from_mask(
    mask: bytearray,
    width: int,
    height: int,
    min_component_pixels: int = 1,
) -> dict[str, Any]:
    """Count 4-connected foreground components and enclosed negative-space holes from a binary mask."""
    visited = bytearray(width * height)
    comps: list[list[int]] = []
    for start in range(width * height):
        if not mask[start] or visited[start]:
            continue
        q: deque[int] = deque([start])
        visited[start] = 1
        pixels: list[int] = []
        while q:
            cur = q.popleft()
            pixels.append(cur)
            x, y = cur % width, cur // width
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < width and 0 <= ny < height:
                    ni = ny * width + nx
                    if mask[ni] and not visited[ni]:
                        visited[ni] = 1
                        q.append(ni)
        if len(pixels) >= min_component_pixels:
            comps.append(pixels)

    # Flood-fill background from canvas border to identify true enclosed holes
    bg_visited = bytearray(width * height)
    bq: deque[int] = deque()
    for x in range(width):
        for y in (0, height - 1):
            idx = y * width + x
            if not mask[idx] and not bg_visited[idx]:
                bg_visited[idx] = 1
                bq.append(idx)
    for y in range(height):
        for x in (0, width - 1):
            idx = y * width + x
            if not mask[idx] and not bg_visited[idx]:
                bg_visited[idx] = 1
                bq.append(idx)
    while bq:
        cur = bq.popleft()
        x, y = cur % width, cur // width
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < width and 0 <= ny < height:
                ni = ny * width + nx
                if not mask[ni] and not bg_visited[ni]:
                    bg_visited[ni] = 1
                    bq.append(ni)

    holes = 0
    hole_pixels = 0
    for start in range(width * height):
        if not mask[start] and not bg_visited[start]:
            q = deque([start])
            bg_visited[start] = 1
            count = 0
            while q:
                cur = q.popleft()
                count += 1
                x, y = cur % width, cur // width
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < width and 0 <= ny < height:
                        ni = ny * width + nx
                        if not mask[ni] and not bg_visited[ni]:
                            bg_visited[ni] = 1
                            q.append(ni)
            if count >= max(1, min_component_pixels):
                holes += 1
                hole_pixels += count

    return {
        "component_count": len(comps),
        "hole_count": holes,
        "hole_pixels": hole_pixels,
    }


def connected_components_and_holes(
    rgba: bytearray,
    width: int,
    height: int,
    min_alpha: int = 24,
    min_component_pixels: int = 1,
) -> dict[str, Any]:
    """Count 4-connected foreground components and enclosed negative-space holes from alpha channel."""
    mask = bytearray(width * height)
    for i in range(width * height):
        if rgba[i * 4 + 3] >= min_alpha:
            mask[i] = 1
    return _topology_from_mask(mask, width, height, min_component_pixels)


def perceptual_surface_topology(
    rgba: bytearray,
    width: int,
    height: int,
    bg_rgba: tuple[int, int, int, int],
    color_thresh: float = 30.0,
    min_component_pixels: int = 2,
) -> dict[str, Any]:
    """Compute foreground components and holes as perceived when composited over a solid surface."""
    comp = composite_over_solid(rgba, width, height, bg_rgba)
    br, bg_g, bb, _ = bg_rgba
    t2 = color_thresh * color_thresh
    mask = bytearray(width * height)
    for i in range(width * height):
        off = i * 4
        dr = comp[off] - br
        dg = comp[off + 1] - bg_g
        db = comp[off + 2] - bb
        if dr * dr + dg * dg + db * db >= t2:
            mask[i] = 1
    return _topology_from_mask(mask, width, height, min_component_pixels)


def compare_rgba(
    cand: bytearray,
    ref: bytearray,
    width: int,
    height: int,
) -> tuple[dict[str, Any], bytearray, bytearray, bytearray]:
    """Compare candidate vs reference RGBA buffers; return metrics plus (diff, overlay, side_by_side)."""
    total_px = width * height
    diff_buf = bytearray(total_px * 4)
    overlay_buf = bytearray(total_px * 4)
    gutter = max(16, width // 16)
    sbs_w = width * 2 + gutter
    sbs_buf = bytearray(sbs_w * height * 4)

    deltas: list[float] = []
    alpha_deltas: list[int] = []
    gt_25 = 0
    gt_50 = 0
    for y in range(height):
        for x in range(width):
            off = (y * width + x) * 4
            dr = abs(cand[off] - ref[off])
            dg = abs(cand[off + 1] - ref[off + 1])
            db = abs(cand[off + 2] - ref[off + 2])
            da = abs(cand[off + 3] - ref[off + 3])
            pmean = (dr + dg + db) / 3.0
            deltas.append(pmean)
            alpha_deltas.append(da)
            if pmean > 25:
                gt_25 += 1
            if pmean > 50:
                gt_50 += 1

            diff_buf[off], diff_buf[off + 1], diff_buf[off + 2], diff_buf[off + 3] = dr, dg, db, 255
            overlay_buf[off] = (cand[off] + ref[off]) >> 1
            overlay_buf[off + 1] = (cand[off + 1] + ref[off + 1]) >> 1
            overlay_buf[off + 2] = (cand[off + 2] + ref[off + 2]) >> 1
            overlay_buf[off + 3] = max(cand[off + 3], ref[off + 3])

            sbs_l = (y * sbs_w + x) * 4
            sbs_r = (y * sbs_w + x + width + gutter) * 4
            sbs_buf[sbs_l : sbs_l + 4] = ref[off : off + 4]
            sbs_buf[sbs_r : sbs_r + 4] = cand[off : off + 4]

    sorted_d = sorted(deltas)
    mean_rgb = sum(deltas) / max(1, total_px)
    mean_alpha = sum(alpha_deltas) / max(1, total_px)
    p95 = sorted_d[min(total_px - 1, int(total_px * 0.95))] if sorted_d else 0.0
    p99 = sorted_d[min(total_px - 1, int(total_px * 0.99))] if sorted_d else 0.0

    metrics = {
        "mean_rgb_delta": round(mean_rgb, 4),
        "mean_alpha_delta": round(mean_alpha, 4),
        "p95_pixel_rgb_delta": round(p95, 4),
        "p99_pixel_rgb_delta": round(p99, 4),
        "pct_pixels_gt_25": round((gt_25 / max(1, total_px)) * 100.0, 4),
        "pct_pixels_gt_50": round((gt_50 / max(1, total_px)) * 100.0, 4),
    }
    return metrics, diff_buf, overlay_buf, sbs_buf


def _blit_rgba(
    dst: bytearray,
    dw: int,
    dh: int,
    src: bytearray,
    sw: int,
    sh: int,
    dx: int,
    dy: int,
) -> None:
    """Alpha-composite src buffer onto dst buffer at (dx, dy)."""
    for y in range(sh):
        ty = dy + y
        if ty < 0 or ty >= dh:
            continue
        for x in range(sw):
            tx = dx + x
            if tx < 0 or tx >= dw:
                continue
            soff = (y * sw + x) * 4
            _blend_pixel(dst, (ty * dw + tx) * 4, src[soff], src[soff + 1], src[soff + 2], src[soff + 3])


def _fill_rect(
    dst: bytearray,
    dw: int,
    dh: int,
    rx: int,
    ry: int,
    rw: int,
    rh: int,
    rgba: tuple[int, int, int, int],
) -> None:
    x0, y0 = max(0, rx), max(0, ry)
    x1, y1 = min(dw, rx + rw), min(dh, ry + rh)
    if x1 <= x0 or y1 <= y0:
        return
    row_bytes = bytes(rgba) * (x1 - x0)
    for y in range(y0, y1):
        start = (y * dw + x0) * 4
        dst[start : start + len(row_bytes)] = row_bytes


def build_proof_sheet(
    master_svg: str,
    mono_dark_svg: str,
    mono_light_svg: str,
) -> tuple[int, int, bytearray]:
    """Build a multi-surface visual proof sheet (1280x720) with light/dark/checker and micro-scale tests."""
    pw, ph = 1280, 720
    sheet = bytearray(bytes((244, 243, 239, 255)) * (pw * ph))

    # Top row: 4 cards (280x280) -> Light White, Warm Paper, Dark Charcoal, Checkerboard
    card_w, card_h = 280, 280
    gap = 26
    left_margin = 41
    top_y = 42

    surfaces = [
        ("white", (255, 255, 255, 255), master_svg),
        ("warm", (245, 242, 235, 255), master_svg),
        ("dark", (15, 17, 21, 255), master_svg),
        ("checker", None, master_svg),
    ]
    preview_200 = render_svg_to_rgba(master_svg, 200, 200, ssaa=2)
    stats = analyze_rgba(preview_200, 200, 200)

    for idx, (label, bg_col, _) in enumerate(surfaces):
        cx = left_margin + idx * (card_w + gap)
        if bg_col is not None:
            _fill_rect(sheet, pw, ph, cx, top_y, card_w, card_h, bg_col)
        else:
            tile = 20
            for ty in range(0, card_h, tile):
                for tx in range(0, card_w, tile):
                    c = (232, 232, 232, 255) if ((tx // tile + ty // tile) % 2 == 0) else (208, 208, 208, 255)
                    _fill_rect(sheet, pw, ph, cx + tx, top_y + ty, min(tile, card_w - tx), min(tile, card_h - ty), c)
        _blit_rgba(sheet, pw, ph, preview_200, 200, 200, cx + 40, top_y + 40)

        # Draw optical centroid crosshair on the checker card
        if label == "checker":
            ocx = cx + 40 + int(round(stats["optical_centroid"]["x"]))
            ocy = top_y + 40 + int(round(stats["optical_centroid"]["y"]))
            _fill_rect(sheet, pw, ph, ocx - 10, ocy, 21, 1, (220, 38, 38, 255))
            _fill_rect(sheet, pw, ph, ocx, ocy - 10, 1, 21, (220, 38, 38, 255))

    # Bottom row: Mono Dark panel, Mono Light panel, and Micro-Scale Strip (64, 32, 16 on Light & Dark)
    bot_y = 368
    bot_h = 290
    _fill_rect(sheet, pw, ph, left_margin, bot_y, 280, bot_h, (255, 255, 255, 255))
    mono_dark_180 = render_svg_to_rgba(mono_dark_svg, 180, 180, ssaa=2)
    _blit_rgba(sheet, pw, ph, mono_dark_180, 180, 180, left_margin + 50, bot_y + 55)

    _fill_rect(sheet, pw, ph, left_margin + card_w + gap, bot_y, 280, bot_h, (12, 14, 18, 255))
    mono_light_180 = render_svg_to_rgba(mono_light_svg, 180, 180, ssaa=2)
    _blit_rgba(sheet, pw, ph, mono_light_180, 180, 180, left_margin + card_w + gap + 50, bot_y + 55)

    strip_x = left_margin + 2 * (card_w + gap)
    strip_w = 2 * card_w + gap
    _fill_rect(sheet, pw, ph, strip_x, bot_y, strip_w, bot_h // 2 - 6, (255, 255, 255, 255))
    _fill_rect(sheet, pw, ph, strip_x, bot_y + bot_h // 2 + 6, strip_w, bot_h // 2 - 6, (15, 17, 21, 255))

    scale_x_cursor = strip_x + 48
    for sz in (96, 64, 32, 16):
        scaled = render_svg_to_rgba(master_svg, sz, sz, ssaa=4 if sz <= 64 else 2)
        _blit_rgba(sheet, pw, ph, scaled, sz, sz, scale_x_cursor, bot_y + (bot_h // 2 - 6 - sz) // 2)
        _blit_rgba(sheet, pw, ph, scaled, sz, sz, scale_x_cursor, bot_y + bot_h // 2 + 6 + (bot_h // 2 - 6 - sz) // 2)
        scale_x_cursor += sz + 44

    return pw, ph, sheet

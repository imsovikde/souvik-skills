# Verification Gates and Repair Guide

`verify_logo.py` enforces nine deterministic checks on standalone SVGs (`--svg`) and complete delivery folders (`--out`). Fix every reported failure in `tmp/work/spec.json` and regenerate rather than patching output files directly.

## The Nine Gates

1. **`svg_security_and_hygiene`**: Fails if the SVG contains `<script>`, `<foreignObject>`, `on*` event attributes, external/data URI links, embedded `<image>` bitmaps, unoutlined `<text>` tags, or zero shapes.
2. **`minimalist_budget`**: Fails if the SVG exceeds 32 KB, uses more than 3 distinct colors (unless `allow_multi_color: true`), exceeds 8 geometric primitives, or relies on stroke-only outlines (`fill="none"`) when `allow_strokes` is false.
3. **`geometry_quality`**: Fails if any `<path>` exceeds 120 commands or has 8 or more micro-segments (or 20 percent or more micro-segments under ~2px on a 1024px grid), which signals raw bitmap trace noise. Warns on pure polyline stair-stepping (16 or more `L` commands with zero curves).
4. **`optical_balance`**: Renders the SVG at 256x256 and checks alpha coverage (`3%` to `85%`), outer 4px safe-zone margin (`edge_visible_pixels == 0`), and alpha-weighted centroid offset. Warns if optical mass sits more than 10 percent away from geometric center.
5. **`micro_scale_survival`**: Renders the mark at `64x64`, `32x32`, and `16x16` with 4x4 supersampling. Fails if the mark vanishes at any size, drops below 50 percent mass retention at 32px or 16px, or collapses enclosed interior holes completely at 64px. Warns if interior holes pinch shut at 32px.
6. **`contrast_wcag`**: Computes WCAG 2.1 luminance contrast for every mark color against `light_surface` and `dark_surface`. Fails if any brand color fails `3.0:1` UI graphics contrast against both grounds.
7. **`monochrome_fidelity`**: Composites the mark onto light and dark surfaces and recolors it to 1-bit monochrome (`#0B0D10`). Fails if an opaque surface-colored cover patch creates a fake hole that disappears on transparent canvases or collapses into a solid blob under monochrome recoloring.
8. **`png_hygiene`**: Verifies that `<slug>.png`, all four `variants/*.png` files, `tmp/reports/<slug>-proof-sheet.png`, and `favicon.ico` exist, match expected dimensions, contain visible pixels, keep outer 4px transparent borders clean, and carry a valid multi-frame ICO header (`00 00 01 00`).
9. **`reference_comparison`**: When `--reference` is passed, renders diff, overlay, and side-by-side PNGs and enforces `--max-mean-delta` across RGB channels.

## Common Failures and Mechanical Fixes

| Gate failure | Root cause | Repair in `spec.json` |
| --- | --- | --- |
| `monochrome_fidelity` fake cutout | An inner `#FFFFFF` or dark cover shape sits on top of a base shape | Merge outer contour and inner cutout into one `<path fill-rule="evenodd" d="M... Z M... Z"/>` |
| `micro_scale_survival` mass drop | Strokes or arms are thinner than ~50 units on a 1024 grid | Widen stems and bars to at least 64 units (`6.25%`) |
| `micro_scale_survival` hole collapsed | Counter gap or slot is too narrow at 64px or 32px | Open negative-space channels to at least 56 to 80 units wide |
| `optical_balance` edge touch | Geometry extends within 16px of canvas boundary | Scale coordinates inside `[128, 896]` on a 1024px grid |
| `minimalist_budget` stroke-only | Icon drawn with `fill="none" stroke="..."` | Convert stroked paths to closed filled contours |
| `geometry_quality` micro-segments | Output came from raw pixel tracing | Redraw with clean Bézier arcs or pass `--simplify-tol` through `optimize_svg.py` |

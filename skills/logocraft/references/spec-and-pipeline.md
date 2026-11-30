# Spec Schema and Build Pipeline

Every `logocraft` build compiles a declarative `spec.json` inside `<delivery>/tmp/work/spec.json` into transparent master vectors, monochrome variants, surface cards, multi-size web exports, and an optional app-icon tile adapter.

## Spec Schema

```json
{
  "name": "BrandName",
  "canvas": 1024,
  "concept": {
    "concetto": "One-sentence governing metaphor",
    "archetype": "geometric-monolith",
    "rejected_alternatives": [
      "Candidate 2: rejected because thin horizontal slits blur shut at 16px",
      "Candidate 3: rejected because nested circles collapse in monochrome"
    ]
  },
  "palette": {
    "mono_dark": "#0B0D10",
    "mono_light": "#FFFFFF",
    "light_surface": "#FFFFFF",
    "dark_surface": "#0B0D10"
  },
  "app_icon": {
    "enabled": false,
    "background": "#0B0D10",
    "radius": 224,
    "padding_pct": 10.0
  },
  "allow_multi_color": false,
  "allow_gradient": false,
  "layers": [
    {
      "name": "primary-mark",
      "svg": "<path d=\"...\" fill=\"#0F172A\" fill-rule=\"evenodd\"/>",
      "defs": ""
    }
  ]
}
```

### Field Notes

- `name`: Brand or project name. Converted to lowercase kebab-case (`slug`) for output filenames.
- `canvas`: Positive integer coordinate grid size (`1024` default, allowed range `64` to `4096`). Keep the outer 12.5 percent (`128px` on a `1024` grid) clear for transparent logo masters.
- `concept.concetto` and `concept.rejected_alternatives`: Required documentation of the three-concept ideation pass.
- `layers`: Ordered bottom to top. Each layer holds raw inner SVG markup (`svg`) and optional gradient/clip definitions (`defs`).
- `app_icon.enabled`: Keep `false` when delivering brand logos, favicons, and monochrome assets. Enable only when the user wants square and squircle-masked app-icon tiles alongside the logo set. `app_icon.background` accepts a hex string or `{"linear_gradient": ["#start", "#end"]}`.

## Build and Incremental Rerun Safety

Run:

```bash
python skills/logocraft/scripts/author_logo.py --spec "<delivery>/tmp/work/spec.json" --out "<delivery>"
```

`author_logo.py` writes `<delivery>/tmp/reports/logo-manifest.json` with an explicit `generated_files` ownership list and SHA-256 checksums. On subsequent edits to `spec.json`, reruns clean only previously owned output leaves while preserving `<delivery>/tmp/work/` scratch notes and any `<delivery>/<slug>.origin.*` source file. The script refuses to overwrite a non-empty directory it does not own.

## Working With Raster Sources

When the user provides a raster logo or sketch instead of clean vectors:

1. Preserve the raw input at `<delivery>/<slug>.origin.png`.
2. Isolate the foreground silhouette cleanly with `extract_mark.py`:
   ```bash
   python skills/logocraft/scripts/extract_mark.py \
     --input "<delivery>/<slug>.origin.png" \
     --out-png "<delivery>/tmp/work/mark-clean.png" \
     --trace-svg "<delivery>/tmp/work/mark-traced.svg" \
     --mode dark-on-light
   ```
3. Inspect the traced contour. For clean geometric symbols, redraw smooth Bézier paths in `spec.json` using the extracted bounding box as measurement rather than shipping jagged pixel stairs.
4. Run `optimize_svg.py` to strip unsafe tags, prune unused definitions, and trim float precision with bounded pixel-drift verification.
5. Pass `--reference "<delivery>/<slug>.origin.png"` to `verify_logo.py` if strict visual matching is needed; inspect `tmp/reports/reference-side-by-side.png`, `reference-overlay.png`, and `reference-diff.png`.

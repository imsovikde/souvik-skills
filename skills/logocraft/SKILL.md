---
name: logocraft
description: Design, build, optimize, and verify minimalist SVG logos, brand marks, monograms, favicons, and optional app-icon tiles from briefs, sketches, or raster sources. Use whenever the user asks to create a minimalist logo, geometric brand mark, monogram, wordmark mark, clean transparent SVG symbol, multi-size favicon bundle, or app icon from a brand brief or existing image, even if they only mention needing a clean logo or brand symbol.
---

# Logocraft

Build minimalist brand marks, transparent SVG logos, monochrome stamps, multi-resolution favicons, and optional app-icon tiles through a deterministic Python standard-library pipeline. Every symbol starts from subtractive geometry and passes nine mechanical checks before delivery.

Read [references/minimalist-logo-grammar.md](references/minimalist-logo-grammar.md) before designing a mark. Read [references/spec-and-pipeline.md](references/spec-and-pipeline.md) for the exact `spec.json` contract. Read [references/verification-gates.md](references/verification-gates.md) when any gate fails.

## Design Rules

1. **Three-concept reduction**: Draft three distinct governing metaphors (`concept.concetto`) before writing geometry. Cut two and record why each rejected option failed in `concept.rejected_alternatives`.
2. **True negative space**: Express holes, counters, and cuts with `fill-rule="evenodd"` compound paths on a transparent canvas. Never paint white or background-colored opaque patches over shapes to simulate holes, because those patches fail on colored headers, dark themes, and 1-bit monochrome stamps.
3. **Minimalist budget**: Default to at most 3 distinct brand colors, at most 8 geometric primitives, SVG payloads under 32 KB, and 120 commands or fewer per path. Use filled geometry rather than hairline strokes so marks hold weight from 1024px down to 16px.
4. **Minimum feature thickness**: Keep primary strokes and interior gaps at least 5 percent of the viewBox width (`>= 51` units on a `1024` grid) so 16px favicons and 32px UI marks stay open.
5. **Optical equilibrium**: Center marks by visual mass, not only by bounding-box math. Triangles, flags, and directional arrows need intentional optical offset.
6. **Clean-room raster extraction**: When a user supplies an existing raster logo, isolate the foreground with `extract_mark.py` or redraw clean Bézier geometry rather than embedding `<image>` tags inside SVG output.

## Workflow

1. Inspect the user brief, brand domain, existing SVG/PNG files, or product metadata first. Ask questions only when brand identity or mark direction cannot be inferred.
2. Select one minimalist archetype from `references/minimalist-logo-grammar.md`, draft three metaphors, cut two, and author `<delivery>/tmp/work/spec.json`. Keep any user-provided source at `<delivery>/<slug>.origin.png` or `.svg`.
3. Build the complete package into one delivery directory:

```bash
python skills/logocraft/scripts/author_logo.py --spec "<delivery>/tmp/work/spec.json" --out "<delivery>"
```

4. Run the nine-gate deterministic verifier (add `--reference` when matching user-supplied artwork):

```bash
python skills/logocraft/scripts/verify_logo.py --out "<delivery>"
```

5. Visually inspect `<delivery>/<slug>.png`, `<delivery>/variants/<slug>-mono-dark.png`, `<delivery>/variants/<slug>-mono-light.png`, and `<delivery>/tmp/reports/<slug>-proof-sheet.png` (at full size and micro scales).
6. If any gate fails or small sizes pinch closed, edit `tmp/work/spec.json` and regenerate. Do not hand-patch files in `variants/` or `exports/`.

## Companion Tools

- **Optimize and sanitize standalone SVGs** (with bounded pixel-drift rejection):
  ```bash
  python skills/logocraft/scripts/optimize_svg.py --input raw.svg --out clean.svg --simplify-tol 0.5 --precision 2
  ```
- **Audit any standalone SVG** without a full package:
  ```bash
  python skills/logocraft/scripts/verify_logo.py --svg clean.svg
  ```
- **Extract foreground marks from raster bitmaps** into clean transparent PNGs and optional `evenodd` vector contours:
  ```bash
  python skills/logocraft/scripts/extract_mark.py --input source.png --out-png mark.png --trace-svg mark.svg --mode dark-on-light
  ```

## Outputs Delivered

Every package build produces:

- `<slug>.svg` and `<slug>.png` (1024px transparent master vector and raster)
- `variants/<slug>-mono-dark.{svg,png}` and `variants/<slug>-mono-light.{svg,png}`
- `variants/<slug>-light-card.{svg,png}` and `variants/<slug>-dark-card.{svg,png}`
- `favicon.ico` (embedded 16px, 32px, and 48px PNG frames)
- `exports/` (`favicon-16.png`, `favicon-32.png`, `icon-64.png`, `apple-touch-180.png`, `pwa-192.png`, `pwa-512.png`)
- `tmp/reports/<slug>-proof-sheet.png`, `logo-manifest.json`, and `logo-verification.json`
- Optional `app_icon` mode adds `<slug>.app-tile.{svg,png}`, `<slug>.app-tile.preview.{svg,png}`, and separated `layers/`

Report the delivery path, verified gate outcomes, visual proof sheet findings, and any remaining limitations or tradeoffs in the final response.

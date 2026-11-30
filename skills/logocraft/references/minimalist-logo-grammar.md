# Minimalist Logo Grammar

A minimalist logo carries one visual idea with no spare parts. Remove geometry until removing one more stroke, notch, or counter breaks recognition.

## Subtractive Construction Rules

1. **Test silhouette before color**: A mark that depends on gradients, drop shadows, or two overlapping colors to read will break when embossed, embroidered, printed in black ink, or shrunk to a 16px browser tab.
2. **Enforce a 1-2-3 economy**: Use 1 primary ink, 1 optional accent color, and 1 to 4 geometric components. Keep every element on a disciplined integer or golden-harmonic coordinate grid (such as 1024px canvas, 128px safe margin, 768px inner frame).
3. **True negative space (`fill-rule="evenodd"`)**: Express cutouts, eyelets, slits, and counters inside a single compound `<path>` (`M... Z M... Z`) with `fill-rule="evenodd"`. Never lay a white circle or background rectangle over a dark base shape to fake a hole, because transparent SVG exports expose those cover patches on colored or dark surfaces.
4. **Minimum thickness and gap floor**: Keep strokes, arms, bridges, and negative-space channels at least 5 percent of the canvas width (`>= 52px` on a 1024px grid). Narrower channels alias shut at `32x32` and `16x16`.
5. **Convert strokes to filled geometry**: Expand stroked outlines into closed filled paths before publishing. Strokes scale unpredictably when third-party tools resize vector exports without `vector-effect` or stroke scaling.
6. **Optical centering**: Balance shapes by visual weight rather than raw bounding boxes. Left-aligned triangles, flags, and directional chevrons should shift slightly toward their pointed side so their center of mass sits near `(512, 512)`.

## Six Minimalist Archetypes

Pick one structural family before plotting coordinates:

| Archetype | Structural idea | Typical primitives | Primary failure risk |
| --- | --- | --- | --- |
| `geometric-monolith` | Single bold polygon or rounded block cut by one sharp negative channel | 1 compound `<path>` (`evenodd`) | Diagonal cut thinner than 52px collapses at 16px |
| `interlocked-ribbon` | Two continuous bent bands separated by a constant-width channel | 2 closed Bézier `<path>` shapes | Mismatched channel widths or corner kinks |
| `negative-space-cut` | Heavy foreground field carved by an internal symbol or letterform counter | 1 compound `<path>` (`evenodd`) | Using an opaque background-colored patch instead of a real cutout |
| `monogram-grid` | One or two geometric initials built on shared grid thickness and circular arcs | 1 to 3 filled `<path>` shapes | Thin terminals or uneven stem weights |
| `orbital-constellation` | Three to five disciplined circular or capsule nodes around an implied core | 3 to 5 `<circle>` or `<rect>` shapes | Tiny floating dots below 64px diameter |
| `folded-plane` | Two flat overlapping facets using two tonal shades of one hue family | 2 `<path>` shapes with 100% opacity | Low contrast between light/dark shades in monochrome |

## Three-Concept Ideation Check

Before writing coordinates, draft three distinct concept candidates using different archetypes:

1. Write three separate one-line governing metaphors (`concetto`).
2. Reject two and state the mechanical weakness of each rejected option (such as hairline collapse at 16px, cliché category icon, or failure under 1-bit monochrome).
3. Record the surviving thesis and both rejected options in `spec.concept`.

## Anti-Patterns to Reject

- Cliché defaults without brief justification: lightbulbs for ideas, globes for global SaaS, generic shields for security, overlapping gradient swooshes for AI.
- Hairline wireframes under 32px wide on a 1024px viewBox.
- Unoutlined live `<text>` tags inside logo marks.
- Glow filters, Gaussian blurs, drop shadows, or translucent glass highlights baked into the master SVG.
- High-point auto-traces from blurry JPEGs (more than 120 commands per path or dense jagged stair-steps).

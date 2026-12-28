# Application icon standard

The Eden reference defines the rounded application-tile family. This is a project design contract, separate from the freedesktop icon-theme format.

For a transparent square canvas of side S:

- Visible plate side: T = round(S × 0.96).
- Plate offset: L = floor((S − T) / 2) on each axis.
- Measure the bounding box at alpha ≥ 128: [L, L, L + T, L + T].
- At 48 px, the plate is 46 × 46 px at [1, 1, 47, 47].
- Use consistent rounding when opposite margins differ by one pixel.
- Corners bend in gradually (decided 2026-12-27): straight sides, then each corner is a superellipse of exponent 3.26 over 34.3% of T (169 px of the 492 px plate at S = 512). Its diagonal matches a circular corner of 0.225 T. `scripts/receita_de_icones.py` draws it (`outline`).

Preserve the proportions and identity of the internal symbol. Equal plate geometry does not prove equal perceived size; review visual weight and position beside the reference at actual display size.

Separate plate, highlight, subject and shadows in editable sources. Detailed approved raster artwork may retain a raster master; embedding PNG in SVG does not make the illustration fully vector.

This tile profile applies to plated application icons. Folder silhouettes, actions and status symbols need their own profiles. Settings pages and devices use a glass plate of 52 px on the 64 px grid (full bleed below 32 px), emblems a round plate with a paper rim (decided 2026-12-28). File types have theirs (decided 2026-12-28): a portrait sheet of colored glass with a folded corner on the 64 px grid, a paper-white symbol at 3:1 or more, and the symbol alone as a line icon below 32 px; the hue says the group and the symbol the family. Keep filled folders and their content previews; never replace large folders with a small symbolic outline merely to unify the theme.

Exports must preserve transparency, canvas margins, scale metadata and identical artwork for aliases. Validate native Qt lookup and the actual desktop surface after installation.

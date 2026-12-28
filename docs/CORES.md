# Color analysis

Measured on 2026-11-14 with `scripts/analisar-cores.py`, which anyone can rerun (`python3 -I scripts/analisar-cores.py`).
It reads the two schemes in `src/color-schemes/` and compares them with the official Flexoki palette, including the
extended 50–950 palette read from [stephango.com/flexoki](https://stephango.com/flexoki) (`scripts/dados/flexoki-estendido.json`).

## Method

- **OKLab and OKLCH** for lightness (L), chroma (C) and hue (h). Equal steps in OKLab L look like equal steps, which hex values do not.
- **WCAG 2 contrast ratio**: 4.5:1 for text, 3:1 for secondary text and for non-text marks. This is the standard the project's test (`tests/verificar-contraste.py`) enforces.
- **APCA Lc** (APCA-W3 0.0.98G), a perceptual model that is stricter about dark backgrounds and thin text: about Lc 75 for body text, 60 for large or secondary text, 45 as a floor for anything meant to be read. It is a draft standard, so here it is advice, not a pass or fail.
- **Color blindness simulation** (Machado, Oliveira and Fernandes 2009, severity 1.0) for protanopia, deuteranopia and tritanopia, then the OKLab distance ×100 between pairs of colors. Under 8 is treated as easy to confuse; this threshold is a rule of thumb, not a published limit.

## What is right

**Every color is a real Flexoki step.** Every color of both schemes matches an official value exactly, and `tests/verificar-paleta.py` fails if one does not. The dark button greys were `#363430` and `#42413C`, a warm shift inherited from Flexoki Coeso that sat 0.6 and 1.1 from `base-850` and `base-800`; since 2026-11-19 they are `#343331` and `#403E3C`, the official steps (the disabled and inactive effect tints, `#343331` and `#6F6E69`, follow the same rule). Status text is `red-200`, `yellow-200`, `green-200`, `cyan-200` and `purple-200` on dark, and the 600–800 steps on light. Nothing was invented.

**The surfaces climb in even steps.** On dark, `black → base-950 → base-900 → base-850` rises by ΔL 0.053, 0.051 and 0.048, so each layer looks equally far from the one below. On light, `paper → base-50 → base-100` rises by 0.036 each. Depth comes from lightness alone, which matches the Rams-and-Ive intent: no gradients, no shadows doing the work of color.

**The neutrals are warm and the accent is cool.** The base scale has a whisper of yellow (OKLCH hue 68–102°, chroma under 0.017; the black itself is neutral); the selection blue sits at hue 247° (255° on light), about 150° away. A cool accent on warm neutrals is a near-complementary pairing: the accent stands out without needing much chroma, and the greys look like paper and ink instead of like screens.

**The accent hues are spread and share a lightness.** The eight Flexoki hues at steps 400 and 600 are 21–68° apart and keep one lightness band per step (L 0.60–0.74 at 400, 0.45–0.63 at 600). On light, the six accent text colors fall within L 0.43–0.50, so no status color shouts over another.

**Selection and link are analogous, not competing.** Selection blue (247°) and link cyan (187°) are 60° apart, close enough to read as one family, far enough that a link is never mistaken for a selected row.

**Text contrast is comfortable.** Body text on dark Window: 12.0:1 (APCA Lc 76). On light: 18.6:1 (Lc 104). Selection text: 4.9:1 on dark, 6.4:1 on light. Every foreground of every group clears 4.5:1 (3:1 for secondary text); `tests/verificar-contraste.py` has 0 failures.

## What changed

**Dark scheme, inactive text in Window and View: `#6F6E69` → `#878580`.** It passed WCAG (3.7:1) but measured APCA Lc 26, under the Lc 45 floor for anything meant to be read; it is the color KDE uses for secondary captions and placeholder text. `base-500` gives 5.2:1 and Lc 37. It is also the value Header, Tooltip and Complementary already used, so Window and View were the odd ones out. The light scheme was already at Lc 73 and is unchanged.

## What I would change and did not

These touch the colors you see all day, and `docs/DESIGN.md` records them as decisions (Q15), so they stay yours to take.

1. **Dark selection: `blue-400` with black text → `blue-500` (`#3171B2`) with paper text.** Black on `blue-400` is 4.9:1, which passes, but APCA Lc 37 is the weakest text pairing in either scheme (the light scheme's selection is Lc 85). `paper` on `blue-500` is 4.9:1 and Lc 78, and the block is less glaring on a dark window. The hue stays; the light scheme already works this way (deep blue, light text).
2. **Dark Window and View are the same black.** Chrome (toolbars, sidebars) and content have no lightness step between them, so separation relies on a border. Making Window `base-950` (`#1C1B1A`, the next even step, ΔL 0.053) and keeping View black would give content the recessed look Breeze Dark has. It changes the whole feel of every window, so it needs to be seen, not measured.
3. **Dark link and active text: `cyan-400` → `cyan-300` or `cyan-200`.** `cyan-400` on black is 6.7:1 but Lc 47, light for small link text. `cyan-300` gives 8.5:1 and Lc 57; `cyan-200` (already the active color in Button) gives 11.1:1 and Lc 71.

## Limits that color cannot fix

**Red, yellow and green collapse under color blindness, in every theme.** Under deuteranopia the dark Negative and Positive are 3.4 apart (dark `red-200` and `green-200`); on light, Negative and Positive are 2.9 and Negative and Neutral 3.0 under protanopia. They have to share a lightness band to pass 4.5:1 on both backgrounds, so hue is the only thing separating them and it is the thing these conditions remove. The scheme can only keep them as far apart as it did; applications must add a second cue (an icon, a word, a position) wherever status matters. Any theme that marks status with these three hues has the same property.

**Tritanopia merges blue, cyan and purple pairs** (selection against link, green against purple). It affects about 0.01% of people and is a result of using three cool hues at once; not worth changing.

## Reproduce

```bash
python3 -I scripts/analisar-cores.py            # both schemes
python3 -I tests/verificar-contraste.py src/color-schemes/*.colors
```

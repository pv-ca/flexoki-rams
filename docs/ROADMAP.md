# Roadmap

Work order decided on 2026-11-13 (Q9 in `DESIGN.md`). Each visual stage is measured against the Breeze baseline before the next one starts.

## 0. Foundation

- [x] Establish the design direction and native Breeze foundation.
- [x] Create the local repository structure and initial documentation.
- [x] Record the design decisions and performance budget (`DESIGN.md`).
- [ ] Select publishable sources, editable artwork and per-file licensing records.

## 1. Measurement

- [ ] Write the measurement script in `scripts/` (memory, CPU, hover, KWin FPS).
- [ ] Record the Breeze baseline on the `flexoki-test` account.

## 2. Color schemes

- [ ] Ship the dark scheme from Flexoki Coeso, with the Complementary fixes.
- [ ] Build the light scheme from the official Flexoki light scale.
- [ ] Review contrast and interaction states in both variants.

## 3. Plasma Style

- [ ] Build a minimal Plasma Style with Breeze fallback.
- [ ] Align panels, popups, notifications, tooltips and interaction states.

## 4. Dock

- [ ] Rewrite the native modules in C++/Qt, starting with `PanelSizing`.
- [ ] Verify independent sizing and hover magnification against the budget.
- [ ] Integrate focused KWin behavior only where needed.

## 5. Global Theme and installer

- [ ] Assemble the Global Theme from tested components.
- [ ] Package light and dark appearance selections while sharing common resources.
- [ ] Implement the simple installer, variant selection and scoped uninstall workflow.

## 6. Final measurement

- [ ] Measure resource use against Breeze and record results.
- [ ] Test recovery procedures on the supported Fedora Plasma version.
- [ ] Resolve licensing and credits, then publish the first usable release.

## 7. Icons

- [ ] Decide the icon scope (Eden-format app icons and folders, or a full family).
- [ ] Consolidate Eden, Waydroid, PCSX2, DuckStation and Settings artwork.
- [ ] Complete icon aliases, resolution/scale metadata and native lookup checks.

## After the first release

- [ ] Live configuration preview for the dock (`ConfigurationPreview`).
- [ ] Optional blur (`RoundedBlur`).
- [ ] Custom window decoration, if needed.

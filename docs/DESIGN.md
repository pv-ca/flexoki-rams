# Design direction

Flexoki-Rams combines the Flexoki palette with clarity, restraint and a carefully composed desktop. Apple-inspired rounded surfaces and subtle depth inform the appearance; KDE remains the implementation foundation.

The theme must stay as light and fast as Breeze. It is built on Breeze and customizes only what the look requires. Anything that misses the performance budget below is left out or ships as an option that is off by default.

Decisions recorded on 2026-11-13 (design review, questions Q1–Q16).

## Performance budget (Q1, Q8)

Measured against Breeze on the same desktop, with blur off:

| Measure | Limit |
|---|---|
| `plasmashell` memory | at most +5% over Breeze |
| Idle CPU (`plasmashell`, `kwin`) | no increase |
| Dock and popups on hover | 60 fps, no dropped frames |
| Login time | at most +5% over Breeze |

Measurement runs on the `flexoki-test` account as a clean machine, with a script in `scripts/`: memory and CPU of `plasmashell` and `kwin` for 5 minutes idle and during automated dock hover, plus the KWin FPS counter. The Breeze baseline is recorded before any theme change. Each visual stage is measured before the next one starts.

## Scope of the first release

- **Platform (Q6):** only the Plasma 6 version shipped by the current Fedora (Fedora 44, Plasma 6.8.2 on 2026-11-13).
- **Surfaces (Q2):** solid or slightly translucent. No blur by default; blur is an option, off by default.
- **Windows and apps (Q3):** Breeze window decoration and Breeze application style, with Flexoki colors only. A custom decoration comes later, and only if needed.
- **Dock (Q4):** the magnifying dock ships if it meets the performance budget; otherwise the native task manager is used.
- **Typography (Q13):** no bundled font. The system font (Noto Sans on Fedora) is used, and hierarchy comes from weight and size.
- **Icons (Q5):** last. Breeze symbolic icons are kept; the scope of the app icons (Eden-format app icons and folders only, or a full family) is decided in that phase.

## Color

### Dark scheme (Q15)

The dark scheme is **Flexoki Coeso** (`FlexokiCoeso.colors`, the scheme already in use), unchanged except for two Breeze leftovers in the Complementary group, which take Flexoki dark values. Any color the theme needs beyond these (Plasma Style, dock, states) comes from the Flexoki dark scale.

| Role (KDE color group) | Background | Alternate | Text | Inactive text |
|---|---|---|---|---|
| Window, View | `#100F0F` | `#1C1B1A` | `#CECDC3` | `#6F6E69` |
| Header | `#100F0F` | `#1C1B1A` | `#CECDC3` | `#878580` |
| Button | `#363430` | `#42413C` | `#CECDC3` | `#6F6E69` |
| Tooltip | `#1C1B1A` | `#282726` | `#CECDC3` | `#6F6E69` |
| Complementary | `#1C1B1A` | `#282726` | `#CECDC3` (was `#FCFCFC`) | `#878580` (was `#A1A9B1`) |
| Selection | `#4385BE` | `#4385BE` | `#100F0F` | `#100F0F` |

Focus and hover decoration: `#4385BE`. Window manager: active title `#100F0F`, inactive `#1C1B1A`.

Shell material tokens used by the dock and panels:

| Role | Color |
|---|---|
| Dock and panel surface | `#282726` |
| Raised control | `#343331` |
| Border | `#575653` |
| Strong text | `#F2F0E5` |
| Warm highlight | `#FFFCF0` |
| Accent | `#4385BE` |

### Light scheme (Q10, Q16)

The light scheme ships in the first release. It mirrors Coeso's roles, filled with the official Flexoki light scale:

| Role (KDE color group) | Background | Alternate | Text | Inactive text |
|---|---|---|---|---|
| Window, View, Header | `#FFFCF0` | `#F2F0E5` | `#100F0F` | `#6F6E69` |
| Button | `#E6E4D9` | `#DAD8CE` | `#100F0F` | `#6F6E69` |
| Tooltip, Complementary | `#F2F0E5` | `#E6E4D9` | `#100F0F` | `#6F6E69` |
| Selection | `#205EA6` | `#205EA6` | `#FFFCF0` | `#FFFCF0` |

Border: `#CECDC3`. Focus and hover decoration: `#205EA6`. Shell surface: `#F2F0E5`; raised control: `#E6E4D9`.

Performance is measured on the dark scheme only; color does not change the cost.

Not yet reviewed: link, visited, positive, neutral and negative text in the light scheme, and the contrast of every interaction state in both schemes.

## Geometry (Q11)

| Element | Corner radius |
|---|---|
| Dock | 24 px |
| Panel and popups | 12 px |
| Menus | 10 px |
| Buttons and fields | 6–8 px |

Where Breeze already uses a close value, the Breeze value stays.

## Motion (Q12)

- The dock magnification follows the pointer 1:1, with no lagging animation.
- On enter and exit it settles with a critically damped spring (no bounce, about 0.3 s). The return path mirrors the way in.
- It respects KDE's animation speed setting. With animations off, magnification is instant, with no motion.

## Dock native modules (Q7)

The source of the dock's native modules was lost. They are rewritten as small, documented C++/Qt modules, starting with `PanelSizing`. `RoundedBlur` is optional, since blur is off by default. The live configuration preview (`ConfigurationPreview`) waits until after the first release. The old `.so` binaries are never versioned or published.

## Visual acceptance

- Top and bottom panels share the approved material language.
- Menus, notifications, calendar, tray, tooltips, toggles and sliders follow coherent spacing and states.
- Highlights remain within their controls and do not collide with neighboring icons.
- Application tiles use the Eden geometry; folders and small symbols retain appropriate profiles.
- Notifications remain clear of the visible top panel.
- Dock height, icon size and magnification remain independent.
- Keyboard focus, reduced effects and small-screen behavior remain usable.

Breeze supplies a native foundation and fallback. Customization should be selective and maintainable.

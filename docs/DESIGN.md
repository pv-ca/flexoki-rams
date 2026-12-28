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

- **Platform (Q6):** only the Plasma 6 version shipped by the current Fedora (Fedora 44, Plasma 6.8.2 on 2026-11-13; Fedora 45, Plasma 6.8.4 on 2026-12-28).
- **Surfaces (Q2):** solid or slightly translucent. No blur by default; blur is an option, off by default.
- **Windows and apps (Q3, revised 2026-11-14 by Paulo):** the window decoration and the application style are Flexoki-Rams's own, built as a modified Breeze 6.8.2 (`src/breeze-modificado/`), installed beside Breeze under their own names (`org.pvca.flexokirams` decoration, `FlexokiRams` widget style). Changes stay small and listed in that folder's README, so each Breeze upgrade can be merged.
- **Dock (Q4):** the magnifying dock ships if it meets the performance budget; otherwise the native task manager is used.
- **Typography (Q13):** no bundled font. The system font (Noto Sans on Fedora) is used, and hierarchy comes from weight and size.
- **Icons (Q5, revised 2026-11-14):** symbolic icons are Paulo's own PVCA-Flexoki set: Lucide (ISC) adapted to Flexoki on a 22 px grid with 1.5 px rounded strokes, Wi-Fi levels shown by dimmed arcs. `scripts/gerar-icones.py` copies its symbolic contexts, adds fifteen everyday Lucide icons the set lacked (copy, trash, information, computer and the like, so they stop falling through to another theme's style), and redraws the Plasma Style tray icons from it. The 2026-11-14 review of the existing glyphs (stroke, caps, optical size, one light direction) found nothing that needed redrawing; Iconoir and Phosphor were tried before and dropped. The theme inherits the user's icon theme, so every application icon and folder not listed below stays theirs. **Cursor:** WhiteSur, 24 px, as on Paulo's desktop (shipped in `src/cursores/`). **App icons and folders (decided 2026-11-14):** the KDE apps the dock and menus show get a Flexoki tile (`scripts/gerar-icones-de-app.py`): a 56 px rounded square on a 64 px grid, corner 13 px, a gradient from the 400 to the 600 tone of one hue, one Lucide glyph in paper white; the glyph must reach 3:1 against the lighter end (`tests/verificar-icones-de-app.py`, which is why yellow and cyan start at their 600 tone). Brand apps such as Firefox keep their own icon. Folders are a Flexoki blue glass folder, a paper sheet behind a translucent front (redrawn 2026-12-28, chosen by Paulo over a paler glass), with the glyph of its kind from 32 px up, and the glyph alone as a line icon below that, for sidebars. Since 2026-12-27 (decided by Paulo) the set also has the plain folder, home, trash, network, remote and recent, and System Settings, so the dock, the launcher and the file dialogs show one family. **Special folders (2026-12-28):** `scripts/pastas_especiais.py` gives every other folder name of Breeze the same glass folder with a Lucide symbol; the folder colors of Dolphin take the Flexoki hues and keep them in lists. **Settings, devices and emblems (2026-12-28, chosen by Paulo over colored and plain line icons):** `scripts/placas.py`. A settings page is a glass plate in the hue of its section, a device a gray one, an emblem a round one with a paper rim; a name Breeze also has among actions or status stays a line, so menus do not get plates. **File types (decided 2026-12-28, chosen by Paulo over a paper sheet in a glass pocket and a paper sheet with a glass foot):** one sheet of colored glass per family, with a Lucide symbol; `scripts/tipos_de_arquivo.py` maps Breeze's 215 drawings to 34 families, so every name Breeze answers for gets one and no Breeze sheet shows among them. **Application icons (revised 2026-12-28, decided by Paulo):** the KDE apps have glass icons on the plate of `docs/ICON-STANDARD.md`, light in `flexoki-rams` and with graphite plates in `flexoki-rams-dark`, which each Global Theme selects; they replace the 2026-11-14 tiles. Rule found by testing: KIconLoader answers an unknown name with the icon named like its prefix, inside one theme, so `folder` would replace `folder-new` and `preferences-system` about 90 settings pages. `install.sh` therefore links the drawings that answered before, from the user's theme, its parents and Breeze, size by size (`keep_neighbours`), and `tests/verificar-instalacao.sh` asks KIconLoader for each of them.

## Color

### Dark scheme (Q15)

The dark scheme (`src/color-schemes/FlexokiRamsDark.colors`) is **Flexoki Coeso** (`FlexokiCoeso.colors`, the scheme already in use), with these changes only:

- Two Breeze leftovers in the Complementary group take Flexoki dark values.
- Inactive text on buttons and tooltips is raised to reach 3:1 (contrast review, 2026-11-13).
- Inactive text in Window and View goes from Flexoki base-600 to base-500 (`#878580`), the value Header, Tooltip and Complementary already use. It passed WCAG (3.7:1) but measured APCA Lc 26, below what any text needs; base-500 gives 5.2:1 and Lc 37 (color analysis, 2026-11-14, `docs/CORES.md`).
- The `[WM] activeFont=SF Pro Display` line is removed, so window titles use the system font (Q13).

Any color the theme needs beyond these (Plasma Style, dock, states) comes from the Flexoki dark scale.

| Role (KDE color group) | Background | Alternate | Text | Inactive text |
|---|---|---|---|---|
| Window, View | `#100F0F` | `#1C1B1A` | `#CECDC3` | `#878580` (was `#6F6E69`) |
| Header | `#100F0F` | `#1C1B1A` | `#CECDC3` | `#878580` |
| Button | `#343331` | `#403E3C` | `#CECDC3` | `#9F9D96` (was `#6F6E69`) |
| Tooltip | `#1C1B1A` | `#282726` | `#CECDC3` | `#878580` (was `#6F6E69`) |
| Complementary | `#1C1B1A` | `#282726` | `#CECDC3` (was `#FCFCFC`) | `#878580` (was `#A1A9B1`) |
| Selection | `#4385BE` | `#4385BE` | `#100F0F` | `#100F0F` |

Focus and hover decoration: `#4385BE`. Accent text: link and active cyan `#3AA99F`, visited purple `#C4B9E0`, positive green `#BEC97E`, neutral yellow `#ECCB60`, negative red `#F89A8A`. Window manager: active title `#100F0F`, inactive `#1C1B1A`.

Shell material tokens used by the dock and panels:

| Role | Color |
|---|---|
| Panel, popup and dock surface | the window color, `#100F0F` in the dark scheme, at 0.85 opacity: one surface for the panel, preview popups, menus, tooltips and the dock plate (Plasma Style frames and `ShellMaterial.qml`; see the Dock note below) |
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

Border: `#CECDC3`. Focus and hover decoration: `#205EA6`. Shell surface: the window color `#FFFCF0` at 0.85 opacity (panels, popups, menus and the dock plate); raised control: `#E6E4D9`.

Accent text uses the Flexoki hues. In each group, the step is the lightest of 600, 700 and 800 that reaches 4.5:1 on both of that group's backgrounds. Flexoki's 600 accents fall just below that on paper.

| Group | Link, active | Visited | Positive | Neutral | Negative |
|---|---|---|---|---|---|
| Window, View, Header, Tooltip, Complementary | `#1C6C66` | `#5E409D` | `#536907` | `#664D01` | `#AF3029` |
| Button | text `#100F0F`, active `#164F4A` | `#5E409D` | `#3D4C07` | `#664D01` | `#942822` |

Performance is measured on the dark scheme only; color does not change the cost.

### Contrast check

`tests/verificar-contraste.py src/color-schemes/*.colors` checks every text color of every KDE color group against that group's two backgrounds. Text must reach 4.5:1 and inactive text 3:1. Both schemes pass. For comparison, Breeze Dark and Breeze Light fail the same check 140 times, mostly on selection and accent colors.

## Geometry (Q11)

| Element | Corner radius |
|---|---|
| Dock | 24 px |
| Panel and popups | 12 px |
| Menus | 10 px |
| Buttons and fields | 9 px in KDE applications, 6 px in GTK |

Where Breeze already uses a close value, the Breeze value stays.

Breeze draws panels, popups and tooltips with 6 px corners. The Plasma Style regenerates those three frames with 12 px corners and gives popups and tooltips 6 px of padding, so content corners are concentric (12 − 6 = 6, the button radius). List rows (Kickoff, tray lists, Bluetooth, calendar) are borderless 6 px fills in the focus color at 70 % opacity (Paulo, 2026-12-28, seeing it beside the gray one), and an open panel icon sits on a 6 px pill in the selection color at 30 % (`scripts/gerar-itens.py`; Breeze uses a 5 px outlined blue row and a 2 px underline). Measured in a headless capture on 2026-11-20: Plasma draws the mouse hover, keyboard focus and the current Kickoff category with the same `hover` state, so they share one fill. A 2 px accent outline on that state was tried and turned down by Paulo on 2026-12-27; until 2026-12-28 the fill was a quiet gray, at about 1.3:1. The lists draw the fill at 60 %, so the selected search row stays under 3:1; today in the calendar passes in the light scheme. The solid `#4385BE` `selected` state is written for views that select, but none of the six popups used it. Two traits of the reference concept are out of the style's reach: the popup touches the bar (0 px, the shell places the window and the frame's top edge is not drawn under a top panel) and the pill hugs the clock text (item sizes are the shell's; since 2026-12-27 it at least covers the text, with no inset sideways). Popups and tooltips have the dock plate's 1 px text-color edge at 22 % (2026-12-27): a dark popup over a dark window had none.

## Repository structure

Learned from WhiteSur-kde, Orchis-kde, Colloid-kde, Layan-kde, Sweet-kde and catppuccin/kde (read on 2026-11-13):

- **Mirror the install folders.** Every reference repository keeps one folder per KDE component (`color-schemes/`, `plasma/desktoptheme/`, `plasma/look-and-feel/`, and so on), copied as-is by the installer. `src/` follows the same layout.
- **Ship only the difference.** Layan keeps a shared folder plus a small per-variant delta. Colloid's light style overrides only the 16 frame files that carry the corner radius. Catppuccin keeps Breeze's Plasma Style (`[plasmarc][Theme] name=default`) and patches three SVGs. Flexoki-Rams ships one Plasma Style without a `colors` file, which follows the active color scheme and so needs no per-variant copy.
- **Override a frame in every variant.** Colloid overrides the base, `translucent/` and `solid/` copies of each frame together; otherwise the corners change when the blur effect or compositing does.
- **Generate repeated assets, and test them.** Catppuccin builds its files from templates and tests that every variant has the same set of files. Here the frames come from a script and a test checks their IDs against Breeze.
- **The Global Theme's `defaults` sets only what the theme owns.** `plasma-apply-lookandfeel` applies every key as written, so a key for something the theme does not ship (a cursor, Kvantum) overwrites the user's own setting. Catppuccin removes such sections. Flexoki-Rams sets the color scheme, the Plasma Style and the Breeze decoration only.
- **Install with KDE's tools, and ship an uninstaller.** Catppuccin installs the Global Theme with `kpackagetool6 -i` (`-u` to update). Most of the others also ship `uninstall.sh`.
- **Not adopted:** Kvantum (the application style is a modified Breeze, Q3), Latte Dock layouts, and copies of Breeze's Plasma icons (WhiteSur and Orchis ship 77 of them).

## Global Theme and installer (2026-11-13)

- Two Global Theme packages, `org.pvca.flexoki-rams-dark.desktop` and `org.pvca.flexoki-rams-light.desktop`, like Breeze and Breeze Dark. Plasma's automatic light/dark switching pairs two separate packages. Both use the one Plasma Style `flexoki-rams`.
- Each `defaults` sets the color scheme, the `flexoki-rams` Plasma Style, the window decoration, the widget style, the icon theme, the cursor and the wallpaper. Fonts stay as the user has them.
- Layout (2026-11-13): a flush top bar (launcher, global menu, tray, clock) and the floating dock centered at the bottom, like the reference. It is applied only on an explicit layout reset, so appearance switching never touches panels. No splash or lock screen: like Breeze Dark, the packages fall back to Breeze's.
- Top bar (2026-12-28, chosen by Paulo over a floating bar and two islands, after macOS's menu bar): flush, translucent, 30 px; a margin, the theme's four-square launcher mark, the active app's name in semibold (`org.pvca.flexokiappname`), the global menu, then tray and clock, the clock fixed at the menu's size. The Plasma logo's loose dots at the very corner looked cut off. Options, all from Plasma's own windows: a floating bar is the panel's own switch; two islands is the layout template under "Add Panel"; the launcher's icon picker also has a disc (`start-here-flexoki-rams-circle-symbolic`). This replaces the 24 px bar of 2026-11-13.
- The dock dodges windows (2026-12-27): its window reserves the height of a magnified icon, so a maximized window left a 104 px gap. Hiding under windows is also the default of Dash to Dock (`intellihide`), and Plasma does it with the panel's own `dodgewindows`.
- Top bar width (2026-11-21): the layout keeps a flexible spacer between the global menu and the tray, so the bar fills the screen. Plasma then ignores "Preencher conteúdo" (fit) on that panel; a fixed-size or no spacer makes fit shrink the bar (measured 302 to 548 px, centered), but then "Preencher largura" leaves every widget at the left edge. Stock Plasma behaves the same, so the default stays flexible and the fit variant is a per-user spacer change. The panel's "Opaco" works (the window color exactly); its "Transparente" and "Adaptativo" stay at 0.85, so over a dark wallpaper they differ from it by a few levels only.
- No preview image until the on-screen check.
- `install.sh` installs for the current user only (`~/.local/share`, no `sudo`), copying with `kpackagetool6 -i`/`-u`, and installs both variants; the variant is chosen when applying. It refuses to overwrite a development symlink.
- `uninstall.sh` switches back to the matching Breeze (Global Theme, Plasma Style or color scheme) if a Flexoki-Rams part is active, then removes only what `install.sh` installed.
- The Plasma Style's `metadata.json` carries `"KPackageStructure": "Plasma/Theme"`; without it `kpackagetool6` installs the package but cannot find it to upgrade or remove it.

## Login screen (2026-11-14)

Fedora 44 ships Plasma Login, whose greeter is compiled in and takes no theme, so only its wallpaper and colors could change. Paulo chose SDDM with an own theme, "priorizando leveza, elegância e velocidade":

- Plain QtQuick and `SddmComponents` only: no blur, shaders, video or Plasma components. The background is the project's own soft-light image (`fundo.jpg`, 59 KB, from `scripts/gerar-fundo.py`); emptying `theme.conf` `background=` falls back to the plain Flexoki ground, the fastest option.
- One centered column: a 96 px light clock, the date, the user's name, a 280 × 40 password field with 8 px corners and an accent border on focus, the error line. Session name at the bottom left, suspend, restart and power at the bottom right, dimmed until hovered.
- Flexoki dark colors; text comes from SDDM's own translations (`TextConstants`).
- `scripts/instalar-tela-de-login.sh` (sudo) installs `sddm` and `sddm-wayland-plasma`, copies the theme to `/usr/share/sddm/themes/`, and switches the enabled display manager; `--remover` switches back.

## Decisions of 2026-11-14 (after comparing with Paulo's own desktop)

Paulo's desktop uses SF Pro Text, the "Shell Glass" Plasma theme (translucent, event-driven blur), Darkly with Darkly Rounded, Magic Lamp, a notification-placement KWin script and GTK settings. What Flexoki-Rams takes from it, and what it leaves:

- **Fonts:** the repository never bundles SF Pro (Apple's license forbids redistribution) and the Global Themes leave fonts as the user has them. A script outside the repository installs it on Paulo's own accounts.
- **Surfaces:** solid by default. A translucent variant is considered only after the measurement against Breeze, and Shell Glass's SVGs (GPLv2, third party) are not copied.
- **KWin extras:** Magic Lamp and the notification script stay out of the Global Themes (KWin effects are a per-machine choice). The script comes back only if notifications collide with the top bar or the dock on a real screen.
- **GTK:** themed by one CSS file (`src/gtk/flexoki-rams.css`) imported from `gtk.css`, not by a full GTK theme: it points libadwaita's named colors at the colors KDE writes to `colors.css` for the active scheme, and rounds controls to 6 px and windows to 12 px. A full theme would have to be rebuilt against every GTK and libadwaita release; the named colors are a stable interface. GTK 3 relies on the Breeze GTK theme (what KDE selects), which reads the same colors.
- **Installer safety:** `install.sh` copies `kdeglobals`, `kwinrc`, `kcminputrc`, `plasmarc` and the panel layout to `~/tema-backup-<date>` first and remembers the path for `uninstall.sh`.
- **Click on a group (2026-12-28):** it goes through the windows, or shows small or large previews. KDE's fourth choice, a textual list, is gone: it never worked in this dock, and going through the windows also stands in for the large previews when KWin's Window View is off.
- **Dock marks (2026-12-27):** an open app has a 4 px dot, a group two, and the active one a 14 px accent dash, so shape and not only color tells them apart. Progress is a 6 px bar at the icon's lower edge, and the keyboard focus a 2 px accent ring.
- **Dock (2026-11-14):** the plate follows the color scheme instead of a fixed dark gray: the window color (paper in a light scheme) at 0.85 opacity with a 1 px text-color border. **Revised 2026-11-19:** it first lifted the dark window color a tenth toward the text color at 0.78 opacity, which made it grayer than the preview popups and menus, whose frames (Plasma Style, `dialogs/background.svgz`) draw the plain window color at 0.85. The plate now uses the same color and opacity as those frames, from one value in `ShellMaterial.qml`. The audio indicator on a task is display-only by default (`interactiveMute` is off), so a click near the icon's corner can no longer mute the app; muting stays in the context menu. **Revised 2026-11-20:** Paulo wants to mute from the dock, so `interactiveMute` is on again, and the speaker sits on a small plate in the shell material above the app icon. Two causes for the missing badge: the badge was created at z 0 under the app icon (z 1, Task.qml), found by the external review and confirmed in the code, and the symbolic icon is drawn in the text color, which vanishes on white app tiles such as Edge's (inferred from a screenshot). **Revised 2026-12-28:** the speaker grows with the icon, from the same point; standing still, it covered the middle of the magnified icon, and a click meant for the app muted it. Checked with a made-up stream (`tests/verificar-tela.sh selo-de-som`), not with real sound. Running apps show a 4 px dot under the icon (accent for the active window, text color for the others, dimmer when minimized), as the macOS dock does and without its extra tile, which clashed with the icon tiles; hover keeps a faint tile and attention a red one. Icon 48 px, dock 72 px, 14 px under the icon for the dot and 10 px above it. Magnification and motion are unchanged (Q12).
- **Wallpaper:** the project's own, generated, two variants lit from the upper left (`src/fundos/`); also behind the login. **Revised 2026-12-28:** the Global Themes select it, on the desktop and the lock screen; Plasma keeps a wallpaper the user has picked (checked by applying both variants over one). The light scheme's Complementary group stays light, so the lock screen clock is dark: right on this wallpaper, hard to read over a dark photo of the user's until the pointer moves. Breeze's dark group is the reverse, and was measured unreadable on ours.
- **Text editors (2026-12-28):** KWrite and Kate pick the installed editor theme whose background equals the scheme's View background, so `src/editor/` is generated from the schemes and nothing has to be set.
- **Login screen:** an opt-in extra with its own script, not part of the default `install.sh`.
- **Address bar and scroll bars:** Dolphin's breadcrumb bar has no box, as in Darkly; its edit mode keeps the field. Scroll bars are Darkly's: a 4 px flat handle, no separator line. Method: capture both styles in the same headless Plasma and compare pixels, not by eye. **Revised 2026-12-27 by Paulo:** the whole application style now draws like Darkly, radii included, still on Breeze's code; only the colors stay Flexoki-Rams's. The exceptions are listed in `src/breeze-modificado/README.md`.

## Licensing (2026-11-13)

The Plasma Style is `LGPL-2.1-or-later`, Breeze's license, because its frames are generated from Breeze's SVGs. The Global Theme packages use the same license.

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

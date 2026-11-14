# Licensing status

A repository-wide license has not been selected yet. Do not treat this scaffold as a statement that all future assets share one license.

Before the first release, record the origin, copyright notices and license of each reused component. KDE/Breeze code, third-party artwork, application logos and project-created assets may require different treatment.

Preserve required notices and provide component-specific license files and credits. Confirm the scope of any final repository license before adding it. Component licenses recorded so far: the Plasma Style (`src/plasma/desktoptheme/flexoki-rams/`) and the Global Themes (`src/plasma/look-and-feel/`) are `LGPL-2.1-or-later`, Breeze's license, because the Plasma Style's frames are generated from Breeze's SVGs.

## Per-component record (2026-11-13)

Facts read from the files and from the installed Fedora 44 packages. "Open" marks a decision not yet taken; "unverified" marks a fact not checked against the upstream source.

- Plasma Style `src/plasma/desktoptheme/flexoki-rams/`: `LGPL-2.1-or-later` (decided). Frames generated from Breeze's SVGs by `scripts/gerar-molduras.py`; keep Breeze's copyright notices.
- Global Themes `src/plasma/look-and-feel/`: `LGPL-2.1-or-later` (decided), except the previews (below).
- Color schemes `src/color-schemes/*.colors`: the keys and structure follow Breeze's `BreezeDark.colors`, whose header reads `SPDX-License-Identifier: LGPL-2.0-or-later` (Andrew Lake, Marco Martin, Nate Graham and others). The color values come from the Flexoki palette by Steph Ango, published under MIT (unverified against upstream). The dark scheme starts from the local `FlexokiCoeso.colors`, whose origin is not recorded. Open: license and copyright lines for these files; `LGPL-2.1-or-later` plus an MIT credit for Flexoki would match the rest.
- Dock `src/plasma/plasmoids/org.pvca.flexokidock/`: `GPL-2.0-or-later`, adapted from PlasmaDock (Tyler Wagler, Victor Calles), which carries KDE task manager code (`SPDX-FileCopyrightText` Eike Hein, Nate Graham). The old native `.so` files have no source and are never versioned or published.
- `scripts/`, `tests/`, `install.sh`, `uninstall.sh`: project code with no reused source. Open: license (none declared yet).
- `docs/`, `README.md`, `CHANGELOG.md`: project text. Open: license.
- `src/icons/`, `src/kwin/`, `assets/`: placeholders with only a README; nothing to license yet.

Exception: the preview images (`src/plasma/look-and-feel/*/contents/previews/`) are screenshots that show the Fedora 44 KDE wallpaper (package `f44-backgrounds-kde`, `CC-BY-SA-4.0`, by the Fedora Design Team). They are `CC-BY-SA-4.0` and must carry that credit. Retake them over a project-owned or permissively licensed wallpaper if that matters before release.

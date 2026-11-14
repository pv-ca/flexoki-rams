# Licensing status

Decided on 2026-11-13: the repository follows the KDE Licensing Policy and the REUSE specification, as Breeze does. Each file's license is set by its header or by `REUSE.toml`; license texts live in `LICENSES/`. Check with `reuse lint`. Code and artwork are `LGPL-2.1-or-later`, documentation `CC-BY-SA-4.0`, trivial config `CC0-1.0`; derived parts keep their upstream license (below).

Before the first release, record the origin, copyright notices and license of each reused component. KDE/Breeze code, third-party artwork, application logos and project-created assets may require different treatment.

Preserve required notices and provide component-specific license files and credits. Confirm the scope of any final repository license before adding it. Component licenses recorded so far: the Plasma Style (`src/plasma/desktoptheme/flexoki-rams/`) and the Global Themes (`src/plasma/look-and-feel/`) are `LGPL-2.1-or-later`, Breeze's license, because the Plasma Style's frames are generated from Breeze's SVGs.

## Per-component record (2026-11-13)

Facts read from the files and from the installed Fedora 44 packages. "Open" marks a decision not yet taken; "unverified" marks a fact not checked against the upstream source.

- Plasma Style `src/plasma/desktoptheme/flexoki-rams/`: `LGPL-2.1-or-later` (decided). Frames generated from Breeze's SVGs by `scripts/gerar-molduras.py`; keep Breeze's copyright notices.
- Global Themes `src/plasma/look-and-feel/`: `LGPL-2.1-or-later` (decided), except the previews (below).
- Color schemes `src/color-schemes/*.colors`: the keys and structure follow Breeze's `BreezeDark.colors`, licensed LGPL-2.0-or-later by its header (Andrew Lake, Marco Martin, Nate Graham and others). The color values come from the Flexoki palette by Steph Ango, published under MIT (unverified against upstream). The dark scheme starts from the local `FlexokiCoeso.colors`, whose origin is not recorded. Licensed `LGPL-2.1-or-later AND MIT`.
- Dock `src/plasma/plasmoids/org.pvca.flexokidock/`: `GPL-2.0-or-later`, adapted from PlasmaDock (Tyler Wagler, Victor Calles), which carries KDE task manager code (`SPDX-FileCopyrightText` Eike Hein, Nate Graham). The old native `.so` files have no source and are never versioned or published.
- Window decoration and application style `src/breeze-modificado/`: a modified copy of Breeze 6.8.2 (Fedora 44 source package), `GPL-2.0-or-later` like its source; files keep their Breeze `SPDX` headers. One snippet in `kstyle/breezestyle.cpp` comes from Qt under `LicenseRef-Qt-Commercial OR LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only`; the project uses it under `GPL-2.0-only`.
- Icon theme `src/icons/flexoki-rams/`: Paulo's PVCA-Flexoki symbolic icons, from Lucide (`ISC`, "Copyright (c) 2026 Lucide Icons and Contributors", source commit in `lucide-source.json`). Plasma Style tray icons `src/plasma/desktoptheme/flexoki-rams/icons/`: Breeze files with matching elements replaced by those icons, `LGPL-2.1-or-later AND ISC`.
- Cursor `src/cursores/WhiteSur-cursors/`: WhiteSur cursors by Vince Liuice, `GPL-3.0-only` (unverified against upstream; its folder carries no license file).
- Login screen `src/sddm/flexoki-rams/`: project QML, `LGPL-2.1-or-later`; its four icons come from the Flexoki-Rams icon theme (Lucide, ISC).
- Konsole color schemes `src/konsole/`: Flexoki palette values, `LGPL-2.1-or-later AND MIT` like the color schemes.
- `scripts/`, `tests/`, `install.sh`, `uninstall.sh`: project code with no reused source. `LGPL-2.1-or-later`.
- `docs/`, `README.md`, `CHANGELOG.md`: project text. `CC-BY-SA-4.0`.
- `src/icons/`, `src/kwin/`, `assets/`: placeholders with only a README; nothing to license yet.

Exception: the preview images (`src/plasma/look-and-feel/*/contents/previews/`) are screenshots that show the Fedora 44 KDE wallpaper (package `f44-backgrounds-kde`, `CC-BY-SA-4.0`, by the Fedora Design Team). They are `CC-BY-SA-4.0` and must carry that credit. Retake them over a project-owned or permissively licensed wallpaper if that matters before release.

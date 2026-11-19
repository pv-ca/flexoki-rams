# Changelog

## Unreleased

- Add `install.sh --sem-icones-de-apps`, which installs the symbolic icons but not the application tiles (Dolphin, Konsole and others) or the blue folders, so those names keep coming from the icon theme the user already uses.
- Add the Flexoki-Rams login screen, an SDDM theme in plain QtQuick (clock, date, user, password; no blur or video), and `scripts/instalar-tela-de-login.sh` to switch Fedora from Plasma Login to SDDM with it, or back with `--remover`.
- Add Flexoki-Rams symbolic icons (Paulo's Lucide set adapted to Flexoki) for apps and the tray, installed over the user's icon theme, and the WhiteSur cursor; both Global Themes select them.
- Draw the window buttons as thin monochrome glyphs (dash, square, cross) with the title at the left, as in Darkly Rounded; hover shows a soft circle, red for close.
- Add the Flexoki-Rams window decoration and application style, a modified Breeze 6.8.2 built by `install.sh` into `~/.local`: 12 px window corners, Flexoki-colored close, minimize and maximize circles, 6 px controls. Both Global Themes select them.
- Add light and dark Global Themes sharing the `flexoki-rams` Plasma Style, and user-scoped `install.sh` and `uninstall.sh`.
- Add preview images to both Global Themes.
- Ship a default layout in both Global Themes: a flush top bar and the floating dock, used only on a layout reset.
- Add Flexoki-Rams Dark and Light Konsole color schemes, installed by `install.sh`.
- Make `uninstall.sh` replace the dock in panels with the icon task manager before removing it.
- Make `install.sh` refuse, before installing anything, an old package copy that `kpackagetool6` cannot upgrade.
- Install the dock from `install.sh`, with its task manager backend built from plasma-desktop sources so it loads without Plasma's stock task manager; warn at login when a Plasma upgrade needs a rebuild. Removing the dock gives the panel its thickness back.
- Make the Quick Settings dark mode switch toggle between Flexoki-Rams Light and Dark instead of Breeze; `uninstall.sh` hands it back to Breeze.
- Plan light and dark variants and a simple user-scoped installation workflow.

- Establish the repository structure and project introduction.
- Record design, icon geometry, compatibility and performance requirements.
- Reserve source directories for KDE theme components and the dock.

No installable release is available yet.

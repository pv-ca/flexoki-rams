# Changelog

## Unreleased

## 0.1.0 (2026-12-28)

First release.

- Glass icons for six more KDE programs: Ghostwriter, the KMail import wizard, KTnef, Icon Explorer, the GnuPG log viewer and Sieve Editor.
- The row under the mouse or the keyboard in the desktop's popups, and today in the calendar, are filled in blue instead of a faint gray.
- A new top bar in the Global Themes' layout: a little taller and translucent, the theme's own launcher mark away from the screen's corner, the active app's name beside its menu, and more room between the tray icons. "Add Panel" offers a two-island version, and the launcher can use a disc instead of the squares. Reset the layout to get it; applying the theme alone does not touch your panels.
- KDE's own task manager follows the theme: the active app has a faint rounded plate and an accent dash, an open one a short neutral mark, instead of Breeze's square tiles. The dock is unchanged.
- Add a window frame made of files only (`src/kwin/aurorae`, light and dark), for the planned edition that needs no compiling. `install.sh` does not install it yet.
- Fix what the 2026-12-27 design review found on the desktop; `tests/verificar-tela.sh` accuses each defect on the version before and checks both variants:
  - Dock: the right click no longer gets lost after a menu closed with Esc; Meta+number works right after applying the Global Theme; menus and settings follow the system's language (KDE's own translations, plus Portuguese for the texts only this dock has); the settings page fits its window; progress is a thin bar on the icon; the keyboard focus has a ring, which the pointer does not leave behind; the active app has a dash and the open ones a dot; every point between two icons belongs to one of them; icons that arrive several at once react to the pointer; an app's description wraps instead of being cut.
  - The layout's dock gets out of the way of windows (`dodgewindows`), so a maximized window uses the whole screen.
  - Windows: an inactive title bar now differs from the active one. Plasma ignores the inactive title color of a color scheme, so the decoration takes care of it.
  - Light scheme: disabled fields and bars are no longer yellow.
  - Popups and tooltips have the dock's 1 px edge. GTK 3 windows have the same edge as the others and clean corners below the header bar; maximized GTK windows are square.
  - The Education and Utilities categories have their own icons.
  - One icon family in the dock, the launcher and the file dialogs: System Settings, the plain folder, home, trash, network, remote and recent now have Flexoki icons, as lines below 32 px. Names that start like them (`folder-new`, `preferences-system-network`) keep the drawing they had.
- New application icons for the KDE apps, in glass, 46 drawings in 15 sizes. The dark Global Theme selects the new `flexoki-rams-dark` icon theme, where the paper plates become graphite. `install.sh` and `uninstall.sh` handle both, and `--sem-icones-de-apps` leaves both out.
- The blue folders are glass too: a paper sheet behind a translucent front, with the same symbols. `tests/verificar-icones-de-app.py` measures the symbol against the lightest part of the glass.
- The Global Themes bring the project's own wallpaper, dark or light with the color scheme, on the desktop and the lock screen. A wallpaper the user has picked stays.
- KWrite and Kate take Flexoki colors, background included, through two editor themes they pick on their own (`scripts/gerar-tema-do-editor.py`).
- Every special folder name Breeze has is a glass folder: its own symbol, or the Flexoki hue picked in Dolphin's folder color (210 names).
- System Settings pages and devices are glass plates with a symbol, and emblems are round ones (rating stars in gold). 88 of the 100 settings pages have one; names that are also menu symbols (log out, run) stay lines. `--sem-icones-de-apps` leaves them out too.
- File types have their own icons: a sheet of colored glass with the symbol of its family (34 families, under the 520 names Breeze answers for), and the symbol alone as a line icon below 32 px. `--sem-icones-de-apps` leaves them out too.
- Dock: the speaker on an app that plays sound stays sharp while the icon is magnified.
- New pictures of the whole desktop, half dark and half light, in the README and as the previews of both Global Themes, over the project's own wallpapers.
- Replace `scripts/capturar-desktop.sh`, which picked up the user's own theme, with `tests/verificar-tela.sh vitrine`.
- Draw the application style like Darkly 0.6.3, still on Breeze's code: 9 px corners, soft shadows instead of outlines, solid accent on focus, pill tabs, menu rows and selections, no lines between panels. `tests/comparar-estilos.py` measures the difference; the deliberate exceptions, mostly text Darkly leaves unreadable, are in `src/breeze-modificado/README.md`.
- Compute the dock's magnification once per frame instead of once per icon that moves, with the same motion. Sweeping a 16-icon dock takes 28 to 30% less of the shell's main thread; at rest nothing runs. `tests/verificar-tela.sh ampliacao` checks both.
- Show the keyboard focus everywhere in the application style: the line under the current row of a list is now in the accent color (it was the background's), and read-only texts, dials and check boxes or radio buttons without text get a ring of at least 3:1. `tests/estados-do-estilo.py` checks it.
- Draw the application style's shadows from a small cached picture, so buttons and fields take about as long as Breeze's.
- Fix the dock icon turning blurry while magnified: the icon is now rasterized at the peak size during hover and scaled down, instead of stretching the rest-size texture (sharpness 0.34 → 1.01 of a native render at 1.5×; at rest it is unchanged).
- Dock: the speaker on an app that plays sound mutes it on a click, on a small plate that stays readable over a white icon and grows with the icon. A file held over an app now brings its window forward (it did nothing). Meta+number opens the app at that place, on the dock that shows the active window when there are two. A click on a group no longer offers a textual list of its windows, which never worked here; that choice now goes through the windows. The shortcuts for the previous and next task and for moving a task, which did nothing, are gone.
- The layout's top bar is 24 px at the default font, with the weekday, day and month beside the time.
- Add `install.sh --sem-icones-de-apps`, which installs the symbolic icons but not the application tiles (Dolphin, Konsole and others) or the blue folders, so those names keep coming from the icon theme the user already uses.
- Add the Flexoki-Rams login screen, an SDDM theme in plain QtQuick (clock, date, user, password; no blur or video), and `scripts/instalar-tela-de-login.sh` to switch Fedora from Plasma Login to SDDM with it, or back with `--remover`.
- Add Flexoki-Rams symbolic icons (Paulo's Lucide set adapted to Flexoki) for apps and the tray, installed over the user's icon theme, and the WhiteSur cursor; both Global Themes select them.
- Draw the window buttons as thin monochrome glyphs (dash, square, cross) with the title at the left, as in Darkly Rounded; hover shows a soft circle, red for close.
- Add the Flexoki-Rams window decoration and application style, a modified Breeze 6.8.2 built by `install.sh` into `~/.local`: 12 px window corners. Both Global Themes select them.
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

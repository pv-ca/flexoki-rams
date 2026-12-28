# Dock widget component

Reserved for reviewed QML, configuration and the focused Qt native module. Keep dock height, icon size and magnification independent. Live preview must remain transient until Apply/OK; Cancel/Discard restores the applied configuration. Compiled modules require documented build dependencies and compatibility.

## Origin

Imported on 2026-11-13 from the working local install of `org.pvca.flexokidock` 8.0 (identical to the 2026-11-04 backup). It adapts [PlasmaDock](https://github.com/tylerwagler/PlasmaDock) by Tyler Wagler and Victor Calles, licensed GPL-2.0-or-later; see `metadata.json`.

## Translations

Texts that also exist in KDE's task manager use its translations (`i18ndc("plasma_applet_org.kde.plasma.taskmanager", …)`), so the dock speaks every language Plasma does. The few texts only this dock has are English in the source, with Portuguese in `po/pt_BR.po`; `install.sh` compiles every `po/*.po`.

## Native modules: removed (2026-11-13)

The old `.so` modules had no source. They are no longer needed:

- `PanelSizing` (set the panel's `thickness` to the dock height) is a QML `Binding` on `Window.window.thickness` in `main.qml`. Verified in a headless Plasma 6.8.2: the panel takes the dock height (104 px with defaults).
- `RoundedBlur` is dropped: blur is off by default (DESIGN.md Q2).
- `ConfigurationPreview` (live preview while configuring) is dropped until after the first release (Q7); settings apply on Apply/OK.

## Task manager backend (`native/`)

The dock needs Plasma's task manager `Backend` (jump lists, places, recent documents, window geometry for minimize animations) and `SmartLauncherItem` (badges, progress). Plasma ships them only inside its own `org.kde.plasma.taskmanager.so`, registered as `plasma.applet.org.kde.plasma.taskmanager` after a stock task manager has loaded, so a session whose only task manager is this dock could not load it.

`native/` builds them as a QML module that lives in the package, `contents/ui/backend/`, imported as `import "backend"`. No `QT_PLUGIN_PATH` or `QML_IMPORT_PATH` change is needed. The C++ files are copies from plasma-desktop 6.8.2 (`applets/taskmanager`, `kcms/recentFiles`); update them together with Plasma and keep the two changes in `Backend::setupShortcuts()`: it also listens to the Meta+number actions a previous task manager left in the shell, which kept the shortcuts dead after applying the Global Theme, and it does not register the shortcuts for the previous and next task and for moving a task (Meta+Ctrl+PageUp and PageDown, with and without Shift), which this dock never answered. The built module is not committed.

Build (the build dependencies are `plasma-workspace-devel`, `plasma-activities-devel`, `plasma-activities-stats-devel`, `libksysguard-devel`, `kf6-kitemmodels-devel` plus the KF6 and Qt development packages):

`install.sh` builds it with `scripts/compilar-dock.sh` and installs the dock; without the build dependencies it warns and installs the rest of the theme. `tests/verificar-backend-dock.sh` builds the module and checks that every library resolves. Devel files unpacked at user level (no `sudo`) work through `CMAKE_PREFIX_PATH`.

The module links Plasma's versioned libraries, so a Plasma upgrade can break it. The build writes a `plasma-version` stamp; an autostart entry (`~/.config/autostart/flexoki-rams-dock-check.desktop`) compares it at login and shows a notification asking to run `install.sh` again.

Verified on 2026-11-13 in a headless Plasma 6.8.2 with the dock as the only panel and no stock task manager: the dock loads and sizes its panel. Context menus, jump lists and badges were not exercised (no pointer in the headless session).

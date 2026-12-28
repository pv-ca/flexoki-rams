# Installation plan

Status: a first `install.sh` and `uninstall.sh` exist at the repository root (2026-11-13). They install the Plasma Style, both Global Themes and both color schemes for the current user with `kpackagetool6`. `uninstall.sh` takes no options; `install.sh` takes one, `--sem-icones-de-apps`, which installs the symbolic icons but not the application tiles (Dolphin, Konsole and others), the folders, the file type sheets, the settings and device plates or the emblems, so those names keep coming from the icon theme the user already uses. The variant is chosen when applying (`plasma-apply-lookandfeel -a org.pvca.flexoki-rams-dark.desktop` or `-light.desktop`). `install.sh` also sets `DefaultLightLookAndFeel` and `DefaultDarkLookAndFeel` in `kdeglobals`, so the Quick Settings dark mode switch moves between the two Flexoki-Rams variants; `uninstall.sh` deletes those keys while they still point to Flexoki-Rams. `install.sh` also builds and installs the dock widget (`org.pvca.flexokidock`) when the build dependencies listed in its README are present, and skips it with a warning otherwise. Each Global Theme ships a layout (a flush top bar and the floating dock, or Breeze's icon task manager when the dock is not installed); Plasma uses it only when the user asks to reset the layout (`plasma-apply-lookandfeel --resetLayout`, or the layout option in System Settings), so a plain apply keeps the current panels. Before removing the dock, `uninstall.sh` replaces it in every panel with Breeze's icon task manager at Breeze's panel height, so no panel is left with a broken widget (pinned launchers are not carried over). `install.sh` also builds the window decoration and application style (`src/breeze-modificado/`, a modified Breeze) into `~/.local` and adds `~/.config/plasma-workspace/env/flexoki-rams.sh`, which puts `~/.local/lib64/plugins` in `QT_PLUGIN_PATH` from the next login; log out once before applying a Global Theme. If that build fails, the installed Global Themes keep Breeze's decoration and style. The login screen is separate and system-wide: `sudo scripts/instalar-tela-de-login.sh` installs SDDM with the Flexoki-Rams theme in place of Plasma Login (from the next boot), and `sudo scripts/instalar-tela-de-login.sh --remover` goes back. The rest of this document is the original plan; options below remain unimplemented.

## Build dependencies

`install.sh` compiles the window decoration, the application style and the dock's task manager backend, so it needs a C++ toolchain and the KDE and Qt development files. On Fedora (names read with `rpm -qf` from the CMake packages that `src/breeze-modificado/CMakeLists.txt` and the dock's `native/CMakeLists.txt` look for, on Fedora 45 with Plasma 6.8.3; not tried on a clean install):

```bash
sudo dnf install cmake gcc-c++ make extra-cmake-modules kdecoration-devel kf6-frameworkintegration-devel \
    kf6-kcoreaddons-devel kf6-kcolorscheme-devel kf6-kconfig-devel kf6-kguiaddons-devel kf6-ki18n-devel \
    kf6-kiconthemes-devel kf6-kwindowsystem-devel kf6-kcmutils-devel kf6-kglobalaccel-devel kf6-kio-devel \
    kf6-knotifications-devel kf6-kservice-devel kf6-kxmlgui-devel kf6-kitemmodels-devel qt6-qtbase-devel qt6-qtsvg-devel \
    qt6-qtdeclarative-devel plasma-activities-devel plasma-activities-stats-devel libksysguard-devel \
    plasma-workspace-devel
```

`install.sh` checks the same list with `rpm -q` and prints the `dnf install` line for what is missing. On another distribution, install the packages that provide the CMake packages `ECM`, `KDecoration3`, `KF6` (CoreAddons, ColorScheme, Config, GuiAddons, I18n, IconThemes, WindowSystem, KCMUtils, FrameworkIntegration, GlobalAccel, KIO, Notifications, Service, XmlGui, and ItemModels, which `LibNotificationManager`'s CMake file asks for), `Qt6` (Core, Gui, Widgets, Svg, DBus, Qml, Quick), `PlasmaActivities`, `PlasmaActivitiesStats`, `KSysGuard` and `LibNotificationManager`. Without them `install.sh` skips the decoration and style (the Global Themes keep Breeze's) and does not install the dock, each with a warning.

## User flow

1. Download and extract a release archive, or clone the repository.
2. Run a single `install.sh` entry point and choose light, dark or both variants.
3. Log out and back in once, so Qt and KWin find the compiled window decoration and style.
4. Select the installed appearance in KDE System Settings, or run `plasma-apply-lookandfeel -a org.pvca.flexoki-rams-dark.desktop` (or `-light`). Applying before step 3 can record the Breeze style instead of `FlexokiRams` (seen 2026-11-14); apply again after logging in. Applying a supplied layout, if offered, is a separate choice.

The [MacTahoe GTK installation instructions](https://github.com/vinceliuice/MacTahoe-gtk-theme#quick-install) are a reference for a short workflow and variant selection. Our implementation targets KDE packages and does not use GTK/GNOME installers or dependencies for Plasma components.

## Proposed command interface

These options describe the intended interface; they are not available commands yet:

| Option | Intended behavior |
|---|---|
| No arguments | Offer a simple choice of light, dark or both |
| `--variant light` | Install the light variant |
| `--variant dark` | Install the dark variant |
| `--variant both` | Install both variants |
| `--uninstall` | Remove only the selected project's installed resources |
| `--help` | Explain options, dependencies and installation scope |

## Implementation requirements

- Use the current user's standard KDE data locations by default; no administrator access for ordinary theme installation.
- Check the supported Plasma/Qt version and component dependencies, reporting missing requirements clearly.
- Distinguish data-only theme components from native modules that need an appropriate binary or a documented build step.
- Keep authoring tools out of runtime dependencies unless a real installation requirement demonstrates the need.
- Package both color schemes and corresponding Global Theme selections, with shared artwork where appropriate.
- Preserve pinned apps, panel layout and independent dock preferences during installation and appearance switching.
- Track installed resources, preserve replaced versions when necessary and protect later user edits during removal/recovery.
- Install no permanent background process merely to maintain appearance.

Ready-to-run commands, distribution-specific dependencies and recovery instructions will be published after testing an actual release package. This document defines the intended installation experience; it does not certify any installation operation.

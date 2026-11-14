# Dock widget component

Reserved for reviewed QML, configuration and the focused Qt native module. Keep dock height, icon size and magnification independent. Live preview must remain transient until Apply/OK; Cancel/Discard restores the applied configuration. Compiled modules require documented build dependencies and compatibility.

## Origin

Imported on 2026-11-13 from the working local install of `org.pvca.flexokidock` 8.0 (identical to the 2026-11-04 backup). It adapts [PlasmaDock](https://github.com/tylerwagler/PlasmaDock) by Tyler Wagler and Victor Calles, licensed GPL-2.0-or-later; see `metadata.json`.

## Native modules: removed (2026-11-13)

The old `.so` modules had no source. They are no longer needed:

- `PanelSizing` (set the panel's `thickness` to the dock height) is a QML `Binding` on `Window.window.thickness` in `main.qml`. Verified in a headless Plasma 6.8.2: the panel takes the dock height (104 px with defaults).
- `RoundedBlur` is dropped: blur is off by default (DESIGN.md Q2).
- `ConfigurationPreview` (live preview while configuring) is dropped until after the first release (Q7); settings apply on Apply/OK.

## Known blocker: task manager backend

`main.qml`, `Task.qml` and `ContextMenu.qml` import `plasma.applet.org.kde.plasma.taskmanager` for `Backend` (jump lists, places, recent documents, window geometry for minimize animations). That QML module lives inside Plasma's own `org.kde.plasma.taskmanager.so` and is registered only after a stock task manager has loaded in the same `plasmashell`. In a session whose only task manager is this dock, the widget fails to load with `module "plasma.applet.org.kde.plasma.taskmanager" is not installed`. Fix: build the dock as a compiled applet whose plugin carries its own copy of `Backend` (GPL-2.0-or-later, from plasma-desktop), with a documented CMake build.

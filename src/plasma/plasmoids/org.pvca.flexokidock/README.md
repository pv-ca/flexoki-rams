# Dock widget component

Reserved for reviewed QML, configuration and the focused Qt native module. Keep dock height, icon size and magnification independent. Live preview must remain transient until Apply/OK; Cancel/Discard restores the applied configuration. Compiled modules require documented build dependencies and compatibility.

## Origin

Imported on 2026-11-13 from the working local install of `org.pvca.flexokidock` 8.0 (identical to the 2026-11-04 backup). It adapts [PlasmaDock](https://github.com/tylerwagler/PlasmaDock) by Tyler Wagler and Victor Calles, licensed GPL-2.0-or-later; see `metadata.json`.

## Native modules: source missing

`contents/ui/native` (`org.pvca.TaskBridge`, used by `Task.qml` and `ContextMenu.qml`) and `contents/ui/preview-native` (`org.pvca.DockPreview`, used by `ConfigAppearance.qml`) only had compiled `.so` files. Their C++ source has not been found, so the binaries are not committed and the widget will not load from this tree until those modules are recovered or rewritten with a documented build.

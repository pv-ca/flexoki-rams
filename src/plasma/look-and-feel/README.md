# Global Themes

Two packages, `org.pvca.flexoki-rams-dark.desktop` and `org.pvca.flexoki-rams-light.desktop`. Each `contents/defaults` sets only what Flexoki-Rams owns: the color scheme, the `flexoki-rams` Plasma Style and the Breeze window decoration. Everything else (icons, cursor, fonts, splash, lock screen) stays the user's or falls back to Breeze. `contents/layouts/org.kde.plasma.desktop-layout.js` (the same in both) adds a flush top bar (launcher, app menu, tray, clock) and a floating bottom dock, falling back to `org.kde.plasma.icontasks` without the dock; it runs only on a layout reset. The previews in `contents/previews/` are `CC-BY-SA-4.0` because they show the Fedora wallpaper (see `docs/LICENSING.md`). Decisions in `docs/DESIGN.md`, "Global Theme and installer".

Install with `install.sh` at the repository root, then apply with `plasma-apply-lookandfeel -a org.pvca.flexoki-rams-dark.desktop`.

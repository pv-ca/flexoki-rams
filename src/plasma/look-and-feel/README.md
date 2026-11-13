# Global Themes

Two packages, `org.pvca.flexoki-rams-dark.desktop` and `org.pvca.flexoki-rams-light.desktop`. Each `contents/defaults` sets only what Flexoki-Rams owns: the color scheme, the `flexoki-rams` Plasma Style and the Breeze window decoration. Everything else (icons, cursor, fonts, splash, lock screen) stays the user's or falls back to Breeze. No panel layout yet. The previews in `contents/previews/` are `CC-BY-SA-4.0` because they show the Fedora wallpaper (see `docs/LICENSING.md`). Decisions in `docs/DESIGN.md`, "Global Theme and installer".

Install with `install.sh` at the repository root, then apply with `plasma-apply-lookandfeel -a org.pvca.flexoki-rams-dark.desktop`.

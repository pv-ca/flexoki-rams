# KWin integration

Reserved for small reviewed behavior components, such as keeping notification placement clear of a visible panel. Prefer native events and bounded lifecycle over polling or additional resident services.

`aurorae/` holds the window frame of the planned edition that needs no compiling, one theme per variant, in KDE's Aurorae format. `scripts/gerar-moldura-aurorae.py` generates it; do not edit it by hand. Nothing installs it yet. Its known difference from the compiled decoration: Aurorae cannot cut the window's own corners, so a thin border stays around the content.

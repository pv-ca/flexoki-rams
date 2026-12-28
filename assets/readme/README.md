# README images

All generated, none drawn by hand. Regenerate after a visual change (`<prefix>` is where `scripts/compilar-breeze.sh` installed the plugins):

```bash
tests/verificar-tela.sh --idioma en_US --fotos /tmp/fotos vitrine                  # the whole desktop, dark and light, headless Plasma
scripts/gerar-imagens-readme.py /tmp/fotos/desktop-dark.png /tmp/fotos/desktop-light.png assets/readme
tests/estados-do-estilo.py <prefix> assets/readme/estados-dark.png dark            # widget states against Breeze
tests/estados-do-estilo.py <prefix> assets/readme/estados-light.png light
```

- `hero.png`, `paleta-escura.png`, `paleta-clara.png`: `scripts/gerar-imagens-readme.py`, which also writes the previews of both Global Themes. The hero joins the left half of the dark capture to the right half of the light one; the palettes are read from `src/color-schemes/`.
- `estados-*.png`: `tests/estados-do-estilo.py`, drawn off-screen.
- `gtk-antes-depois.png`: a libadwaita gallery (`tests/galeria-gtk4.py`) in a headless KWin, first with only the `colors.css` KDE writes for the dark scheme, then with `src/gtk/flexoki-rams.css` imported. Made by hand from that gallery, not by a script: the real `colors.css` comes from a live KDE session.

Label concepts separately from captures of an implemented release; keep personal desktop content out.

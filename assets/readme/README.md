# README images

All generated, none drawn by hand. Regenerate after a visual change (`<prefix>` is where `scripts/compilar-breeze.sh` installed the plugins):

```bash
scripts/capturar-previas.sh <prefix> /tmp/previas                                  # real Dolphin, dark and light, headless KWin
scripts/gerar-imagens-readme.py /tmp/previas/dolphin-escuro.png /tmp/previas/dolphin-claro.png assets/readme
tests/estados-do-estilo.py <prefix> assets/readme/estados-dark.png dark            # widget states against Breeze
tests/estados-do-estilo.py <prefix> assets/readme/estados-light.png light
```

- `hero.png`, `paleta-escura.png`, `paleta-clara.png`: `scripts/gerar-imagens-readme.py`. The windows are real captures composited over `src/fundos/` with a shadow; the palettes are read from `src/color-schemes/`.
- `estados-*.png`: `tests/estados-do-estilo.py`, drawn off-screen.
- `gtk-antes-depois.png`: a libadwaita gallery (`tests/galeria-gtk4.py`) in a headless KWin, first with only the `colors.css` KDE writes for the dark scheme, then with `src/gtk/flexoki-rams.css` imported. Made by hand from that gallery, not by a script: the real `colors.css` comes from a live KDE session.

Label concepts separately from captures of an implemented release; keep personal desktop content out.

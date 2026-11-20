# Tests

Checks that run without a screen or a mouse. Most need the build prefix (`scripts/compilar-breeze.sh <prefix>`);
the ones that start a headless KWin or a private D-Bus session never touch the real session.

| Test | Proves |
|---|---|
| `verificar-contraste.py src/color-schemes/*.colors` | text contrast of both color schemes |
| `verificar-molduras.py` | the 12 px frames, the row and open-icon tiles of the Plasma Style, and the dock plate's opacity equal to the frames' |
| `verificar-estilo.py <prefix>` | Qt can create the `FlexokiRams` style (the plugin key bug) |
| `estados-do-estilo.py <prefix> <out.png>` | normal, hover, focus and disabled draw differently; contact sheet vs Breeze |
| `verificar-decoracao.sh <prefix>` | the decoration loads in a headless KWin; a corrupt or missing plugin falls back to Breeze |
| `verificar-aviso-de-versao.sh` | the login warning fires when Plasma, Qt or KDecoration changed |
| `verificar-gtk.sh` | libadwaita takes the scheme's colors through `src/gtk/flexoki-rams.css` |
| `verificar-instalacao.sh` | install twice, uninstall, in a throwaway HOME: files, backups, settings round trip, no leftovers |
| `verificar-icones-de-app.py` | the app tiles and folders parse, keep the 64 px grid, give the glyph 3:1 contrast, and do not shadow the sidebar's icon names |
| `verificar-readme.py` | every link, image, anchor, command path and Global Theme id in the README and docs exists |
| `verificar-backend-dock.sh` | the dock's native backend loads |
| `verificar-paleta.py` | every color in the theme sources is a Flexoki step (exceptions in `paleta-excecoes.txt`, each with its reason) |
| `verificar-icones-estado.py` | the Plasma Style tray icons paint state marks with the color scheme, not Breeze's fixed hues |

`ajudantes-de-teste.sh` and `galeria-gtk4.py` are helpers. A passing check does not certify the live desktop: hover
feel, tooltips and the dock still need someone at the mouse.

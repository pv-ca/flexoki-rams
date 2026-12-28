# Tests

Checks that run without the real screen or mouse. Most need the build prefix (`scripts/compilar-breeze.sh <prefix>`);
the ones that start a headless KWin or a private D-Bus session never touch the real session.

| Test | Proves |
|---|---|
| `verificar-contraste.py src/color-schemes/*.colors` | text contrast of both color schemes |
| `verificar-molduras.py` | the 12 px frames, the row and open-icon tiles of the Plasma Style, and the dock plate's opacity equal to the frames' |
| `verificar-estilo.py <prefix>` | Qt can create the `FlexokiRams` style (the plugin key bug) |
| `estados-do-estilo.py <prefix> <out.png>` | normal, hover, focus and disabled draw differently (exceptions in `ON_PURPOSE`); a focus line or ring reaches 3:1; contact sheet vs Breeze |
| `comparar-estilos.py <prefix> <out-dir> [dark\|light]` | how far each widget state is from Darkly, in size and in visible pixels; needs Darkly installed; measures, never fails |
| `verificar-tela.sh [--variante dark\|light] [check ...]` | installs the theme in a throwaway HOME, opens a headless Plasma session per variant and looks at the dock, popups, windows and settings with its own mouse; accuses with a photo and a number. `--idioma de` (any KDE language) runs it in that language. `vitrine`, only when named, takes the README's pictures instead. The checks are in `tela/checar.py`, their limits in `tela/limites.json`; still accuses known defects |
| `verificar-decoracao.sh <prefix>` | the decoration loads in a headless KWin; a corrupt or missing plugin falls back to Breeze |
| `verificar-aviso-de-versao.sh` | the login warning fires when Plasma, Qt or KDecoration changed |
| `verificar-gtk.sh` | libadwaita takes the scheme's colors through `src/gtk/flexoki-rams.css` |
| `verificar-instalacao.sh` | install twice, uninstall, in a throwaway HOME: files, backups, settings round trip, no leftovers |
| `verificar-icones-de-app.py` | every app icon exists in all sizes on the standard plate, in both themes; the folders and Kate's tile keep the 64 px grid, 3:1 contrast and a line icon for small sizes |
| `verificar-familia-de-icones.py [folder]` | icons drawn by `scripts/receita_de_icones.py` stay in the family; without a folder it checks itself |
| `verificar-readme.py` | every link, image, anchor, command path and Global Theme id in the README and docs exists |
| `verificar-backend-dock.sh` | the dock's native backend loads |
| `verificar-paleta.py` | every color in the theme sources is a Flexoki step (exceptions in `paleta-excecoes.txt`, each with its reason) |
| `verificar-icones-estado.py` | the Plasma Style tray icons paint state marks with the color scheme, not Breeze's fixed hues |

`ajudantes-de-teste.sh` and `galeria-gtk4.py` are helpers. A passing check does not certify the live desktop: how
hover feels, real sound and a real monitor and graphics card still need someone at the mouse.

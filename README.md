<h1 align="center">Flexoki-Rams</h1>

<p align="center">
  <strong>A calm, warm KDE Plasma 6 theme: Flexoki colors, Rams restraint, built on Breeze.</strong><br>
  Dark and light. Window decoration, application style, GTK, icons and cursor included.
</p>

<p align="center">
  <img alt="Plasma 6.8" src="https://img.shields.io/badge/Plasma-6.8-4385BE?style=flat-square&labelColor=1C1B1A">
  <img alt="Tested on Fedora 45" src="https://img.shields.io/badge/tested_on-Fedora_45-4385BE?style=flat-square&labelColor=1C1B1A">
  <img alt="License: LGPL-2.1-or-later" src="https://img.shields.io/badge/license-LGPL--2.1--or--later-879A39?style=flat-square&labelColor=1C1B1A">
  <img alt="Status: early" src="https://img.shields.io/badge/status-early-D0A215?style=flat-square&labelColor=1C1B1A">
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#what-you-get">What you get</a> ·
  <a href="#colors">Colors</a> ·
  <a href="#how-it-is-checked">How it is checked</a> ·
  <a href="#faq">FAQ</a> ·
  <a href="docs/">Docs</a>
</p>

<p align="center">
  <img src="assets/readme/hero.png" alt="The Plasma desktop with Flexoki-Rams, dark on the left half and light on the right: top bar, Dolphin, Konsole and the dock with the KDE app icons" width="100%">
</p>
<p align="center"><sub>One desktop, half dark and half light, joined from two captures of a headless Plasma session with everything installed by <code>install.sh</code>. The system tray was removed, since that session has no network or sound card. The whole pictures: <a href="src/plasma/look-and-feel/org.pvca.flexoki-rams-dark.desktop/contents/previews/fullscreenpreview.jpg">dark</a>, <a href="src/plasma/look-and-feel/org.pvca.flexoki-rams-light.desktop/contents/previews/fullscreenpreview.jpg">light</a>.</sub></p>

## Why

Most dark themes are a grey with a bright accent. [Flexoki](https://github.com/kepano/flexoki) is different: its colors come from printing inks and warm paper, so the greys lean yellow, the accents are muted, and long reading does not tire the eye. Flexoki-Rams brings that palette to the whole Plasma desktop and then applies [Dieter Rams's](https://www.vitsoe.com/us/about/good-design) rule of thumb: as little design as possible.

| Principle | What it became here |
|---|---|
| Good design is unobtrusive | Scroll bars are a 4 px flat handle that widens under the mouse, with no separator line. Dolphin's address bar has no box. |
| Good design is thorough, down to the last detail | Windows, panels and popups have 12 px corners; buttons and fields in KDE applications have 9 px, as in Darkly. |
| Good design is honest | Every color is a real Flexoki value, measured. Nothing here claims more than it was tested for. |
| Good design is as little design as possible | Depth comes from even steps of lightness, not shadows or gradients. |
| Good design is long-lasting | It stays close to Breeze's code, so a Plasma update asks for a rebuild and little else; a login warning tells you when. |

## What you get

| Part | What it is | Where |
|---|---|---|
| **Color schemes** | Flexoki Dark and Light, with every text color checked for contrast | `src/color-schemes/` |
| **Application style** | A fork of Breeze 6.8.2 (`FlexokiRams`) that draws like Darkly 0.6.3: 9 px controls, soft shadows, pill tabs and selections, thin flat scroll bars, borderless address bar | `src/breeze-modificado/` |
| **Window decoration** | 12 px corners, thin monochrome buttons, title on the left, a soft circle on hover (red for close) | `src/breeze-modificado/` |
| **Plasma Style** | Panels, popups and tooltips with 12 px frames; follows the active color scheme | `src/plasma/desktoptheme/` |
| **Global Themes** | `flexoki-rams-dark` and `flexoki-rams-light`: one click applies all of the above | `src/plasma/look-and-feel/` |
| **GTK** | GTK 4 (libadwaita) takes the active scheme's colors; GTK 3 follows through Breeze-GTK | `src/gtk/` |
| **Icons** | Symbolic icons from [Lucide](https://lucide.dev), recolored, plus Flexoki folders, file types in colored glass, and glass icons for the KDE apps in a light and a dark version; falls back to the icon theme you already use | `src/icons/` |
| **Cursor** | [WhiteSur](https://github.com/vinceliuice/WhiteSur-cursors), 24 px | `src/cursores/` |
| **Dock** | A floating dock that follows the color scheme, with a running-app dot and hover magnification, optional | `src/plasma/plasmoids/` |
| **Wallpapers** | Dark and light, generated from the palette alone, no photos; one you picked yourself stays | `src/fundos/` |
| **Konsole schemes** | Dark and light | `src/konsole/` |
| **Text editor themes** | Dark and light for KWrite and Kate, picked by the editors on their own | `src/editor/` |
| **Login screen** | An SDDM theme, optional and separate (needs `sudo`) | `src/sddm/` |

<p align="center">
  <img src="assets/readme/estados-dark.png" alt="Widgets in normal, hover, focus and disabled states: Flexoki-Rams on the left, Breeze on the right" width="100%">
</p>
<p align="center"><sub>Every widget in four states, Flexoki-Rams (left four columns) against Breeze (right four), drawn off-screen by <code>tests/estados-do-estilo.py</code>. The light version is <a href="assets/readme/estados-light.png">here</a>.</sub></p>

<p align="center">
  <img src="assets/readme/gtk-antes-depois.png" alt="A libadwaita window before (Adwaita grey) and after (Flexoki)" width="70%">
</p>
<p align="center"><sub>A GTK 4 window before and after. Pill and circular buttons keep their round shape; ordinary buttons take the 6 px corner.</sub></p>

## Install

**Supported versions.** KDE Plasma 6.8 on Wayland, checked mostly in headless sessions; parts of the theme are also in daily use on one desktop, the author's.

| Fedora | Plasma | Qt | KDE Frameworks | Checked |
|---|---|---|---|---|
| 45 | 6.8.4 | 6.12.1 | 6.33 | release 0.1.0 (2026-12-28) |
| 44 | 6.8.2 | | | during development, not again for 0.1.0 |

**Requirements.** The decoration and style are compiled from source, so you need the Breeze build dependencies once:

```bash
sudo dnf builddep plasma-breeze
```

(That pulls a few Qt 5 packages the fork does not use; the Qt 6 and KDE Frameworks 6 ones are what it needs.) The dock needs more build packages, listed in [its README](src/plasma/plasmoids/org.pvca.flexokidock/README.md); without them `install.sh` skips the dock and says so.

**Install for your user** (no `sudo`, everything goes under `~/.local` and `~/.config`):

```bash
git clone https://github.com/pv-ca/flexoki-rams.git
cd flexoki-rams
./install.sh
```

Log out and back in once so Qt and KWin can find the compiled plugins, then apply a variant:

```bash
plasma-apply-lookandfeel -a org.pvca.flexoki-rams-dark.desktop    # or ...-light.desktop
```

`install.sh` also points Quick Settings' dark-mode switch at the two variants.

The first time you apply the light variant, the minimize, maximize and close buttons of GTK apps may be white on white until you log out and back in (or apply the theme again): on that first apply KDE draws those pictures in the wrong color.

**Applying a Global Theme sets:** the color scheme, the Plasma Style, the `FlexokiRams` application style, the `FlexokiRams` window decoration, the `flexoki-rams` or `flexoki-rams-dark` icon theme (which inherits the one you use now) and the WhiteSur cursor. It does not change fonts, and it does not touch your panels unless you ask to reset the layout (`plasma-apply-lookandfeel --resetLayout`).

**Safety.** Before changing anything, `install.sh` copies `kdeglobals`, `kwinrc`, `kcminputrc`, `plasmarc`, the panel layout and the GTK `gtk.css` files to `~/tema-backup-<date>-<id>/`, and keeps a pointer to your first backup. It refuses to overwrite a development symlink. If the build fails, the Global Themes still install and keep Breeze's decoration and style.

**Uninstall:**

```bash
./uninstall.sh
```

It switches back to the matching Breeze parts first, restores your icon theme, removes only what `install.sh` installed (plus our one line in each `gtk.css`), and prints where your original settings are.

**Optional login screen** (system-wide, replaces Plasma Login with SDDM, takes effect at the next boot):

```bash
sudo scripts/instalar-tela-de-login.sh            # sudo scripts/instalar-tela-de-login.sh --remover goes back
```

More detail: [installation notes](docs/INSTALLATION.md).

## Colors

Both schemes use only Flexoki values. Dark is Flexoki Coeso with a few documented changes; light is built from the official light scale.

<p align="center">
  <img src="assets/readme/paleta-escura.png" alt="Flexoki-Rams Dark palette: window, button, text and accent colors with their hex values" width="86%"><br>
  <img src="assets/readme/paleta-clara.png" alt="Flexoki-Rams Light palette" width="86%">
</p>

| | Dark | Light |
|---|---|---|
| Body text on the window | 12.0 : 1 | 18.6 : 1 |
| Text on a selected row | 4.9 : 1 | 6.4 : 1 |
| Secondary text on the window | 5.2 : 1 | 5.0 : 1 |
| Focus ring on the window | 4.9 : 1 | 6.4 : 1 |

Every text color of every KDE color group is at least 4.5 : 1 (secondary text 3 : 1), checked by [`tests/verificar-contraste.py`](tests/verificar-contraste.py). For comparison, Breeze Dark and Breeze Light fail the same check 140 times.

## GTK

GTK apps get one CSS file, [`src/gtk/flexoki-rams.css`](src/gtk/flexoki-rams.css), imported from `~/.config/gtk-3.0/gtk.css` and `gtk-4.0/gtk.css` after the `colors.css` that KDE writes for the active scheme. It maps libadwaita's named colors to those, so GTK 4 apps follow Dark, Light and the switch between them. GTK 3's built-in Adwaita ignores named colors; GTK 3 follows through the Breeze GTK theme that KDE selects. If a KDE color change ever rewrites `gtk.css`, a login notification tells you to run `install.sh` again. Not covered: apps that paint with their own colors (Inkscape, GIMP), and Flatpak apps, which do not see the GTK files unless you allow it:

```bash
flatpak override --user --filesystem=xdg-config/gtk-3.0:ro --filesystem=xdg-config/gtk-4.0:ro
```

That lets every Flatpak app read your two GTK settings folders, not only the style: GTK also keeps the bookmarks of its file dialog there (folder names and server addresses). `flatpak override --user --reset` undoes it, along with any other global override you have added.

## How it is checked

Nothing here is trusted because it looks right. The checks run without a screen or a mouse, in headless sessions that never touch your real one:

| Check | Proves |
|---|---|
| `tests/verificar-contraste.py` | text contrast of both schemes |
| `tests/verificar-estilo.py` | Qt can create the `FlexokiRams` style (a bug once made every app fall back to Breeze) |
| `tests/estados-do-estilo.py` | hover, focus and disabled draw differently from normal wherever Breeze does (fields under the mouse are the exception, on purpose), and keyboard focus is easy to see where a line or a ring is its only sign |
| `tests/verificar-decoracao.sh` | the decoration loads in a headless KWin; a corrupt or missing plugin falls back to Breeze without crashing KWin |
| `tests/verificar-gtk.sh` | libadwaita takes the scheme's colors through our CSS and keeps round buttons round |
| `tests/verificar-tela.sh` | installs the theme, opens a headless Plasma desktop per variant and uses it: dock, menus, popups, windows, settings. Every accusation comes with a picture and a number |
| `tests/verificar-instalacao.sh` | install twice and uninstall in a throwaway `HOME`: files, backups, settings round trip, nothing left behind |
| `tests/verificar-aviso-de-versao.sh` | the login warning fires when Plasma, Qt, KDecoration or the GTK import changes |

Details in [`tests/README.md`](tests/README.md). Every change also goes through a review by a model from another family and a code review, and the findings are applied.

**Not verified yet,** and not claimed: a complete `install.sh` run on a daily desktop (it has run only in throwaway homes; on the author's desktop the parts were put in place one by one), hover and tooltip feel, login time against Breeze, X11, other distributions, and a plugin that loads but crashes after a Plasma ABI change.

**Weight against Breeze** (measured in isolated sessions on 2026-12-28): without the dock, the same memory and processor use. With it, about 10 MiB more in `plasmashell` (+5.7% on average, over this project's own +5% limit), nothing more at rest, and more processor while the pointer moves over the icons, with no frame over 16 ms.

**Known problems.** `tests/verificar-tela.sh` still accuses these:

- The highlight of an open clock stops exactly at the text: the clock widget has no margin of its own.
- In the calendar, days of other months have about 2:1 contrast: Plasma draws them at half opacity.
- The selected search result is a soft blue fill, about 1.8:1 against the popup, because Plasma's lists draw the highlight at 60%; today in the dark calendar is 2.95:1. The check asks for 3:1.

## Updating Plasma

The decoration and style are compiled against Plasma, Qt and KDecoration. When one of them updates, a notification at login says so; run `./install.sh` again, which rebuilds them. If you do not, nothing breaks: a plugin that no longer loads makes KWin use Breeze's decoration and Qt use the default style, which is what the headless test above checks. Details in [`src/breeze-modificado/README.md`](src/breeze-modificado/README.md).

## FAQ

**Will it rearrange my panels?** No. A plain apply keeps your layout. The top bar and floating dock layout is applied only if you reset the layout.

**Can I have the top bar another way?** Yes, from Plasma's own windows:

- **Floating:** right-click the bar, **Show Panel Configuration**, turn **Floating** on.
- **Two islands:** right-click the desktop, **Add Panel**, **Flexoki-Rams: two-island top bar**; then remove the old top bar.
- **A disc instead of the four squares:** right-click the launcher, **Configure**, choose the icon and search for `flexoki`.

**Does it need the dock?** No. The dock is optional; without it the theme still installs and the Global Themes use Breeze's icon task manager.

**Why a fork of Breeze and not a Kvantum theme?** Kvantum is a separate rendering engine with a look of its own. A fork keeps every control Breeze draws and changes only what the design asks for ([list of changes](src/breeze-modificado/README.md#visual-changes)). The cost is the rebuild after Plasma updates, covered above.

**Does it work with Qt 5 apps?** No. It is Qt 6 only.

**Can I use only the colors?** Yes: copy `src/color-schemes/FlexokiRamsDark.colors` to `~/.local/share/color-schemes/` and run `plasma-apply-colorscheme FlexokiRamsDark`.

**Are the status colors safe for color blindness?** Only partly. Red, yellow and green need the same lightness to pass contrast on both backgrounds, so hue alone separates them, and color blindness removes hue. That is true of every theme; applications need a second cue.

## Roadmap

After 0.1.0: an edition that installs without compiling, and a KDE Store listing.

## Contributing

Open an issue before a large change. Keep native behavior, accessibility and measured performance in view, and keep what you add testable without a mouse where possible (see how in [`tests/README.md`](tests/README.md)). Reused code and artwork must carry their origin and license.

## Credits

[Flexoki](https://github.com/kepano/flexoki) by Steph Ango (MIT) · [Breeze](https://invent.kde.org/plasma/breeze) by the KDE Community · [Darkly](https://github.com/Bali10050/Darkly) (GPL-2.0-or-later) for the drawing of the application style, and as the reference for the window buttons · [Lucide](https://lucide.dev) (ISC) · [WhiteSur cursors](https://github.com/vinceliuice/WhiteSur-cursors) by Vince Liuice (GPL-3.0) · [PlasmaDock](https://github.com/tylerwagler/PlasmaDock) by Tyler Wagler and Victor Calles (the dock) · [Klassy](https://github.com/paulmcauley/klassy) as a technical reference for extending Breeze · [Dieter Rams](https://www.vitsoe.com/us/about/good-design).

## License

The project follows the [KDE Licensing Policy](https://community.kde.org/Policies/Licensing_Policy) and the [REUSE](https://reuse.software) specification: code and artwork `LGPL-2.1-or-later`, documentation `CC-BY-SA-4.0`. Derived parts keep their upstream license: the application style and decoration `GPL-2.0-or-later` (Breeze), the dock `GPL-2.0-or-later`, the cursor `GPL-3.0-only`, the icons `ISC`, the palette `MIT`. The per-component record is [`docs/LICENSING.md`](docs/LICENSING.md); texts are in [`LICENSES/`](LICENSES).

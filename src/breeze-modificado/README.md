# Modified Breeze (decoration and application style)

Flexoki-Rams's own window decoration and application style, made from Breeze 6.8.2
(`breeze-6.8.2.tar.xz` from the Fedora 44 `plasma-breeze` source package). Only `kdecoration/`,
`kstyle/`, `libbreezecommon/` and `cmake/` are kept; colors, cursors, wallpapers and the Qt5 build are not.

It installs beside Breeze and never replaces it:

| Part | Breeze | Flexoki-Rams |
|---|---|---|
| Decoration plugin | `org.kde.breeze` | `org.pvca.flexokirams` |
| Decoration settings | `kcm_breezedecoration` | `kcm_flexokiramsdecoration` |
| Widget style key | `Breeze` | `FlexokiRams` (`flexokirams6.so`, `flexokirams.themerc`) |
| Style settings | `breezestyleconfig` | `flexokiramsstyleconfig` |
| Config file | `breezerc` | `flexokiramsrc` |
| D-Bus reparse signal | `/BreezeStyle`, `/BreezeDecoration` | `/FlexokiRamsStyle`, `/FlexokiRamsDecoration` |

The C++ namespace stays `Breeze` to keep the diff against upstream small. The `breeze-settings6`
app and translations are dropped.

## Visual changes

1. Window corners 12 px (`kdecoration/breeze.h`, `Frame_FrameRadius` 2.5 → 6 small-spacing units), matching panels and popups (DESIGN.md, Q11).
2. Close, minimize and maximize are thin monochrome glyphs (cross, rounded square, dash) at Darkly Rounded's size and weight; hover lays a soft circle under them, Flexoki red for close; inactive windows dim them (`kdecoration/breezebutton.cpp`, `isTrafficLight`). The title is left-aligned by default (`breezesettingsdata.kcfg`).
3. The application style draws like Darkly 0.6.3 (GPL-2.0-or-later, like Breeze), since 2026-12-27. The code is still Breeze's: Darkly's shapes, shadows, sizes and colors were moved into Breeze's own functions, mostly `kstyle/breezehelper.cpp`, `kstyle/breezestyle.cpp` and `kstyle/breezemetrics.h`. Radius 9 px, soft shadows instead of outlines, solid accent for what has the focus, pills for tabs, selections and menu rows, no lines between panels. `tests/comparar-estilos.py <prefix> <out-dir> [dark|light]` draws 136 widget states with both styles and measures the difference.
4. Dolphin's breadcrumb bar (`KUrlNavigator`) has no box, as in Darkly: `drawPanelLineEditPrimitive` and an early return in `drawFrameLineEditPrimitive` (`kstyle/breezestyle.cpp`). Its edit mode keeps the field.

5. Scroll bars as in Darkly: a flat pill, 4 px wide at rest and 8 px under the mouse, with no outline and no 1 px separator beside the bar (`Helper::renderScrollBarHandle`, `drawScrollBarComplexControl`). Handle colors come from `Helper::scrollBarHandleColor`: text color at 35% at rest, accent at 70% when the view has focus (the 0.7 factor now applies whatever the animation setting); they measure the same as Darkly's on the same palette.

Where the style leaves Darkly on purpose:

- Darkly loses the text of some buttons: a focused or pressed flat button, a focused flat tool button or combo box, the dots of a half-checked box, a tool button that borrows another widget's focus. It also leaves the menu half of a checked button unpainted. Here the text always has the color made for what is behind it (`BreezePrivate::hasVisualFocus`, `BreezePrivate::isToolButtonHighlighted`).
- Shortcuts in menus are easier to read (70% instead of 39%), and the tab strip of the light variant is neutral instead of yellow.
- Dials, checkable group boxes, read-only texts and check boxes or radio buttons without text get a ring with the keyboard focus, at 3:1 or more against the window (`BreezePrivate::isBareIndicator`, `BreezePrivate::isReadOnlyText`, `drawFocusFrame`); Darkly shows nothing there.
- Kept from Breeze: the mark on changed settings, the arrow on tool buttons that open a menu, mirrored details in right-to-left languages. Tooltips have a light edge in the dark variant.
- Not brought over: translucent bars and menus, the press ripple, and Darkly's extras for Dolphin (floating status bar) and Konsole.

Plugin key: `StylePlugin::create` (`kstyle/breezestyleplugin.cpp`) answers to `flexokirams`. It answered to `breeze` until 2026-11-14, so Qt got nothing for the style and every app fell back to Breeze; `tests/verificar-estilo.py <prefix>` now guards it.

## After a Plasma, Qt or KDecoration update

The two plugins are compiled against libraries whose ABI is not promised across updates: the decoration links `libkdecorations3private.so.2` and `Qt6WaylandClient`, the style links KF6 and Qt6. Colors, icons, cursors, the Plasma Style and the dock's QML are data and need nothing.

- At login, `scripts/verificar-dock-no-login.sh` compares the versions of Plasma, `qt6-qtbase` and `kdecoration` (`scripts/versao-das-dependencias.sh`) with those recorded when `install.sh` built the plugins, and shows a notification when any differs. Test: `tests/verificar-aviso-de-versao.sh`.
- Rebuild with `./install.sh` from the repository, then log in again. `scripts/compilar-breeze.sh` alone would leave the recorded versions stale and the warning would repeat at every login.
- If a plugin is not rebuilt and no longer loads, nothing breaks: in a headless KWin, a corrupt or a missing decoration plugin leaves KWin running with Breeze's decoration, (`tests/verificar-decoracao.sh <prefix>`); when Qt could not create the style, as with the old wrong plugin key, apps fell back to Breeze. Not tested: a plugin that loads and then crashes on a changed ABI.

Build: `scripts/compilar-breeze.sh <install prefix>`. Upgrading Breeze: diff this folder against the new upstream tarball and reapply the list above.

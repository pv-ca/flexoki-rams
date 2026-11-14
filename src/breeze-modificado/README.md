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
3. Controls 6 px (`kstyle/breezemetrics.h`, `Frame_FrameRadius` 5 → 6).
4. Dolphin's breadcrumb bar (`KUrlNavigator`) has no box, as in Darkly: `drawPanelLineEditPrimitive` and an early return in `drawFrameLineEditPrimitive` (`kstyle/breezestyle.cpp`). Its edit mode keeps the field.

5. Scroll bars as in Darkly: a 4 px flat pill (`ScrollBar_SliderWidth` 8 → 4 in `kstyle/breezemetrics.h`; `Helper::renderScrollBarHandle` in `kstyle/breezehelper.cpp` fills it with the handle color, no outline) and no 1 px separator beside the bar (`drawScrollBarComplexControl` in `kstyle/breezestyle.cpp`). Handle colors come from `Helper::scrollBarHandleColor`: text color at 35% at rest, accent at 70% when the view has focus (the 0.7 factor now applies whatever the animation setting); they measure the same as Darkly's on the same palette.

Plugin key: `StylePlugin::create` (`kstyle/breezestyleplugin.cpp`) answers to `flexokirams`. It answered to `breeze` until 2026-11-14, so Qt got nothing for the style and every app fell back to Breeze; `tests/verificar-estilo.py <prefix>` now guards it.

Build: `scripts/compilar-breeze.sh <install prefix>`. Upgrading Breeze: diff this folder against the new upstream tarball and reapply the list above.

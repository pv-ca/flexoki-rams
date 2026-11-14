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

Build: `scripts/compilar-breeze.sh <install prefix>`. Upgrading Breeze: diff this folder against the new upstream tarball and reapply the list above.

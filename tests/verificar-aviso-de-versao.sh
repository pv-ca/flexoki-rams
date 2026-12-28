#!/bin/sh
# shellcheck disable=SC2016 # the stubs expand their variables when they run, not when they are written
# The login check must stay silent while Plasma, Qt and KDecoration are as built, and warn when any one of them changes.
# Uses stub plasmashell, rpm and notify-send in a temporary folder: nothing touches the real session.
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/bin" "$tmp/data" "$tmp/data/flexoki-rams" "$tmp/xdg"
# XDG_CONFIG_DIRS empty: inside a live Plasma session kreadconfig6 would read the real kdedefaults too.
export XDG_DATA_HOME="$tmp/data" XDG_CONFIG_HOME="$tmp/config" XDG_CONFIG_DIRS="$tmp/xdg" PATH="$tmp/bin:$PATH"

printf '#!/bin/sh\necho "plasmashell $PLASMA"\n' > "$tmp/bin/plasmashell"
printf '#!/bin/sh\necho "qt6-qtbase $QT"\necho "kdecoration $KDECO"\n' > "$tmp/bin/rpm"
printf '#!/bin/sh\necho "$2" >> "%s/avisos"\n' "$tmp" > "$tmp/bin/notify-send"
chmod +x "$tmp/bin/"*

cp "$repo/scripts/versao-das-dependencias.sh" "$tmp/data/flexoki-rams/"
export PLASMA=6.8.2 QT=6.11.2 KDECO=6.8.2
"$tmp/data/flexoki-rams/versao-das-dependencias.sh" > "$tmp/data/flexoki-rams/breeze-versoes"

avisos() { [ -f "$tmp/avisos" ] && wc -l < "$tmp/avisos" || echo 0; }
sh "$repo/scripts/verificar-dock-no-login.sh"
[ "$(avisos)" = 0 ] || { echo "FAIL: warned although nothing changed"; exit 1; }

for var in PLASMA QT KDECO; do
    rm -f "$tmp/avisos"
    old=$(printenv "$var")
    export "$var=9.9.9"
    sh "$repo/scripts/verificar-dock-no-login.sh"
    [ "$(avisos)" = 1 ] || { echo "FAIL: no warning when $var changed"; exit 1; }
    export "$var=$old"
done
# An install made before Qt and KDecoration were recorded only has the Plasma stamp: it must still warn.
rm -f "$tmp/avisos" "$tmp/data/flexoki-rams/breeze-versoes"
plasmashell --version > "$tmp/data/flexoki-rams/breeze-plasma-version"
sh "$repo/scripts/verificar-dock-no-login.sh"
[ "$(avisos)" = 0 ] || { echo "FAIL: old stamp warned although nothing changed"; exit 1; }
PLASMA=9.9.9 sh "$repo/scripts/verificar-dock-no-login.sh"
[ "$(avisos)" = 1 ] || { echo "FAIL: old stamp: no warning when Plasma changed"; exit 1; }
# kde-gtk-config rewrote gtk.css and dropped our import: warn; with the import in place, stay silent.
rm -f "$tmp/avisos"
mkdir -p "$tmp/config/gtk-4.0"
touch "$tmp/config/gtk-4.0/flexoki-rams.css"
printf "@import 'colors.css';\n@import 'flexoki-rams.css';\n" > "$tmp/config/gtk-4.0/gtk.css"
sh "$repo/scripts/verificar-dock-no-login.sh"
[ "$(avisos)" = 0 ] || { echo "FAIL: warned about GTK although the import is there"; exit 1; }
printf "@import 'colors.css';" > "$tmp/config/gtk-4.0/gtk.css"
sh "$repo/scripts/verificar-dock-no-login.sh"
[ "$(avisos)" = 1 ] || { echo "FAIL: no warning when the GTK import is gone"; exit 1; }
# A Flexoki-Rams Global Theme applied before the first login leaves no widgetStyle: warn; once it is there, stay silent.
rm -f "$tmp/avisos"
printf "@import 'colors.css';\n@import 'flexoki-rams.css';\n" > "$tmp/config/gtk-4.0/gtk.css"
mkdir -p "$tmp/config/kdedefaults"
printf '[KDE]\nLookAndFeelPackage=org.pvca.flexoki-rams-dark.desktop\n' > "$tmp/config/kdeglobals"
printf '[General]\nColorScheme=FlexokiRamsDark\n' > "$tmp/config/kdedefaults/kdeglobals"
sh "$repo/scripts/verificar-dock-no-login.sh"
[ "$(avisos)" = 0 ] || { echo "FAIL: style warning without the build stamp"; exit 1; }
"$tmp/data/flexoki-rams/versao-das-dependencias.sh" > "$tmp/data/flexoki-rams/breeze-versoes"
sh "$repo/scripts/verificar-dock-no-login.sh"
[ "$(avisos)" = 1 ] || { echo "FAIL: no warning when widgetStyle is missing"; exit 1; }
printf '[General]\nColorScheme=FlexokiRamsDark\n\n[KDE]\nwidgetStyle=FlexokiRams\n' > "$tmp/config/kdedefaults/kdeglobals"
rm -f "$tmp/avisos"
sh "$repo/scripts/verificar-dock-no-login.sh"
[ "$(avisos)" = 0 ] || { echo "FAIL: warned although widgetStyle is FlexokiRams"; exit 1; }
# The style set in the user's own kdeglobals counts too, and another Global Theme is none of our business.
printf '[General]\nColorScheme=FlexokiRamsDark\n' > "$tmp/config/kdedefaults/kdeglobals"
printf '[KDE]\nLookAndFeelPackage=org.pvca.flexoki-rams-dark.desktop\nwidgetStyle=FlexokiRams\n' > "$tmp/config/kdeglobals"
sh "$repo/scripts/verificar-dock-no-login.sh"
[ "$(avisos)" = 0 ] || { echo "FAIL: warned although kdeglobals has widgetStyle=FlexokiRams"; exit 1; }
printf '[KDE]\nLookAndFeelPackage=org.kde.breezedark.desktop\n' > "$tmp/config/kdeglobals"
sh "$repo/scripts/verificar-dock-no-login.sh"
[ "$(avisos)" = 0 ] || { echo "FAIL: warned about another Global Theme"; exit 1; }
echo "ok: silent when unchanged; one warning each for Plasma, Qt, KDecoration, a lost GTK import and a missing widgetStyle"

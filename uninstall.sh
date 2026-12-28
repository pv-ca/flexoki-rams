#!/usr/bin/env bash
# Remove what install.sh installed for the current user.
# Switches back to Breeze first when any Flexoki-Rams part is active.
set -euo pipefail

data=${XDG_DATA_HOME:-$HOME/.local/share}

# Without a Plasma session (TTY, SSH) plasma-apply-* aborts; removal still goes ahead
# and Plasma falls back to Breeze for the missing parts at next login.
apply() {
    "$@" || echo "warning: '$*' failed (no Plasma session?); continuing" >&2
}

case $(kreadconfig6 --file kdeglobals --group KDE --key LookAndFeelPackage) in
    org.pvca.flexoki-rams-dark.desktop) apply plasma-apply-lookandfeel -a org.kde.breezedark.desktop ;;
    org.pvca.flexoki-rams-light.desktop) apply plasma-apply-lookandfeel -a org.kde.breeze.desktop ;;
esac
# The style or a scheme can also be applied on its own, outside the Global Theme.
if [ "$(kreadconfig6 --file plasmarc --group Theme --key name)" = flexoki-rams ]; then
    apply plasma-apply-desktoptheme default
fi
case $(kreadconfig6 --file kdeglobals --group General --key ColorScheme) in
    FlexokiRamsDark) apply plasma-apply-colorscheme BreezeDark ;;
    FlexokiRamsLight) apply plasma-apply-colorscheme BreezeLight ;;
esac
# The decoration and widget style can also be picked on their own in System Settings.
if [ "$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key library)" = org.pvca.flexokirams ]; then
    kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library org.kde.breeze
    kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme Breeze
    apply gdbus call --session -d org.kde.KWin -o /KWin -m org.kde.KWin.reconfigure >/dev/null
fi
if [ "$(kreadconfig6 --file kdeglobals --group KDE --key widgetStyle)" = FlexokiRams ]; then
    kwriteconfig6 --file kdeglobals --group KDE --key widgetStyle Breeze
fi

# Give back the icon theme the user had before Flexoki-Rams's icons.
if [[ "$(kreadconfig6 --file kdeglobals --group Icons --key Theme)" = flexoki-rams?(-dark) ]]; then
    before=$(kreadconfig6 --file kdeglobals --group Icons --key FlexokiRamsInherits)
    kwriteconfig6 --file kdeglobals --group Icons --key Theme "${before:-breeze}"
fi
kwriteconfig6 --file kdeglobals --group Icons --key FlexokiRamsInherits --delete
if [ "$(kreadconfig6 --file kcminputrc --group Mouse --key cursorTheme)" = WhiteSur-cursors ] && [ -f "$data/icons/WhiteSur-cursors/.flexoki-rams" ]; then
    kwriteconfig6 --file kcminputrc --group Mouse --key cursorTheme breeze_cursors
fi
if [ ! -L "$data/icons/WhiteSur-cursors" ] && [ -f "$data/icons/WhiteSur-cursors/.flexoki-rams" ]; then
    rm -r -- "$data/icons/WhiteSur-cursors"
    echo "removed $data/icons/WhiteSur-cursors"
fi
for icons in "$data/icons/flexoki-rams" "$data/icons/flexoki-rams-dark"; do
    if [ -d "$icons" ] && [ ! -L "$icons" ]; then
        rm -r -- "$icons"
        echo "removed $icons"
    fi
done

wallpaper=$data/wallpapers/FlexokiRams
if [ -d "$wallpaper" ] && [ ! -L "$wallpaper" ]; then
    rm -r -- "$wallpaper"
    echo "removed $wallpaper"
fi

# Give the light/dark switch back to Breeze, unless the user has since picked another pair.
for key in DefaultLightLookAndFeel DefaultDarkLookAndFeel; do
    case $(kreadconfig6 --file kdeglobals --group KDE --key "$key") in
        org.pvca.flexoki-rams-*) kwriteconfig6 --file kdeglobals --group KDE --key "$key" --delete ;;
    esac
done

# A panel holding the dock would show a broken widget once the dock is gone: swap in
# Breeze's icon task manager at Breeze's panel height. shortcut: it lands at the panel's end and
# pinned launchers are lost; fine for the shipped layout, where the dock is alone in its panel.
apply gdbus call --session -d org.kde.plasmashell -o /PlasmaShell -m org.kde.PlasmaShell.evaluateScript \
    "panels().forEach(function (p) { p.widgets('org.pvca.flexokidock').forEach(function (w) {
        w.remove(); p.addWidget('org.kde.plasma.icontasks'); p.height = 2 * Math.ceil(gridUnit * 2.5 / 2) })
        p.widgets('org.pvca.flexokiappname').forEach(function (w) { w.remove() }) })" >/dev/null

remove_package() { # type, id, installed dir
    if [ -L "$3" ]; then
        echo "skipped $3 (development link, not installed by install.sh)"
    elif [ -d "$3" ]; then
        kpackagetool6 -t "$1" -r "$2"
    fi
}

for id in org.pvca.flexoki-rams-dark.desktop org.pvca.flexoki-rams-light.desktop; do
    remove_package Plasma/LookAndFeel "$id" "$data/plasma/look-and-feel/$id"
done
remove_package Plasma/Theme flexoki-rams "$data/plasma/desktoptheme/flexoki-rams"
remove_package Plasma/Applet org.pvca.flexokidock "$data/plasma/plasmoids/org.pvca.flexokidock"
remove_package Plasma/Applet org.pvca.flexokiappname "$data/plasma/plasmoids/org.pvca.flexokiappname"
remove_package Plasma/LayoutTemplate org.pvca.flexokirams.islands "$data/plasma/layout-templates/org.pvca.flexokirams.islands"
# Decoration and style files, as CMake listed them when installing.
manifest=$data/flexoki-rams/breeze-manifest.txt
if [ -f "$manifest" ]; then
    while IFS= read -r f || [ -n "$f" ]; do # the manifest has no final newline
        case $f in "$HOME"/*) if [ -f "$f" ]; then rm -- "$f"; echo "removed $f"; fi ;; esac
    done < "$manifest"
fi
config=${XDG_CONFIG_HOME:-$HOME/.config}
if [ -f "$data/flexoki-rams/backup-original" ]; then
    echo "your settings from before the first install.sh are in $(cat "$data/flexoki-rams/backup-original") (copy files back into $config to restore)"
    rm -- "$data/flexoki-rams/backup-original"
fi
for v in 3 4; do # our import line and file; kde-gtk-config's own lines stay
    if [ -f "$config/gtk-$v.0/gtk.css" ]; then
        sed -i --follow-symlinks "/^@import 'flexoki-rams.css';\$/d" "$config/gtk-$v.0/gtk.css"
    fi
    if [ -f "$config/gtk-$v.0/flexoki-rams.css" ]; then
        rm -- "$config/gtk-$v.0/flexoki-rams.css"
        echo "removed $config/gtk-$v.0/flexoki-rams.css"
    fi
done
for f in "$config/autostart/flexoki-rams-dock-check.desktop" "$config/plasma-workspace/env/flexoki-rams.sh" \
    "$data/flexoki-rams/verificar-dock.sh" "$manifest" "$data/flexoki-rams/breeze-versoes" \
    "$data/flexoki-rams/versao-das-dependencias.sh" "$data/flexoki-rams/breeze-plasma-version"; do
    if [ -f "$f" ]; then
        rm -- "$f"
        echo "removed $f"
    fi
done
rmdir --ignore-fail-on-non-empty "$data/flexoki-rams" 2>/dev/null || true

for f in "$data"/color-schemes/FlexokiRams{Dark,Light}.colors "$data"/konsole/FlexokiRams{Dark,Light}.colorscheme \
    "$data"/org.kde.syntax-highlighting/themes/FlexokiRams{Dark,Light}.theme; do
    if [ -L "$f" ]; then
        echo "skipped $f (development link, not installed by install.sh)"
    elif [ -f "$f" ]; then
        rm -- "$f"
        echo "removed $f"
    fi
done

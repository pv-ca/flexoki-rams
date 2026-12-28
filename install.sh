#!/usr/bin/env bash
# Install Flexoki-Rams for the current user only (~/.local, no sudo).
# Copies packages with kpackagetool6; run again to upgrade.
#   ./install.sh                       everything
#   ./install.sh --sem-icones-de-apps  leave application icons (Dolphin, Konsole...), folders, file types, settings, devices and emblems to the icon theme you already use
set -euo pipefail

repo=$(cd "$(dirname "$0")" && pwd)
data=${XDG_DATA_HOME:-$HOME/.local/share}

app_icons=true
for arg in "$@"; do
    case $arg in
        --sem-icones-de-apps) app_icons=false ;;
        *) echo "usage: $0 [--sem-icones-de-apps]" >&2; exit 2 ;;
    esac
done

refuse_symlink() {
    if [ -L "$1" ]; then
        echo "error: $1 is a symlink (development link); remove it first" >&2
        exit 1
    fi
}

refuse_unregistered() { # installed dir
    refuse_symlink "$1"
    # kpackagetool6 -u fails on a copy whose metadata lacks KPackageStructure (pre-installer copies).
    if [ -d "$1" ] && ! grep -q '"KPackageStructure"' "$1/metadata.json" 2>/dev/null; then
        echo "error: $1 is an old copy kpackagetool6 cannot upgrade; move it to the trash and run again:" >&2
        echo "  gio trash '$1'" >&2
        exit 1
    fi
}

install_package() { # type, source dir, installed dir
    if [ -d "$3" ]; then
        kpackagetool6 -t "$1" -u "$2"
    else
        kpackagetool6 -t "$1" -i "$2"
    fi
}

# Check every target before installing anything, so a refusal leaves no partial install.
for scheme in "$repo"/src/color-schemes/FlexokiRams*.colors; do
    refuse_symlink "$data/color-schemes/$(basename "$scheme")"
done
for scheme in "$repo"/src/konsole/FlexokiRams*.colorscheme; do
    refuse_symlink "$data/konsole/$(basename "$scheme")"
done
for theme in "$repo"/src/editor/FlexokiRams*.theme; do
    refuse_symlink "$data/org.kde.syntax-highlighting/themes/$(basename "$theme")"
done
refuse_symlink "$data/wallpapers/FlexokiRams"
refuse_unregistered "$data/plasma/desktoptheme/flexoki-rams"
for pkg in "$repo"/src/plasma/look-and-feel/org.pvca.flexoki-rams-*.desktop; do
    refuse_unregistered "$data/plasma/look-and-feel/$(basename "$pkg")"
done
refuse_unregistered "$data/plasma/plasmoids/org.pvca.flexokidock"
refuse_unregistered "$data/plasma/plasmoids/org.pvca.flexokiappname"
refuse_unregistered "$data/plasma/layout-templates/org.pvca.flexokirams.islands"

# Keep the settings this installer, and the Global Themes applied afterwards, rewrite. Only after the checks
# above, so a refusal leaves nothing behind. Restore by copying the files back into ~/.config.
config=${XDG_CONFIG_HOME:-$HOME/.config}
backup=$(mktemp -d "$HOME/tema-backup-$(date +%Y%m%d-%H%M%S)-XXXX") # a second run in the same second gets its own folder
mkdir -p "$data/flexoki-rams"
for f in kdeglobals kwinrc kcminputrc plasmarc plasma-org.kde.plasma.desktop-appletsrc; do
    [ -f "$config/$f" ] && cp -p "$config/$f" "$backup/"
done
for v in 3 4; do # GTK settings: only gtk.css is rewritten (one import line is added)
    if [ -f "$config/gtk-$v.0/gtk.css" ]; then
        mkdir -p "$backup/gtk-$v.0"
        cp -p "$config/gtk-$v.0/gtk.css" "$backup/gtk-$v.0/"
    fi
done
# A run that finds the settings as the previous run left them would only add another identical folder: reuse that one.
prev=
for p in "$HOME"/tema-backup-*/; do [ "${p%/}" = "$backup" ] || prev=${p%/}; done
if [ -d "$prev" ] && diff -rq "$prev" "$backup" > /dev/null; then
    rm -r -- "$backup"
    backup=$prev
fi
# The pointer keeps the FIRST backup (later runs back up settings this installer already changed), unless the user
# deleted that folder: then the newest one is the best that is left.
[ -d "$(cat "$data/flexoki-rams/backup-original" 2>/dev/null)" ] || echo "$backup" > "$data/flexoki-rams/backup-original"
echo "backed up your current settings to $backup (your original ones: $(cat "$data/flexoki-rams/backup-original"))"

mkdir -p "$repo/build"
# Build dependencies on Fedora (names from `rpm -qf` of each find_package in the two CMakeLists.txt); say what is missing
# before cmake fails with a message that does not. Other distributions: docs/INSTALLATION.md names the CMake packages.
deps="cmake gcc-c++ make extra-cmake-modules kdecoration-devel kf6-frameworkintegration-devel kf6-kcoreaddons-devel
kf6-kcolorscheme-devel kf6-kconfig-devel kf6-kguiaddons-devel kf6-ki18n-devel kf6-kiconthemes-devel
kf6-kwindowsystem-devel kf6-kcmutils-devel kf6-kglobalaccel-devel kf6-kio-devel kf6-knotifications-devel
kf6-kservice-devel kf6-kxmlgui-devel kf6-kitemmodels-devel qt6-qtbase-devel qt6-qtsvg-devel qt6-qtdeclarative-devel
plasma-activities-devel plasma-activities-stats-devel libksysguard-devel plasma-workspace-devel"
if command -v rpm > /dev/null; then
    # shellcheck disable=SC2086 # the list is words on purpose
    missing=$(for p in $deps; do rpm -q --quiet "$p" || echo "$p"; done | tr '\n' ' ')
    [ -z "$missing" ] || echo "warning: build packages missing, so the decoration, style and dock backend may not build: sudo dnf install $missing" >&2
fi
# Window decoration and application style (modified Breeze), built for this user into ~/.local.
# KWin and apps find plugins there only through QT_PLUGIN_PATH, set from the next login.
prefix=$HOME/.local
have_breeze=false
if "$repo/scripts/compilar-breeze.sh" "$prefix"; then
    have_breeze=true
    install -Dm644 "$repo/build/breeze/install_manifest.txt" "$data/flexoki-rams/breeze-manifest.txt"
    install -Dm755 "$repo/scripts/versao-das-dependencias.sh" "$data/flexoki-rams/versao-das-dependencias.sh"
    "$data/flexoki-rams/versao-das-dependencias.sh" > "$data/flexoki-rams/breeze-versoes"
    rm -f -- "$data/flexoki-rams/breeze-plasma-version" # replaced by breeze-versoes
    install -Dm644 /dev/stdin "${XDG_CONFIG_HOME:-$HOME/.config}/plasma-workspace/env/flexoki-rams.sh" <<EOF
# Installed by Flexoki-Rams install.sh: lets KWin and apps find its decoration and style.
export QT_PLUGIN_PATH="$prefix/lib64/plugins\${QT_PLUGIN_PATH:+:\$QT_PLUGIN_PATH}"
EOF
    echo "installed the window decoration and application style (active after logging in again)"
else
    echo "warning: window decoration and application style skipped: building them failed (see src/breeze-modificado/README.md); the Global Themes keep Breeze's" >&2
fi

install_package Plasma/Theme "$repo/src/plasma/desktoptheme/flexoki-rams" \
    "$data/plasma/desktoptheme/flexoki-rams"

# Without the built decoration and style, or without our application icons, the Global Themes must not select them.
for pkg in "$repo"/src/plasma/look-and-feel/org.pvca.flexoki-rams-*.desktop; do
    src=$pkg
    if ! $have_breeze || ! $app_icons; then
        src=$repo/build/$(basename "$pkg")
        rm -rf "${src:?}"
        cp -r "$pkg" "$src"
    fi
    $app_icons || sed -i 's/^Theme=flexoki-rams-dark$/Theme=flexoki-rams/' "$src/contents/defaults"
    if ! $have_breeze; then
        sed -i 's/^widgetStyle=FlexokiRams$/widgetStyle=Breeze/; s/^library=org.pvca.flexokirams$/library=org.kde.breeze/; s/^theme=FlexokiRams$/theme=Breeze/' "$src/contents/defaults"
    fi
    install_package Plasma/LookAndFeel "$src" "$data/plasma/look-and-feel/$(basename "$pkg")"
done

for scheme in "$repo"/src/color-schemes/FlexokiRams*.colors; do
    install -Dm644 "$scheme" "$data/color-schemes/$(basename "$scheme")"
    echo "installed $data/color-schemes/$(basename "$scheme")"
done
# Symbolic icons (Lucide, adapted to Flexoki). The theme falls back to the icon theme the user had, so their app
# icons stay; Breeze covers the rest.
icons=$data/icons/flexoki-rams
current=$(kreadconfig6 --file kdeglobals --group Icons --key Theme)
case $current in "" | flexoki-rams | flexoki-rams-dark) current=$(kreadconfig6 --file kdeglobals --group Icons --key FlexokiRamsInherits) ;; esac
rm -rf "${icons:?}" "${icons:?}-dark"
mkdir -p "$data/icons"
cp -r "$repo/src/icons/flexoki-rams" "$icons"
sed -i "s/^Inherits=breeze,hicolor$/Inherits=${current:+$current,}breeze,hicolor/" "$icons/index.theme"
# KIconLoader answers a name the theme lacks with its prefix, so our folder and preferences-system would replace
# folder-new, folder-git or preferences-system-network. Link the drawings that answer today, size by size, from the
# user's theme, the themes it inherits and Breeze, in KIconLoader's order.
# shortcut: a name that a later icon update adds shows our prefix until install.sh runs again.
declare -A shipped neighbour_of visited
keep_neighbours() {
    local theme=$1 index="" base dir section keys file name parent
    local -A links
    [ -z "${visited[$theme]:-}" ] || return 0
    visited[$theme]=1
    for base in /usr/share/icons "$data/icons"; do
        [ ! -f "$base/$theme/index.theme" ] || index=$base/$theme/index.theme
    done
    [ -n "$index" ] || return 0
    while read -r dir; do
        section=neighbours/$theme/$dir
        keys=$(awk -v section="[$dir]" '/^\[/ { on = $0 == section; next } on && /=/' "$index")
        case $keys in *Context=Legacy* | *Context=UI*) continue ;; esac # KIconLoader skips these
        links=()
        while read -r file; do
            name=${file##*/} name=${name%.*}
            [ -z "${shipped[$name]:-}" ] && [ "${neighbour_of[$name]:-$theme}" = "$theme" ] || continue
            neighbour_of[$name]=$theme
            links[${file##*/}]=$file
        done < <(find -L "/usr/share/icons/$theme/$dir" "$data/icons/$theme/$dir" -maxdepth 1 -type f \
            -regextype posix-extended -regex ".*/($own)-[^/]*\.(svg|png)" 2> /dev/null)
        [ "${#links[@]}" -gt 0 ] || continue
        mkdir -p "$icons/$section"
        ln -s "${links[@]}" "$icons/$section/"
        sed -i "s|^Directories=.*|&,$section|" "$icons/index.theme"
        printf '\n[%s]\n%s\n' "$section" "$keys" >> "$icons/index.theme"
    done < <(sed -n 's/^Directories=//p' "$index" | tr ',' '\n' | grep .)
    while read -r parent; do
        [ "$parent" = hicolor ] || keep_neighbours "$parent" # KIconLoader asks hicolor last
    done < <(sed -n 's/^Inherits=//p' "$index" | tr ',' '\n' | grep .)
}
if $app_icons; then
    for file in "$icons"/*/*/*.*; do name=${file##*/}; shipped[${name%.*}]=1; done
    own=$(for file in "$icons"/{apps,places-color,mimetypes-color,preferences-color,devices-color,emblems}/*/*.*; do name=${file##*/}; echo "${name%.*}"; done | sort -u | sed 's/[.+]/\\&/g' | paste -sd '|')
    [ -z "$current" ] || keep_neighbours "$current"
    keep_neighbours breeze
    # The dark desktop's icon theme: only the application icons that change, over the one above.
    cp -r "$repo/src/icons/flexoki-rams-dark" "$icons-dark"
    icons=$icons-dark shipped=() neighbour_of=() visited=()
    for file in "$icons"/apps/*/*.png; do name=${file##*/}; shipped[${name%.png}]=1; done
    own=$(IFS='|'; echo "${!shipped[*]}")
    keep_neighbours flexoki-rams
    icons=${icons%-dark}
else
    # A desktop on the dark icon theme, removed above, moves to the one that stays.
    [ "$(kreadconfig6 --file kdeglobals --group Icons --key Theme)" != flexoki-rams-dark ] || kwriteconfig6 --file kdeglobals --group Icons --key Theme flexoki-rams
    # Drop the app tiles, the folders, the file sheets and the glass plates, with their index.theme entries: the Inherits line above then serves these
    # names from the user's theme. The folder line twins are not app icons: keep them under places (symbols stay ours).
    mv "$icons"/apps-symbolic/scalable/folder-*-symbolic.svg "$icons"/apps-symbolic/scalable/{inode-directory,network-workgroup}-symbolic.svg "$icons/places/scalable/"
    glass='apps-symbolic|places-color|places-small|mimetypes-color|mimetypes-small|preferences-color|preferences-small|devices-color|devices-small|emblems'
    rm -rf "${icons:?}/apps"
    for dir in ${glass//|/ }; do rm -rf "${icons:?}/$dir"; done
    sed -i -E "s#,($glass)/scalable##g; s#,apps/[0-9]*##g; /^\[($glass)\/scalable\]/,/^\$/d; /^\[apps\/[0-9]*\]/,/^\$/d" "$icons/index.theme"
fi
[ -n "$current" ] && kwriteconfig6 --file kdeglobals --group Icons --key FlexokiRamsInherits "$current"
echo "installed $icons (over ${current:-breeze})"

# Cursor: WhiteSur, as on Paulo's desktop. A copy installed by someone else is left alone.
cursor=$data/icons/WhiteSur-cursors
if { [ ! -e "$cursor" ] && [ ! -L "$cursor" ]; } || { [ ! -L "$cursor" ] && [ -f "$cursor/.flexoki-rams" ]; }; then
    rm -rf "${cursor:?}"
    cp -a "$repo/src/cursores/WhiteSur-cursors" "$cursor"
    touch "$cursor/.flexoki-rams"
    echo "installed $cursor"
fi

# Konsole color schemes, picked per profile in Konsole (Edit Profile > Appearance).
for scheme in "$repo"/src/konsole/FlexokiRams*.colorscheme; do
    install -Dm644 "$scheme" "$data/konsole/$(basename "$scheme")"
    echo "installed $data/konsole/$(basename "$scheme")"
done

# Text editor themes (KWrite, Kate): the editors pick the one whose background is the color scheme's, on their own.
for theme in "$repo"/src/editor/FlexokiRams*.theme; do
    install -Dm644 "$theme" "$data/org.kde.syntax-highlighting/themes/$(basename "$theme")"
    echo "installed $data/org.kde.syntax-highlighting/themes/$(basename "$theme")"
done

# Wallpaper: one package with both pictures; Plasma shows images_dark/ while the color scheme is dark.
wallpaper=$data/wallpapers/FlexokiRams
install -Dm644 "$repo/src/fundos/metadata.json" "$wallpaper/metadata.json"
install -Dm644 "$repo/src/fundos/flexoki-rams-claro.jpg" "$wallpaper/contents/images/2560x1440.jpg"
install -Dm644 "$repo/src/fundos/flexoki-rams-escuro.jpg" "$wallpaper/contents/images_dark/2560x1440.jpg"
echo "installed $wallpaper"

# GTK: libadwaita (GTK 4) apps take their colors from the active KDE color scheme and the shape from this file.
# kde-gtk-config owns gtk.css (it writes the colors.css import); we only add our import after it, once.
# shortcut: if a later KDE color change rewrites gtk.css without our line, run install.sh again.
for v in 3 4; do
    gtk=$config/gtk-$v.0
    mkdir -p "$gtk"
    install -m644 "$repo/src/gtk/flexoki-rams.css" "$gtk/flexoki-rams.css"
    [ $v = 4 ] || cat "$repo/src/gtk/flexoki-rams-gtk3.css" >> "$gtk/flexoki-rams.css"
    [ -f "$gtk/gtk.css" ] || echo "@import 'colors.css';" > "$gtk/gtk.css"
    if ! grep -qxF "@import 'flexoki-rams.css';" "$gtk/gtk.css"; then
        [ -z "$(tail -c1 "$gtk/gtk.css")" ] || echo >> "$gtk/gtk.css" # kde-gtk-config writes no final newline
        echo "@import 'flexoki-rams.css';" >> "$gtk/gtk.css"
    fi
done
echo "installed the GTK 3 and GTK 4 style in $config/gtk-{3,4}.0"

# The top bar's app name, and the two-island bar offered under "Add Panel".
install_package Plasma/Applet "$repo/src/plasma/plasmoids/org.pvca.flexokiappname" "$data/plasma/plasmoids/org.pvca.flexokiappname"
install_package Plasma/LayoutTemplate "$repo/src/plasma/layout-templates/org.pvca.flexokirams.islands" "$data/plasma/layout-templates/org.pvca.flexokirams.islands"

# The dock needs its compiled backend; without build tools the theme still installs.
stage=$repo/build/dock-package
rm -rf "${stage:?}"
mkdir -p "$repo/build"
cp -r "$repo/src/plasma/plasmoids/org.pvca.flexokidock" "$stage"
rm -rf "${stage:?}/native" "${stage:?}/po"
for po in "$repo"/src/plasma/plasmoids/org.pvca.flexokidock/po/*.po; do
    messages=$stage/contents/locale/$(basename "$po" .po)/LC_MESSAGES
    mkdir -p "$messages"
    msgfmt -o "$messages/plasma_applet_org.pvca.flexokidock.mo" "$po" || rm -r "${messages%/*}" # untranslated is better than no dock
done
if "$repo/scripts/compilar-dock.sh" "$stage/contents/ui/backend"; then
    install_package Plasma/Applet "$stage" "$data/plasma/plasmoids/org.pvca.flexokidock"
else
    echo "warning: dock skipped: building its backend failed (see src/plasma/plasmoids/org.pvca.flexokidock/README.md for build dependencies)" >&2
fi


# Plasma upgrades can break the compiled dock, decoration and style; warn at login when the version changed.
# The check is a script so the .desktop Exec line needs no shell quoting.
check=$data/flexoki-rams/verificar-dock.sh
install -Dm755 "$repo/scripts/verificar-dock-no-login.sh" "$check"
install -Dm644 /dev/stdin "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/flexoki-rams-dock-check.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Flexoki-Rams dock check
Exec="$check"
X-KDE-autostart-phase=2
NoDisplay=true
EOF

# The Quick Settings "Dark mode" switch and day/night switching use this pair (default: Breeze).
kwriteconfig6 --file kdeglobals --group KDE --key DefaultLightLookAndFeel org.pvca.flexoki-rams-light.desktop
kwriteconfig6 --file kdeglobals --group KDE --key DefaultDarkLookAndFeel org.pvca.flexoki-rams-dark.desktop
echo "set the light/dark switch to Flexoki-Rams Light/Dark"

echo
echo "Log out and back in once, so the new window decoration and style can load, then apply with:"
echo "  plasma-apply-lookandfeel -a org.pvca.flexoki-rams-dark.desktop"
echo "  plasma-apply-lookandfeel -a org.pvca.flexoki-rams-light.desktop"

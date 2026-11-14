#!/usr/bin/env bash
# Install Flexoki-Rams for the current user only (~/.local, no sudo).
# Copies packages with kpackagetool6; run again to upgrade.
set -euo pipefail

repo=$(cd "$(dirname "$0")" && pwd)
data=${XDG_DATA_HOME:-$HOME/.local/share}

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
refuse_unregistered "$data/plasma/desktoptheme/flexoki-rams"
for pkg in "$repo"/src/plasma/look-and-feel/org.pvca.flexoki-rams-*.desktop; do
    refuse_unregistered "$data/plasma/look-and-feel/$(basename "$pkg")"
done
refuse_unregistered "$data/plasma/plasmoids/org.pvca.flexokidock"

install_package Plasma/Theme "$repo/src/plasma/desktoptheme/flexoki-rams" \
    "$data/plasma/desktoptheme/flexoki-rams"

for pkg in "$repo"/src/plasma/look-and-feel/org.pvca.flexoki-rams-*.desktop; do
    install_package Plasma/LookAndFeel "$pkg" "$data/plasma/look-and-feel/$(basename "$pkg")"
done

for scheme in "$repo"/src/color-schemes/FlexokiRams*.colors; do
    install -Dm644 "$scheme" "$data/color-schemes/$(basename "$scheme")"
    echo "installed $data/color-schemes/$(basename "$scheme")"
done
# Konsole color schemes, picked per profile in Konsole (Edit Profile > Appearance).
for scheme in "$repo"/src/konsole/FlexokiRams*.colorscheme; do
    install -Dm644 "$scheme" "$data/konsole/$(basename "$scheme")"
    echo "installed $data/konsole/$(basename "$scheme")"
done

# The dock needs its compiled backend; without build tools the theme still installs.
stage=$repo/build/dock-package
rm -rf "${stage:?}"
mkdir -p "$repo/build"
cp -r "$repo/src/plasma/plasmoids/org.pvca.flexokidock" "$stage"
rm -rf "${stage:?}/native"
if "$repo/scripts/compilar-dock.sh" "$stage/contents/ui/backend"; then
    install_package Plasma/Applet "$stage" "$data/plasma/plasmoids/org.pvca.flexokidock"
    # Plasma upgrades can break the compiled backend; warn at login when the version changed.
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
else
    echo "warning: dock skipped: building its backend failed (see src/plasma/plasmoids/org.pvca.flexokidock/README.md for build dependencies)" >&2
fi

# The Quick Settings "Dark mode" switch and day/night switching use this pair (default: Breeze).
kwriteconfig6 --file kdeglobals --group KDE --key DefaultLightLookAndFeel org.pvca.flexoki-rams-light.desktop
kwriteconfig6 --file kdeglobals --group KDE --key DefaultDarkLookAndFeel org.pvca.flexoki-rams-dark.desktop
echo "set the light/dark switch to Flexoki-Rams Light/Dark"

echo
echo "Apply with:"
echo "  plasma-apply-lookandfeel -a org.pvca.flexoki-rams-dark.desktop"
echo "  plasma-apply-lookandfeel -a org.pvca.flexoki-rams-light.desktop"

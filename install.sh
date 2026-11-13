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
refuse_unregistered "$data/plasma/desktoptheme/flexoki-rams"
for pkg in "$repo"/src/plasma/look-and-feel/org.pvca.flexoki-rams-*.desktop; do
    refuse_unregistered "$data/plasma/look-and-feel/$(basename "$pkg")"
done

install_package Plasma/Theme "$repo/src/plasma/desktoptheme/flexoki-rams" \
    "$data/plasma/desktoptheme/flexoki-rams"

for pkg in "$repo"/src/plasma/look-and-feel/org.pvca.flexoki-rams-*.desktop; do
    install_package Plasma/LookAndFeel "$pkg" "$data/plasma/look-and-feel/$(basename "$pkg")"
done

for scheme in "$repo"/src/color-schemes/FlexokiRams*.colors; do
    install -Dm644 "$scheme" "$data/color-schemes/$(basename "$scheme")"
    echo "installed $data/color-schemes/$(basename "$scheme")"
done

# The Quick Settings "Dark mode" switch and day/night switching use this pair (default: Breeze).
kwriteconfig6 --file kdeglobals --group KDE --key DefaultLightLookAndFeel org.pvca.flexoki-rams-light.desktop
kwriteconfig6 --file kdeglobals --group KDE --key DefaultDarkLookAndFeel org.pvca.flexoki-rams-dark.desktop
echo "set the light/dark switch to Flexoki-Rams Light/Dark"

echo
echo "Apply with:"
echo "  plasma-apply-lookandfeel -a org.pvca.flexoki-rams-dark.desktop"
echo "  plasma-apply-lookandfeel -a org.pvca.flexoki-rams-light.desktop"

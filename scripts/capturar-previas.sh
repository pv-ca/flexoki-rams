#!/bin/bash
# Capture Dolphin with the Flexoki-Rams style, decoration, color scheme and icons applied, dark and light, in a
# headless KWin with its own config, data and D-Bus session (the real session is never touched).
#   scripts/capturar-previas.sh <prefix> <out-dir>   the prefix scripts/compilar-breeze.sh installed into
# Writes <out-dir>/dolphin-escuro.png and dolphin-claro.png: full captures of the virtual screen, no wallpaper.
set -u
repo=$(cd "$(dirname "$0")/.." && pwd)
prefix=$(cd "${1:?usage: capturar-previas.sh <prefix> <out-dir>}" && pwd)
out=$(mkdir -p "${2:?usage: capturar-previas.sh <prefix> <out-dir>}" && cd "$2" && pwd)
: "${XDG_RUNTIME_DIR:?needs a user runtime dir for the Wayland socket}"
# shellcheck source=tests/ajudantes-de-teste.sh
. "$repo/tests/ajudantes-de-teste.sh"
marcar_processos
tmp=$(mktemp -d)
pids=()
cleanup() {
    for p in "${pids[@]}"; do kill "$p" 2>/dev/null; done
    matar_marcados
    rm -rf "$tmp"
}
trap cleanup EXIT

capturar() { # name (escuro|claro), color scheme, KDE icon theme
    local name=$1 scheme=$2 d=$tmp/$1 sock=cp$$-$1
    mkdir -p "$d/config" "$d/data/color-schemes" "$d/data/icons" "$d/home"
    cp "$repo/src/color-schemes/$scheme.colors" "$d/data/color-schemes/"
    cp "$repo/src/color-schemes/$scheme.colors" "$d/config/kdeglobals" # what plasma-apply-colorscheme does: every group lands in kdeglobals
    cp -r "$repo"/src/icons/flexoki-rams{,-dark} "$d/data/icons/"
    kwriteconfig6 --file "$d/config/kdeglobals" --group General --key ColorScheme "$scheme"
    kwriteconfig6 --file "$d/config/kdeglobals" --group KDE --key widgetStyle FlexokiRams
    kwriteconfig6 --file "$d/config/kdeglobals" --group Icons --key Theme "$([ "$name" = escuro ] && echo flexoki-rams-dark || echo flexoki-rams)"
    kwriteconfig6 --file "$d/config/kdeglobals" --group KDE --key SingleClick false
    printf '[org.kde.kdecoration2]\nlibrary=org.pvca.flexokirams\ntheme=FlexokiRams\n' > "$d/config/kwinrc"
    # What Dolphin shows: folders and a few documents with believable names.
    mkdir -p "$d/home"/{Documents,Downloads,Music,Pictures,Projects,Videos}
    for f in Documents/relatorio-2026.pdf Documents/notas.txt Documents/orcamento.ods Pictures/paisagem.png Projects/README.md; do
        mkdir -p "$d/home/$(dirname "$f")"; head -c 4096 /dev/urandom > "$d/home/$f"
    done
    kwin_virtual "$d" "$sock" 1280 800 QT_PLUGIN_PATH="$prefix/lib64/plugins" HOME="$d/home" LANG=C.UTF-8 LANGUAGE=en_US || { echo "KWin did not start"; return 1; }
    pids+=("$KWIN_PID")
    local run=(env QT_PLUGIN_PATH="$prefix/lib64/plugins" HOME="$d/home" XDG_CONFIG_HOME="$d/config" XDG_DATA_HOME="$d/data"
        XDG_CACHE_HOME="$d/cache" XDG_STATE_HOME="$d/state" XDG_CURRENT_DESKTOP=KDE KDE_SESSION_VERSION=6 KDE_FULL_SESSION=true
        DBUS_SESSION_BUS_ADDRESS="$(cat "$d/bus")" WAYLAND_DISPLAY="$sock" QT_QPA_PLATFORM=wayland LANG=C.UTF-8 LANGUAGE=en_US)
    # The Places panel lists this machine's disks and mounts (Solid reads the system bus). Let Dolphin write its default
    # places, then hide the Remote and Devices groups, so a shot made here shows nothing of the machine that took it.
    "${run[@]}" dolphin --new-window "$d/home" > "$d/dolphin-primeiro.log" 2>&1 &
    first=$!
    for _ in $(seq 30); do # Dolphin writes the file once it has set up its places; wait for it instead of a fixed pause
        grep -q 'GroupState-RemovableDevices-IsHidden' "$d/data/user-places.xbel" 2>/dev/null && break
        sleep 0.5
    done
    kill "$first" 2>/dev/null; wait "$first" 2>/dev/null
    [ -f "$d/data/user-places.xbel" ] || { echo "Dolphin wrote no user-places.xbel"; return 1; }
    sed -i -E 's#<GroupState-(Remote|Devices|RemovableDevices)-IsHidden>false#<GroupState-\1-IsHidden>true#g' "$d/data/user-places.xbel"
    # All three groups must now be hidden, and none left visible.
    { ! grep -qE 'GroupState-(Remote|Devices|RemovableDevices)-IsHidden>false' "$d/data/user-places.xbel" \
        && grep -q 'GroupState-Remote-IsHidden>true' "$d/data/user-places.xbel" \
        && grep -q 'GroupState-Devices-IsHidden>true' "$d/data/user-places.xbel" \
        && grep -q 'GroupState-RemovableDevices-IsHidden>true' "$d/data/user-places.xbel"; } \
        || { echo "could not hide the Remote, Devices and Removable devices groups"; return 1; }
    "${run[@]}" dolphin --new-window "$d/home" > "$d/dolphin.log" 2>&1 &
    pids+=($!)
    sleep 8
    "${run[@]}" spectacle -b -n -f -o "$out/dolphin-$name.png" > /dev/null 2>&1
    echo "wrote $out/dolphin-$name.png"
}

capturar escuro FlexokiRamsDark || exit 1
capturar claro FlexokiRamsLight || exit 1

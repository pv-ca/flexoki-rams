#!/bin/bash
# Install the theme into a throwaway HOME, apply each variant in its own headless Plasma session and look at the screen
# (tests/tela/checar.py says what is checked). Exit 0: nothing accused; 1: a defect; 2: the check itself broke.
#   tests/verificar-tela.sh [--pasta DIR] [--variante dark|light] [--idioma pt_BR] [--fotos DIR] [check ...]
# --pasta checks another copy of the project. Photos of what was accused go to --fotos (default: build/tela).
# Nothing reaches the real session: HOME, config, runtime dir and D-Bus are new, and there is no system bus.
set -u
# A live Plasma session exports XDG_CONFIG_DIRS (its kdedefaults), QT_PLUGIN_PATH and more; with them the "clean"
# install picks up the user's own icon theme and style. Start over with an empty environment.
[ -n "${TELA_LIMPO:-}" ] || exec env -i TELA_LIMPO=1 PATH="$PATH" TERM="${TERM:-dumb}" "$0" "$@"

repo=$(cd "$(dirname "$0")/.." && pwd)
source_dir=$repo variants=(dark light) language=pt_BR photos=$repo/build/tela
while [ $# -gt 0 ]; do
    case $1 in
        --pasta) source_dir=$(cd "$2" && pwd) || exit 2; shift 2 ;;
        --variante) variants=("$2"); shift 2 ;;
        --idioma) language=$2; shift 2 ;;
        --fotos) photos=$2; shift 2 ;;
        -*) sed -n '2,7p' "$0"; exit 2 ;;
        *) break ;;
    esac
done
# "de" is KDE's name for the language, not a locale, and under an unknown locale every text stays in English: de_DE, or
# another region of it when there is no such one (ar_AE).
base=${language%@*} modifier=${language#"${language%@*}"} installed=$(locale -a)
for name in "$base" "${base}_${base^^}" "${base}_[A-Z]*"; do
    locale=$(grep -m1 "^$name\.utf8$modifier\$" <<< "$installed") && break
done
[ -n "$locale" ] || { echo "no locale installed for --idioma $language (see locale -a)"; exit 2; }
size=(1600 1000)
[ "$*" != vitrine ] || size=(1920 1080) # the size of the pictures a Global Theme ships
mkdir -p "$photos" && photos=$(cd "$photos" && pwd) || exit 2
# shellcheck source=tests/ajudantes-de-teste.sh
. "$repo/tests/ajudantes-de-teste.sh"
marcar_processos
tmp=$(mktemp -d)
trap 'matar_marcados; sleep 0.5; [ -n "$tmp" ] && rm -rf "$tmp"' EXIT

mkdir -m 700 "$tmp/home" "$tmp/r"
wayland-scanner client-header "$repo/tests/tela/fake-input.xml" "$tmp/fake-input.h" &&
    wayland-scanner private-code "$repo/tests/tela/fake-input.xml" "$tmp/fake-input.c" &&
    cc -o "$tmp/entrada" -I"$tmp" "$repo/tests/tela/entrada.c" "$tmp/fake-input.c" -lwayland-client -lm || exit 2
HOME=$tmp/home XDG_RUNTIME_DIR=$tmp/r LANG=$locale dbus-run-session -- "$source_dir/install.sh" > "$tmp/install.log" 2>&1 ||
    { tail -20 "$tmp/install.log"; echo "install.sh failed"; exit 2; }
# install.sh goes on without a part it could not build, and the checks would then judge KDE's own dock or style.
if grep "skipped: building" "$tmp/install.log"; then exit 2; fi

sessao() { # <variant> [check ...]: one Plasma session, from login to the checks
    local v=$1 d=$tmp/$1 h=$tmp/$1/home
    shift
    mkdir -p "$d/kwin"
    cp -a "$tmp/home" "$h"
    mkdir -m 700 "$d/r"
    export HOME=$h XDG_RUNTIME_DIR=$d/r XDG_CONFIG_HOME=$h/.config XDG_DATA_HOME=$h/.local/share XDG_CACHE_HOME=$h/.cache \
        XDG_STATE_HOME=$h/.local/state XDG_CONFIG_DIRS=$h/.config/kdedefaults:/etc/xdg QT_PLUGIN_PATH=$h/.local/lib64/plugins \
        LANG=$locale LANGUAGE=$language DBUS_SYSTEM_BUS_ADDRESS=unix:path=$d/none XDG_SESSION_TYPE=wayland \
        KWIN_WAYLAND_NO_PERMISSION_CHECKS=1 KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1 KWIN_CLIENT="sleep 1200" \
        QT_LINUX_ACCESSIBILITY_ALWAYS_ON=1 XDG_MENU_PREFIX=plasma- TELA_ENTRADA=$tmp/entrada TELA_IDIOMA=$language
    kwriteconfig6 --file plasma-welcomerc --group General --key LastSeenVersion 99.0 # no first-run window
    kwin_virtual "$d/kwin" w0 "${size[@]}" "XDG_CONFIG_HOME=$XDG_CONFIG_HOME" "XDG_DATA_HOME=$XDG_DATA_HOME" \
        "XDG_CACHE_HOME=$XDG_CACHE_HOME" "XDG_STATE_HOME=$XDG_STATE_HOME" || { tail "$d/kwin/kwin.log"; return 2; }
    DBUS_SESSION_BUS_ADDRESS=$(cat "$d/kwin/bus")
    export DBUS_SESSION_BUS_ADDRESS WAYLAND_DISPLAY=w0 QT_QPA_PLATFORM=wayland XDG_CURRENT_DESKTOP=KDE \
        KDE_FULL_SESSION=true KDE_SESSION_VERSION=6
    dbus-update-activation-environment --all 2> /dev/null
    # Without systemd the accessibility bus cannot start its own services, and plasmashell needs the activity manager.
    /usr/libexec/at-spi-bus-launcher --launch-immediately > "$d/a11y.log" 2>&1 &
    sleep 1
    /usr/libexec/at-spi2-registryd >> "$d/a11y.log" 2>&1 &
    /usr/libexec/kactivitymanagerd > "$d/activities.log" 2>&1 &
    plasmashell > "$d/plasmashell.log" 2>&1 &
    sleep 8
    plasma-apply-lookandfeel -a "org.pvca.flexoki-rams-$v.desktop" --resetLayout > "$d/apply.log" 2>&1 || { cat "$d/apply.log" >&2; return 2; }
    sleep 6
    python3 -B "$repo/tests/tela/checar.py" "$v" "$photos" "$@"
}

pids=()
for v in "${variants[@]}"; do
    (sessao "$v" "$@" > "$tmp/$v.txt" 2> "$tmp/$v.err") &
    pids+=($!)
done
status=0
for i in "${!pids[@]}"; do
    wait "${pids[$i]}"
    s=$?
    cat "$tmp/${variants[$i]}.txt"
    [ "$s" -lt 2 ] || { status=2; tail -15 "$tmp/${variants[$i]}.err"; }
    [ "$s" -ne 1 ] || [ "$status" -eq 2 ] || status=1
done
exit "$status"

#!/bin/bash
# Install the whole theme into a throwaway HOME, start a real Plasma shell in a headless KWin, apply a Global Theme and
# capture the desktop, the launcher, a notification, the lock screen and the Plasma Login greeter.
#   scripts/capturar-desktop.sh <dark|light> <out-dir>
# Nothing touches the real session: HOME, config, data, cache and D-Bus are all new. Takes a few minutes (it runs
# install.sh, which compiles the decoration, the style and the dock when their build packages are present).
set -u
repo=$(cd "$(dirname "$0")/.." && pwd)
variant=${1:?usage: capturar-desktop.sh <dark|light> <out-dir>}
out=$(mkdir -p "${2:?usage: capturar-desktop.sh <dark|light> <out-dir>}" && cd "$2" && pwd)
: "${XDG_RUNTIME_DIR:?needs a user runtime dir for the Wayland socket}"
# shellcheck source=tests/ajudantes-de-teste.sh
. "$repo/tests/ajudantes-de-teste.sh"
marcar_processos
tmp=$(mktemp -d)
pids=()
cleanup() {
    for p in "${pids[@]}"; do kill "$p" 2>/dev/null; done
    matar_marcados
    [ -n "${MANTER:-}" ] || rm -rf "$tmp"
}
trap cleanup EXIT

h=$tmp/home
mkdir -p "$h"
export HOME=$h XDG_CONFIG_HOME=$h/.config XDG_DATA_HOME=$h/.local/share XDG_CACHE_HOME=$h/.cache XDG_STATE_HOME=$h/.local/state
export LANG=C.UTF-8 LANGUAGE=en_US
unset WAYLAND_DISPLAY DISPLAY

# 1. The user's installation, in the throwaway home (its own D-Bus, so no gdbus call can reach the real session).
dbus-run-session -- "$repo/install.sh" > "$tmp/install.log" 2>&1 || { tail -20 "$tmp/install.log"; echo "install.sh failed"; exit 1; }
echo "installed into the throwaway home"

# 2. A headless KWin that starts no shell by itself, with the user's plugin path (what install.sh puts in the env file).
sock=cd$$
export QT_PLUGIN_PATH=$h/.local/lib64/plugins
kwin_virtual "$tmp/kwin" "$sock" 1600 1000 HOME="$h" XDG_CONFIG_HOME="$XDG_CONFIG_HOME" XDG_DATA_HOME="$XDG_DATA_HOME" \
    XDG_CACHE_HOME="$XDG_CACHE_HOME" XDG_STATE_HOME="$XDG_STATE_HOME" QT_PLUGIN_PATH="$QT_PLUGIN_PATH" LANG=C.UTF-8 LANGUAGE=en_US \
    || { echo "KWin did not start"; exit 1; }
pids+=("$KWIN_PID")
bus=$(cat "$tmp/kwin/bus")

dentro() { # run a command in the headless session
    env DBUS_SESSION_BUS_ADDRESS="$bus" WAYLAND_DISPLAY="$sock" QT_QPA_PLATFORM=wayland XDG_CURRENT_DESKTOP=KDE \
        KDE_FULL_SESSION=true KDE_SESSION_VERSION=6 XDG_SESSION_TYPE=wayland "$@"
}
dentro dbus-update-activation-environment WAYLAND_DISPLAY QT_PLUGIN_PATH XDG_CONFIG_HOME XDG_DATA_HOME XDG_CACHE_HOME \
    XDG_STATE_HOME HOME XDG_CURRENT_DESKTOP KDE_FULL_SESSION KDE_SESSION_VERSION XDG_SESSION_TYPE LANG LANGUAGE
# plasmashell shows no panel until the activity manager runs (D-Bus activation fails without WAYLAND_DISPLAY).
dentro /usr/libexec/kactivitymanagerd > "$tmp/activities.log" 2>&1 &
pids+=($!)
# No first-run Welcome Center window in the shots.
kwriteconfig6 --file plasma-welcomerc --group General --key LastSeenVersion 99.0
dentro plasmashell > "$tmp/plasmashell.log" 2>&1 &
pids+=($!)
sleep 12

# 3. Apply the Global Theme and its layout, as a user would.
dentro plasma-apply-lookandfeel -a "org.pvca.flexoki-rams-$variant.desktop" --resetLayout > "$tmp/apply.log" 2>&1
sleep 8
# Headless, plasma-apply-lookandfeel puts the theme's settings only in ~/.config/kdedefaults (and clears the user's own keys);
# apps then draw with Breeze and Breeze icons. Write the same keys into the user's own files after it, then restart KWin's
# decoration and the shell so they read them again, as a new login would.
kw() { kwriteconfig6 --file "$1" --group "$2" --key "$3" "$4"; }
kw kdeglobals KDE widgetStyle FlexokiRams
kw kdeglobals Icons Theme flexoki-rams
kw kwinrc org.kde.kdecoration2 library org.pvca.flexokirams
kw kwinrc org.kde.kdecoration2 theme FlexokiRams
dentro gdbus call --session -d org.kde.KWin -o /KWin -m org.kde.KWin.reconfigure > /dev/null 2>&1
dentro kquitapp6 plasmashell > /dev/null 2>&1
sleep 3
dentro plasmashell > "$tmp/plasmashell2.log" 2>&1 &
pids+=($!)
sleep 8
# The theme leaves the user's wallpaper alone (DESIGN.md), so the previews set the project's own for this shot only.
case $variant in dark) fundo=escuro ;; *) fundo=claro ;; esac
dentro plasma-apply-wallpaperimage "$repo/src/fundos/flexoki-rams-$fundo.jpg" > "$tmp/wallpaper.log" 2>&1
sleep 3
# One app window, so the shot shows the decoration and style next to the panel and the dock.
mkdir -p "$h/Documents" "$h/Pictures" "$h/Music" "$h/Downloads" "$h/Videos"
rm -rf "$h"/tema-backup-* # the installer's backup folder is not what a user's home looks like
# shortcut: Dolphin's Places panel still lists this machine's disks and mounts (Solid reads the system bus); hide it
# before using these shots as published previews.
dentro dolphin --new-window "$h" > "$tmp/dolphin.log" 2>&1 &
pids+=($!)
sleep 6

foto() { dentro spectacle -b -n -f -o "$out/$1.png" > /dev/null 2>&1 && echo "wrote $out/$1.png"; }
foto "desktop-$variant"

# Kickoff: the first applet of the first panel that is a launcher.
dentro gdbus call --session -d org.kde.plasmashell -o /PlasmaShell -m org.kde.PlasmaShell.activateLauncherMenu > /dev/null 2>&1
sleep 3
foto "lancador-$variant"
dentro xdotool key Escape > /dev/null 2>&1

# Lock screen, as the screen locker draws it (test mode, with the Plasma shell's lock screen UI).
dentro /usr/libexec/kscreenlocker_greet --testing > "$tmp/lock.log" 2>&1 &
lock=$!
pids+=("$lock")
sleep 6
foto "bloqueio-$variant"
kill "$lock" 2>/dev/null

# The Plasma Login greeter in test mode.
dentro /usr/libexec/plasma-login-greeter --test > "$tmp/greeter.log" 2>&1 &
greeter=$!
pids+=("$greeter")
sleep 6
foto "login-plasma-$variant"
kill "$greeter" 2>/dev/null

[ -z "${MANTER:-}" ] || echo "kept: $tmp"

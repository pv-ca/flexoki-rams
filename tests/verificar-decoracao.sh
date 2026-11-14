#!/bin/bash
# Check in a headless KWin that the window decoration loads, and that KWin survives and falls back to Breeze when the
# plugin is corrupt or missing (what a Plasma/Qt upgrade does to a plugin that was not rebuilt).
#   tests/verificar-decoracao.sh <prefix>   the prefix scripts/compilar-breeze.sh installed into
# Isolated config, data, cache and D-Bus: the real session is never touched. Needs PySide6.
set -u
: "${XDG_RUNTIME_DIR:?needs a user runtime dir for the Wayland sockets}"
prefix=$(cd "${1:?usage: verificar-decoracao.sh <prefix>}" && pwd)
plugin=$prefix/lib64/plugins/org.kde.kdecoration3/org.pvca.flexokirams.so
[ -f "$plugin" ] || { echo "missing $plugin: build it with scripts/compilar-breeze.sh $prefix"; exit 1; }
# shellcheck source=tests/ajudantes-de-teste.sh
. "$(dirname "$0")/ajudantes-de-teste.sh"
marcar_processos
tmp=$(mktemp -d)
pids=()
# shellcheck disable=SC2329 # cleanup runs from the trap
cleanup() {
    for p in "${pids[@]}"; do kill "$p" 2>/dev/null; done
    matar_marcados # dbus-run-session leaves its child and the services its bus started
    rm -rf "$tmp"
}
trap cleanup EXIT

cat > "$tmp/janela.py" <<'EOF'
from PySide6.QtWidgets import QApplication, QLabel
app = QApplication([]); w = QLabel("teste"); w.resize(300, 120); w.show(); app.exec()
EOF
# Starts a virtual KWin for scenario $1 with decoration library org.pvca.flexokirams and plugins from $2.
# Prints the Plugin line of KWin's own support information; "dead" when KWin is gone.
cena() {
    local d=$tmp/$1 plugins=$2 sock=vd$$-$1 # a fresh socket name per run: no clash with a stale socket file
    mkdir -p "$d/config"
    printf '[org.kde.kdecoration2]\nlibrary=org.pvca.flexokirams\ntheme=FlexokiRams\n' > "$d/config/kwinrc"
    kwin_virtual "$d" "$sock" 600 400 QT_PLUGIN_PATH="$plugins"
    pids+=("$KWIN_PID")
    local env=(QT_PLUGIN_PATH="$plugins" XDG_CONFIG_HOME="$d/config" XDG_DATA_HOME="$d/data" XDG_CACHE_HOME="$d/cache" XDG_STATE_HOME="$d/state")
    local run=(env "${env[@]}" DBUS_SESSION_BUS_ADDRESS="$(cat "$d/bus")" WAYLAND_DISPLAY="$sock" QT_QPA_PLATFORM=wayland)
    "${run[@]}" python3 -I "$tmp/janela.py" > "$d/janela.log" 2>&1 &
    local janela=$!
    pids+=("$janela")
    local line
    for _ in $(seq 20); do # the window needs a moment to get its decoration
        sleep 1
        line=$("${run[@]}" qdbus-qt6 org.kde.KWin /KWin supportInformation 2>/dev/null | sed -n '/^Decoration/,/^Theme/p' | grep '^Plugin') && break
    done
    kill -0 "$janela" 2>/dev/null || line="no window (see $d/janela.log)"
    echo "${line:-dead}"
}

mkdir -p "$tmp/corrompido/lib64/plugins/org.kde.kdecoration3" "$tmp/ausente/lib64/plugins"
echo "not an ELF file" > "$tmp/corrompido/lib64/plugins/org.kde.kdecoration3/org.pvca.flexokirams.so"

fail=0
check() { # name, plugins dir, expected Plugin line
    local got
    got=$(cena "$1" "$2")
    if [ "$got" = "Plugin: $3" ]; then echo "ok: $1 -> $3"; else echo "FAIL: $1 -> '$got', expected '$3'"; fail=1; fi
}
check saudavel "$prefix/lib64/plugins" org.pvca.flexokirams
check corrompido "$tmp/corrompido/lib64/plugins" org.kde.breeze
check ausente "$tmp/ausente/lib64/plugins" org.kde.breeze
exit $fail

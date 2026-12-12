# shellcheck shell=bash
# Sourced by the tests that start a private D-Bus session. dbus-run-session stops its own bus but not the services the
# bus activated (portals, gvfsd, kactivitymanagerd), which kept running after every test run. Those services inherit
# the environment of the test, so the test marks it with an id and kills whatever still carries the mark.
#   marcar_processos          exports a unique FLEXOKI_TESTE_ID for everything started from here on
#   matar_marcados            kills every process (except this one) that carries the mark
marcar_processos() { FLEXOKI_TESTE_ID=$(mktemp -u flexoki-XXXXXXXX); export FLEXOKI_TESTE_ID; }
matar_marcados() {
    local e p
    [ -n "${FLEXOKI_TESTE_ID:-}" ] || return 0 # an empty mark would match every process
    for e in /proc/[0-9]*/environ; do
        p=${e#/proc/}; p=${p%/environ}
        [ "$p" = "$$" ] && continue
        if grep -qaF "FLEXOKI_TESTE_ID=$FLEXOKI_TESTE_ID" "$e" 2>/dev/null; then kill "$p" 2>/dev/null; fi
    done
}

# kwin_virtual <dir> <socket> <width> <height> [VAR=value ...]
# Starts a headless KWin in its own D-Bus session, with config, data, cache and state under <dir> (a kwinrc already
# written to <dir>/config is used), and waits for the Wayland socket. Leaves the bus address in <dir>/bus and the
# process in KWIN_PID. Returns 1 if KWin did not come up. Extra VAR=value arguments go to KWin's environment and win over
# the defaults (XDG_* included); KWIN_CLIENT=<command> replaces the idle client KWin exits with.
kwin_virtual() {
    local d=$1 sock=$2 w=$3 h=$4
    shift 4
    mkdir -p "$d"/{config,data,cache,state}
    # shellcheck disable=SC2016 # the single-quoted script runs in the inner bash
    env XDG_CONFIG_HOME="$d/config" XDG_DATA_HOME="$d/data" XDG_CACHE_HOME="$d/cache" XDG_STATE_HOME="$d/state" \
        XDG_CURRENT_DESKTOP=KDE KDE_FULL_SESSION=true KDE_SESSION_VERSION=6 "$@" \
        dbus-run-session -- bash -c '
            echo "$DBUS_SESSION_BUS_ADDRESS" > '"$d"'/bus
            exec kwin_wayland --virtual --width '"$w"' --height '"$h"' --socket '"$sock"' --no-lockscreen --exit-with-session "${KWIN_CLIENT:-sleep 300}"' \
        > "$d/kwin.log" 2>&1 &
    # shellcheck disable=SC2034 # read by the test that sources this file
    KWIN_PID=$!
    local _
    for _ in $(seq 20); do [ -s "$d/bus" ] && [ -S "$XDG_RUNTIME_DIR/$sock" ] && return 0; sleep 0.5; done
    return 1
}

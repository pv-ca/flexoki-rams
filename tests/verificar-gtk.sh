#!/bin/bash
# Check that src/gtk/flexoki-rams.css really recolors a libadwaita (GTK 4) window from the colors KDE writes to colors.css.
# Renders tests/galeria-gtk4.py in a headless KWin twice with made-up, unmistakable colors: once with only colors.css
# (the window must stay Adwaita gray) and once with our file imported (the pixels must be exactly the made-up colors).
#   tests/verificar-gtk.sh
# libadwaita updates can rename or ignore a named color; this is what notices. Isolated config and D-Bus.
set -u
: "${XDG_RUNTIME_DIR:?needs a user runtime dir for the Wayland socket}"
repo=$(cd "$(dirname "$0")/.." && pwd)
# shellcheck source=tests/ajudantes-de-teste.sh
. "$repo/tests/ajudantes-de-teste.sh"
marcar_processos
tmp=$(mktemp -d)
pids=()
# shellcheck disable=SC2329 # cleanup runs from the trap
cleanup() {
    for p in "${pids[@]}"; do kill "$p" 2>/dev/null; done
    matar_marcados
    rm -rf "$tmp"
}
trap cleanup EXIT

sock=vg$$
d=$tmp/kwin
kwin_virtual "$d" "$sock" 700 600
pids+=("$KWIN_PID")
[ -S "$XDG_RUNTIME_DIR/$sock" ] || { echo "FAIL: the headless KWin did not start"; exit 1; }

# The colors the test paints with (KDE writes the same names, with the real scheme's values).
# The light set is as unmistakable as the dark one: none of its values is libadwaita's own light gray or white.
colors() { # escuro|claro
    if [ "$1" = claro ]; then
        cat <<'EOF'
@define-color theme_bg_color_breeze #d0e0f0;
@define-color theme_fg_color_breeze #101010;
@define-color theme_base_color_breeze #c0d0e0;
@define-color theme_text_color_breeze #101010;
@define-color theme_selected_bg_color_breeze #20a0c0;
@define-color theme_selected_fg_color_breeze #000000;
@define-color theme_button_background_normal_breeze #b0c0d0;
@define-color borders_breeze #a0b0c0;
@define-color error_color_breeze #a02020;
@define-color success_color_breeze #20a020;
@define-color warning_color_breeze #a0a020;
EOF
    else
        cat <<'EOF'
@define-color theme_bg_color_breeze #102030;
@define-color theme_fg_color_breeze #f0f0f0;
@define-color theme_base_color_breeze #203040;
@define-color theme_text_color_breeze #f0f0f0;
@define-color theme_selected_bg_color_breeze #c04020;
@define-color theme_selected_fg_color_breeze #ffffff;
@define-color theme_button_background_normal_breeze #304050;
@define-color borders_breeze #405060;
@define-color error_color_breeze #d03030;
@define-color success_color_breeze #30d030;
@define-color warning_color_breeze #d0d030;
EOF
    fi
}

variante=escuro # escuro|claro: the made-up colors and libadwaita's own light or dark preference
renderiza() { # name, import our file?, [gallery argument] -> prints the path of the capture
    local cfg=$tmp/$1/config png=$tmp/$1.png
    mkdir -p "$cfg/gtk-4.0"
    colors "$variante" > "$cfg/gtk-4.0/colors.css"
    cp "$repo/src/gtk/flexoki-rams.css" "$cfg/gtk-4.0/"
    printf "@import 'colors.css';\n" > "$cfg/gtk-4.0/gtk.css"
    [ "$2" = sim ] && printf "@import 'flexoki-rams.css';\n" >> "$cfg/gtk-4.0/gtk.css"
    printf '[Settings]\ngtk-application-prefer-dark-theme=%s\n' "$([ "$variante" = claro ] && echo false || echo true)" > "$cfg/gtk-4.0/settings.ini"
    local run=(env XDG_CONFIG_HOME="$cfg" XDG_DATA_HOME="$tmp/$1/data" XDG_CACHE_HOME="$tmp/$1/cache"
        DBUS_SESSION_BUS_ADDRESS="$(cat "$d/bus")" WAYLAND_DISPLAY="$sock" GDK_BACKEND=wayland)
    "${run[@]}" python3 -I "$repo/tests/galeria-gtk4.py" ${3:+"$3"} > "$tmp/$1.log" 2>&1 &
    local app=$!
    # The window is ready when two captures a second apart are the same and not an empty desktop.
    for _ in $(seq 15); do
        sleep 1
        "${run[@]}" spectacle -b -n -f -o "$png" > /dev/null 2>&1
        if [ -f "$png.prev" ] && cmp -s "$png" "$png.prev" && [ "$(stat -c %s "$png")" -gt 8000 ]; then break; fi
        cp -f "$png" "$png.prev" 2>/dev/null
    done
    kill "$app" 2>/dev/null
    wait "$app" 2>/dev/null
    echo "$png"
}

# For a capture of the "shapes" window: whether the pixel 3 px in from the top-left corner of each accent button is
# accent (a 6 px corner fills it, a pill or circle does not). Prints one 1 or 0 per button, left to right.
cantos() {
    python3 -W ignore -I - "$1" "$2" <<'EOF'
import sys
from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB")
accent = tuple(int(sys.argv[2][i:i + 2], 16) for i in (1, 3, 5))
w, h = im.size
cols = [any(im.getpixel((x, y)) == accent for y in range(h)) for x in range(w)]
runs, x = [], 0
while x < w:
    if cols[x]:
        x0 = x
        while x < w and cols[x]:
            x += 1
        runs.append((x0, x - 1))
    x += 1
out = []
for x0, x1 in runs:
    y0 = next(y for y in range(h) if any(im.getpixel((x, y)) == accent for x in range(x0, x1 + 1)))
    out.append(1 if im.getpixel((x0 + 3, y0 + 3)) == accent else 0)
print(*out)
EOF
}

# Counts the pixels of the given #rrggbb colors in a capture.
contar() {
    python3 -W ignore -I - "$@" <<'EOF'
import sys
from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB")
want = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in sys.argv[2:]]
counts = {w: 0 for w in want}
for px in im.getdata():
    if px in counts:
        counts[px] += 1
print(*[counts[w] for w in want])
EOF
}

fail=0
confere() { # variant, then the made-up window bg, accent, view bg and button bg
    variante=$1
    local bgc=$2 acc=$3 basec=$4 btnc=$5
    sem=$(renderiza "sem-$1" nao)
    com=$(renderiza "com-$1" sim)
    read -r bg_sem accent_sem base_sem btn_sem <<< "$(contar "$sem" "$bgc" "$acc" "$basec" "$btnc")"
    read -r bg_com accent_com base_com btn_com <<< "$(contar "$com" "$bgc" "$acc" "$basec" "$btnc")"
    [ -n "$bg_sem" ] && [ -n "$bg_com" ] || { echo "FAIL: no capture to count pixels in (spectacle or the gallery failed, see $tmp)"; exit 1; }
    echo "$1 pixels (window bg, accent, text view bg, card/button bg): without our file $bg_sem $accent_sem $base_sem $btn_sem; with it $bg_com $accent_com $base_com $btn_com"
    [ "$bg_sem" -lt 50 ] && [ "$accent_sem" -lt 50 ] || { echo "FAIL ($1): the made-up colors showed up without our file (the check proves nothing)"; fail=1; }
    [ "$bg_com" -gt 5000 ] || { echo "FAIL ($1): window background is not the scheme's window color"; fail=1; }
    [ "$accent_com" -gt 300 ] || { echo "FAIL ($1): the suggested button, switch and progress bar are not the scheme's accent"; fail=1; }
    [ "$base_com" -gt 500 ] || { echo "FAIL ($1): text views are not the scheme's view color"; fail=1; }
    [ "$btn_com" -gt 500 ] || { echo "FAIL ($1): cards and popovers are not the scheme's button color"; fail=1; }
}
confere escuro '#102030' '#c04020' '#203040' '#304050'
confere claro '#d0e0f0' '#20a0c0' '#c0d0e0' '#b0c0d0'
variante=escuro
forma=$(renderiza formas sim shapes)
read -r normal pill circular extra <<< "$(cantos "$forma" '#c04020')"
echo "corner filled (normal, pill, circular): $normal $pill $circular"
[ "$normal" = 1 ] && [ "$pill" = 0 ] && [ "$circular" = 0 ] && [ -z "$extra" ] \
    || { echo "FAIL: buttons must have 6 px corners, except .pill and .circular, which stay fully round"; fail=1; }
[ "$fail" = 0 ] && echo "ok: libadwaita follows the dark and the light scheme's colors and keeps its round buttons round"
exit $fail

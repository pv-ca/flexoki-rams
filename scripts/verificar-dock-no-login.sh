#!/bin/sh
# Run at login (installed by install.sh): warn when Plasma changed since the dock backend was built.
stamp=${XDG_DATA_HOME:-$HOME/.local/share}/plasma/plasmoids/org.pvca.flexokidock/contents/ui/backend/plasma-version
[ -f "$stamp" ] || exit 0
plasmashell --version | cmp -s - "$stamp" ||
    notify-send -a Flexoki-Rams "Plasma foi atualizado" "Rode install.sh do Flexoki-Rams para recompilar a dock."

#!/bin/sh
# Run at login (installed by install.sh): warn when Plasma changed since the dock backend or the
# modified Breeze (window decoration and application style) was built.
data=${XDG_DATA_HOME:-$HOME/.local/share}
for stamp in "$data/plasma/plasmoids/org.pvca.flexokidock/contents/ui/backend/plasma-version" \
    "$data/flexoki-rams/breeze-plasma-version"; do
    [ -f "$stamp" ] || continue
    if ! plasmashell --version | cmp -s - "$stamp"; then
        notify-send -a Flexoki-Rams "Plasma foi atualizado" "Rode install.sh do Flexoki-Rams para recompilar a dock, a decoração e o estilo."
        exit 0
    fi
done

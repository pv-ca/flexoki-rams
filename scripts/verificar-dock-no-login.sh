#!/bin/sh
# Run at login (installed by install.sh): warn when Plasma, Qt or KDecoration changed since the dock backend or the
# modified Breeze (window decoration and application style) was built.
data=${XDG_DATA_HOME:-$HOME/.local/share}
aviso() { # title, text
    notify-send -a Flexoki-Rams "$1" "$2"
    exit 0
}
recompilar() { aviso "$1 foi atualizado" "Rode install.sh do Flexoki-Rams para recompilar a dock, a decoração e o estilo."; }

# Plasma only: the dock backend, and the stamp installs made before Qt and KDecoration were recorded.
for stamp in "$data/plasma/plasmoids/org.pvca.flexokidock/contents/ui/backend/plasma-version" \
    "$data/flexoki-rams/breeze-plasma-version"; do
    if [ -f "$stamp" ] && ! plasmashell --version | cmp -s - "$stamp"; then
        recompilar "Plasma"
    fi
done

check=$data/flexoki-rams/versao-das-dependencias.sh
stamp=$data/flexoki-rams/breeze-versoes
if [ -f "$stamp" ] && [ -x "$check" ] && ! "$check" | cmp -s - "$stamp"; then
    recompilar "Plasma, Qt ou KDecoration"
fi

# kde-gtk-config owns gtk.css; if a color change rewrote it, our import is gone and GTK apps turn gray again.
config=${XDG_CONFIG_HOME:-$HOME/.config}
for v in 3 4; do
    if [ -f "$config/gtk-$v.0/flexoki-rams.css" ] && ! grep -qxF "@import 'flexoki-rams.css';" "$config/gtk-$v.0/gtk.css" 2>/dev/null; then
        aviso "O tema GTK $v foi desfeito" "O KDE reescreveu gtk.css. Rode install.sh do Flexoki-Rams para religar."
    fi
done

# A Global Theme applied before the first login after install.sh: Plasma did not find the style plugin then and left
# widgetStyle out (reproduced 2026-11-20). Only warns, the user decides when to apply again.
case $(kreadconfig6 --file kdeglobals --group KDE --key LookAndFeelPackage 2>/dev/null) in
    org.pvca.flexoki-rams-*)
        if [ -f "$data/flexoki-rams/breeze-versoes" ] &&
            [ "$(kreadconfig6 --file "$config/kdedefaults/kdeglobals" --group KDE --key widgetStyle 2>/dev/null)" != FlexokiRams ] &&
            [ "$(kreadconfig6 --file kdeglobals --group KDE --key widgetStyle 2>/dev/null)" != FlexokiRams ]; then
            aviso "O estilo do Flexoki-Rams não foi aplicado" "O tema foi aplicado antes do primeiro login após a instalação. Aplique o tema de novo nas Configurações do Sistema."
        fi ;;
esac

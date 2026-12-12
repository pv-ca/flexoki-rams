#!/usr/bin/env bash
# Install the Flexoki-Rams login screen: SDDM with the theme in src/sddm/flexoki-rams, in place of
# Fedora's Plasma Login. System-wide, so it runs as root:
#   sudo scripts/instalar-tela-de-login.sh            install and switch to SDDM (active at next boot)
#   sudo scripts/instalar-tela-de-login.sh --remover  go back to Plasma Login and remove the theme
set -euo pipefail

[ "$(id -u)" = 0 ] || { echo "error: run with sudo" >&2; exit 1; }
repo=$(cd "$(dirname "$0")/.." && pwd)
theme=/usr/share/sddm/themes/flexoki-rams
cursor=/usr/share/icons/WhiteSur-cursors
conf=/etc/sddm.conf.d/zz-flexoki-rams.conf  # read last, so it wins over other drop-ins

if [ "${1:-}" = --remover ]; then
    # Point display-manager.service at Plasma Login first, so there is never a moment without one.
    systemctl enable --force plasmalogin.service
    systemctl disable sddm.service || true
    rm -rf -- "$theme" "$conf"
    if [ ! -L "$cursor" ] && [ -f "$cursor/.flexoki-rams" ]; then rm -rf -- "$cursor"; fi
    echo "Plasma Login is back from the next boot; the sddm packages stay installed (dnf remove sddm sddm-wayland-plasma to drop them)."
    exit 0
fi

# sddm-wayland-plasma runs the greeter on KWin Wayland, as Fedora KDE did before Plasma Login.
dnf install -y sddm sddm-wayland-plasma
rm -rf -- "$theme"
install -d "$theme"
cp -r "$repo/src/sddm/flexoki-rams/." "$theme/"
chmod -R u=rwX,go=rX "$theme"  # the sddm user must read it, whatever the clone's umask
# The same cursor as the desktop; a copy installed by someone else is left alone.
if { [ ! -e "$cursor" ] && [ ! -L "$cursor" ]; } || { [ ! -L "$cursor" ] && [ -f "$cursor/.flexoki-rams" ]; }; then
    rm -rf -- "$cursor"
    cp -a "$repo/src/cursores/WhiteSur-cursors" "$cursor"  # -a keeps the cursor aliases as links
    chmod -R u=rwX,go=rX "$cursor"
    touch "$cursor/.flexoki-rams"
fi
install -Dm644 /dev/stdin "$conf" <<'EOF'
# Installed by Flexoki-Rams scripts/instalar-tela-de-login.sh
[Theme]
Current=flexoki-rams
CursorTheme=WhiteSur-cursors
CursorSize=24
EOF
# --force re-points display-manager.service in one step; then Plasma Login is only switched off.
systemctl enable --force sddm.service
systemctl disable plasmalogin.service || true
echo "SDDM with the Flexoki-Rams theme starts at the next boot."
echo "To undo: sudo $0 --remover"

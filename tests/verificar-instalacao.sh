#!/bin/bash
# Run install.sh (twice) and uninstall.sh in a throwaway HOME and check the round trip:
#   - the files and settings the installer promises are there, and a backup of the seeded settings exists;
#   - after the user applies the Global Theme and uninstall.sh runs, every setting is back to what the seed had
#     and no Flexoki-Rams file is left in the data and config folders;
#   - the real HOME's settings were not touched.
# Runs inside its own D-Bus session, so gdbus/kwriteconfig6 calls cannot reach the real Plasma.
#   tests/verificar-instalacao.sh
# Builds the decoration, style and (if its build tools are there) the dock into build/ and installs into the fake HOME.
# shellcheck disable=SC2015 # ok/bad always succeed, so "A && ok || bad" is a plain if-else here
set -u
repo=$(cd "$(dirname "$0")/.." && pwd)

if [ -z "${FLEXOKI_TESTE_INTERNO:-}" ]; then
    # shellcheck source=tests/ajudantes-de-teste.sh
    . "$repo/tests/ajudantes-de-teste.sh"
    marcar_processos
    export FLEXOKI_TESTE_INTERNO=1 REAL_HOME=$HOME
    real_before=$(cd "$HOME/.config" 2>/dev/null && sha256sum kdeglobals kwinrc kcminputrc plasmarc gtk-3.0/gtk.css gtk-4.0/gtk.css 2>/dev/null)
    dbus-run-session -- "$0" "$@"
    status=$?
    matar_marcados
    real_after=$(cd "$HOME/.config" 2>/dev/null && sha256sum kdeglobals kwinrc kcminputrc plasmarc gtk-3.0/gtk.css gtk-4.0/gtk.css 2>/dev/null)
    [ "$real_before" = "$real_after" ] || { echo "FAIL: the real ~/.config settings changed"; status=1; }
    exit $status
fi

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HOME=$tmp/home XDG_CONFIG_HOME=$tmp/home/.config XDG_DATA_HOME=$tmp/home/.local/share \
    XDG_CACHE_HOME=$tmp/home/.cache XDG_STATE_HOME=$tmp/home/.local/state
unset WAYLAND_DISPLAY DISPLAY
mkdir -p "$XDG_CONFIG_HOME" "$XDG_DATA_HOME" "$XDG_CACHE_HOME" "$XDG_STATE_HOME"

fail=0
ok() { echo "ok: $1"; }
bad() { echo "FAIL: $1"; fail=1; }
kr() { kreadconfig6 --file "$1" --group "$2" --key "$3"; }

# The settings of a user who has not met Flexoki-Rams: Breeze everywhere, an icon theme of their own.
kwriteconfig6 --file kdeglobals --group KDE --key widgetStyle Breeze
kwriteconfig6 --file kdeglobals --group General --key ColorScheme BreezeDark
kwriteconfig6 --file kdeglobals --group Icons --key Theme Papirus
# A stand-in for it, with one folder of its own and one that only the theme it inherits has.
for theme in Papirus Papirus-Mae; do
    mkdir -p "$XDG_DATA_HOME/icons/$theme/48x48/places"
    printf '[Icon Theme]\nName=%s\nInherits=Papirus-Mae,hicolor\nDirectories=48x48/places,\n\n[48x48/places]\nSize=48\nType=Fixed\n' $theme \
        > "$XDG_DATA_HOME/icons/$theme/index.theme"
done
cp /usr/share/icons/breeze/places/32/folder-git.svg "$XDG_DATA_HOME/icons/Papirus/48x48/places/folder-new.svg"
cp /usr/share/icons/breeze/places/32/folder-git.svg "$XDG_DATA_HOME/icons/Papirus-Mae/48x48/places/folder-so-da-mae.svg"
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library org.kde.breeze
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme Breeze
kwriteconfig6 --file kcminputrc --group Mouse --key cursorTheme breeze_cursors
kwriteconfig6 --file plasmarc --group Theme --key name default
echo "[Containments][1]" > "$XDG_CONFIG_HOME/plasma-org.kde.plasma.desktop-appletsrc"
# What kde-gtk-config writes: one import line, no final newline.
for v in 3 4; do mkdir -p "$XDG_CONFIG_HOME/gtk-$v.0"; printf "@import 'colors.css';" > "$XDG_CONFIG_HOME/gtk-$v.0/gtk.css"; done
cp -r "$XDG_CONFIG_HOME" "$tmp/seed"

log=$tmp/instalacao.log
"$repo/install.sh" > "$log" 2>&1 || { tail -15 "$log"; bad "install.sh failed"; exit 1; }
ok "install.sh ran"
"$repo/install.sh" >> "$log" 2>&1 || { tail -15 "$log"; bad "second install.sh (upgrade) failed"; exit 1; }
ok "install.sh ran again (upgrade)"

d=$XDG_DATA_HOME
for f in "$HOME/.local/lib64/plugins/styles/flexokirams6.so" \
    "$HOME/.local/lib64/plugins/org.kde.kdecoration3/org.pvca.flexokirams.so" \
    "$d/color-schemes/FlexokiRamsDark.colors" "$d/color-schemes/FlexokiRamsLight.colors" \
    "$d/konsole/FlexokiRamsDark.colorscheme" "$d/org.kde.syntax-highlighting/themes/FlexokiRamsDark.theme" "$d/org.kde.syntax-highlighting/themes/FlexokiRamsLight.theme" "$d/wallpapers/FlexokiRams/metadata.json" "$d/wallpapers/FlexokiRams/contents/images/2560x1440.jpg" "$d/wallpapers/FlexokiRams/contents/images_dark/2560x1440.jpg" "$d/icons/flexoki-rams/index.theme" "$d/icons/flexoki-rams-dark/index.theme" "$d/icons/WhiteSur-cursors/.flexoki-rams" \
    "$d/plasma/desktoptheme/flexoki-rams/metadata.json" \
    "$d/plasma/look-and-feel/org.pvca.flexoki-rams-dark.desktop/metadata.json" \
    "$d/plasma/look-and-feel/org.pvca.flexoki-rams-light.desktop/metadata.json" \
    "$XDG_CONFIG_HOME/plasma-workspace/env/flexoki-rams.sh" "$XDG_CONFIG_HOME/autostart/flexoki-rams-dock-check.desktop" \
    "$d/flexoki-rams/breeze-versoes" "$d/flexoki-rams/versao-das-dependencias.sh" "$d/flexoki-rams/backup-original"; do
    [ -e "$f" ] || bad "not installed: ${f#"$HOME"/}"
done
backup=$(cat "$d/flexoki-rams/backup-original")
[ "$(find "$HOME" -maxdepth 1 -name "tema-backup-*" | wc -l)" = 2 ] || bad "expected one backup folder per install.sh run"
for f in kdeglobals kwinrc kcminputrc plasmarc plasma-org.kde.plasma.desktop-appletsrc; do
    # kwriteconfig6 does not write a value equal to the default, so a seeded file can be absent: then the backup must be too.
    if [ -f "$tmp/seed/$f" ]; then
        cmp -s "$tmp/seed/$f" "$backup/$f" || { bad "backup of $f differs from the settings before install.sh"; diff "$tmp/seed/$f" "$backup/$f" | head -8; }
    else
        [ ! -e "$backup/$f" ] || bad "backup has $f although the seed did not"
    fi
done
[ "$(kr kdeglobals Icons FlexokiRamsInherits)" = Papirus ] && ok "icon theme the user had is remembered" || bad "icon theme not remembered"
grep -q '^Inherits=Papirus,breeze,hicolor' "$d/icons/flexoki-rams/index.theme" && ok "icons inherit the user's theme" || bad "icons do not inherit Papirus"
# --sem-icones-de-apps: symbols stay, app tiles go, the user's theme still serves those names; a plain run brings them back.
[ -d "$d/icons/flexoki-rams/apps" ] && ok "a plain install has the app tiles" || bad "a plain install lost the app tiles"
"$repo/install.sh" --sem-icones-de-apps >> "$log" 2>&1 || bad "install.sh --sem-icones-de-apps failed"
i=$d/icons/flexoki-rams
{ [ ! -e "$i/apps" ] && [ ! -e "$i/apps-symbolic" ] && [ ! -e "$i/places-color" ] && [ ! -e "$i/places-small" ] && [ ! -e "$i/mimetypes-color" ] && [ ! -e "$i/mimetypes-small" ] && [ ! -e "$i/preferences-color" ] && [ ! -e "$i/preferences-small" ] && [ ! -e "$i/devices-color" ] && [ ! -e "$i/devices-small" ] && [ ! -e "$i/emblems" ] && ! grep -q 'apps\|places-color\|places-small\|mimetypes\|preferences-\|devices-color\|devices-small\|emblems\|neighbours' "$i/index.theme" \
    && [ -d "$i/actions" ] && grep -q '^Inherits=Papirus,breeze,hicolor' "$i/index.theme"; } \
    && ok "--sem-icones-de-apps drops the app tiles and the blue folders, keeps the symbols and the user's theme" || bad "--sem-icones-de-apps left app tiles or blue folders, or lost the symbols"
grep -qx 'Directories=actions/scalable,categories/scalable,devices/scalable,places/scalable,status/scalable' "$i/index.theme" \
    && grep -qx '\[places/scalable\]' "$i/index.theme" && grep -qx '\[status/scalable\]' "$i/index.theme" \
    && [ ! -e "$i-dark" ] && ! grep -rqx 'Theme=flexoki-rams-dark' "$d/plasma/look-and-feel" \
    && ok "index.theme keeps the symbol sections only" || bad "index.theme Directories or sections are wrong after --sem-icones-de-apps"
n=0
for t in folder-documents folder-download folder-music folder-pictures folder-videos inode-directory; do
    [ -f "$i/places/scalable/$t-symbolic.svg" ] && n=$((n + 1))
done
[ "$n" = 6 ] && ok "the six folder line twins moved to places" || bad "folder line twins missing under places ($n of 6)"
"$repo/install.sh" --opcao-invalida > "$tmp/opcao-invalida.log" 2>&1; rc=$?
{ [ "$rc" = 2 ] && grep -q '^usage:' "$tmp/opcao-invalida.log"; } && ok "an unknown option exits 2 with usage" || bad "an unknown option did not exit 2 with usage (exit $rc)"
"$repo/install.sh" >> "$log" 2>&1 || bad "install.sh failed after --sem-icones-de-apps"
{ [ -d "$i/apps" ] && [ -d "$i/places-color" ] && [ -d "$i/mimetypes-color" ] && [ -d "$i/mimetypes-small" ] && [ -d "$i-dark/apps" ] && grep -qx Theme=flexoki-rams-dark "$d/plasma/look-and-feel/org.pvca.flexoki-rams-dark.desktop/contents/defaults"; } && ok "a plain install after the option brings the app tiles and blue folders back" || bad "app tiles or blue folders did not come back"
laf=$d/plasma/look-and-feel layout=contents/layouts/org.kde.plasma.desktop-layout.js
cmp -s "$laf/org.pvca.flexoki-rams-dark.desktop/$layout" "$laf/org.pvca.flexoki-rams-light.desktop/$layout" \
    && ok "both Global Themes lay out the same panels" || bad "the dark and light Global Themes have different panel layouts"
grep -q '^widgetStyle=FlexokiRams' "$d/plasma/look-and-feel/org.pvca.flexoki-rams-dark.desktop/contents/defaults" \
    && ok "Global Theme selects the Flexoki-Rams style" || bad "Global Theme does not select the style (build failed?)"

for v in 3 4; do
    gtk=$XDG_CONFIG_HOME/gtk-$v.0
    [ -f "$gtk/flexoki-rams.css" ] || bad "GTK $v: flexoki-rams.css not installed"
    [ "$(sed -n 1p "$gtk/gtk.css")" = "@import 'colors.css';" ] || bad "GTK $v: the colors.css import is no longer first"
    [ "$(grep -cxF "@import 'flexoki-rams.css';" "$gtk/gtk.css")" = 1 ] || bad "GTK $v: our import is missing or repeated after two installs"
    [ "$(cat "$backup/gtk-$v.0/gtk.css")" = "@import 'colors.css';" ] || bad "GTK $v: gtk.css not backed up"
done
ok "GTK 3 and 4: file installed, import added once after colors.css, gtk.css backed up"

# The user deletes the original backup folder: the pointer must then move to one that exists.
rm -rf "$backup"
"$repo/install.sh" >> "$log" 2>&1 || bad "install.sh failed after the original backup was deleted"
backup=$(cat "$d/flexoki-rams/backup-original")
[ -d "$backup" ] && ok "backup pointer moved to a folder that exists" || bad "backup-original points to a folder that is gone"
[ "$(find "$HOME" -maxdepth 1 -name "tema-backup-*" | wc -l)" = 1 ] && ok "a run that changes nothing reuses the last backup instead of adding one" || bad "an identical run added another backup folder"
# Ours must not answer for the names that start like them. Asked of KIconLoader itself, name by name, after a run that
# found our own theme active.
for theme in flexoki-rams flexoki-rams-dark; do
    kwriteconfig6 --file kdeglobals --group Icons --key Theme "$theme"
    "$repo/install.sh" >> "$log" 2>&1 || bad "install.sh failed with $theme active"
    grep -q '^Inherits=Papirus,breeze,hicolor' "$i/index.theme" && ok "a run with $theme active keeps the user's icon theme" || bad "a run with $theme active lost the user's icon theme"
done
for theme in flexoki-rams-dark flexoki-rams; do
    kwriteconfig6 --file kdeglobals --group Icons --key Theme "$theme"
    own=$(find "$d/icons/$theme"/{apps,places-color,mimetypes-color,preferences-color,devices-color,emblems}/ -name '*.*' -printf '%f\n' 2> /dev/null | sed 's/\.[^.]*$//' | sort -u | sed 's/[.+]/\\&/g' | paste -sd '|')
    names=$({ find /usr/share/icons/breeze -name '*.svg' -printf '%f\n'; echo folder-so-da-mae.svg; } | sed 's/\.svg$//' | sort -u | grep -E "^($own)-")
    # shellcheck disable=SC2016 # $1 belongs to the inner shell
    hidden=$(QT_QPA_PLATFORM=offscreen xargs -P4 -I{} sh -c 'p=$(kiconfinder6 "$1" 2> /dev/null); n=${p##*/}; [ "${n%.*}" = "$1" ] || echo "$1: $p"' _ {} <<< "$names")
    { [ -n "$names" ] && [ -z "$hidden" ]; } && ok "$theme: $(wc -l <<< "$names") names that start like ours keep their own drawings" || bad "$theme: names that start like ours lost their drawings: ${hidden:0:300}"
    [[ "$(QT_QPA_PLATFORM=offscreen kiconfinder6 org.kde.dolphin 2> /dev/null)" = */"$theme"/apps/* ]] && ok "$theme: Dolphin's icon is its own" || bad "$theme: Dolphin's icon comes from elsewhere"
done
[[ "$(QT_QPA_PLATFORM=offscreen kiconfinder6 application-pdf 2> /dev/null)" = */mimetypes-color/* ]] && ok "a file type gets its sheet" || bad "application-pdf does not come from the file sheets"
[[ "$(QT_QPA_PLATFORM=offscreen kiconfinder6 inode-directory 2> /dev/null)" = */places-color/* ]] && ok "a folder stays a folder" || bad "inode-directory does not come from the blue folders"
[[ "$(QT_QPA_PLATFORM=offscreen kiconfinder6 folder-new 2> /dev/null)" = */neighbours/Papirus/* ]] && ok "the user's theme comes before Breeze" || bad "folder-new does not come from the user's theme"
for pair in preferences-desktop-mouse:preferences-color computer:devices-color emblem-error:emblems document-save:actions; do
    [[ "$(QT_QPA_PLATFORM=offscreen kiconfinder6 "${pair%:*}" 2> /dev/null)" = */flexoki-rams/"${pair#*:}"/* ]] && ok "${pair%:*} comes from ${pair#*:}" || bad "${pair%:*} does not come from ${pair#*:}"
done
for dir in plasmoids/org.pvca.flexokiappname layout-templates/org.pvca.flexokirams.islands; do
    [ -f "$d/plasma/$dir/metadata.json" ] && ok "installed $dir" || bad "install.sh did not install $dir"
done
[[ "$(QT_QPA_PLATFORM=offscreen kiconfinder6 start-here-flexoki-rams-symbolic 2> /dev/null)" = */flexoki-rams/actions/* ]] && ok "the launcher mark is the theme's" || bad "the launcher mark does not come from the theme"
# A dark desktop that drops the app icons must not stay on the theme that goes away with them.
kwriteconfig6 --file kdeglobals --group Icons --key Theme flexoki-rams-dark
"$repo/install.sh" --sem-icones-de-apps >> "$log" 2>&1 || bad "install.sh --sem-icones-de-apps failed on a dark desktop"
[ "$(kr kdeglobals Icons Theme)" = flexoki-rams ] && ok "--sem-icones-de-apps moves a dark desktop to the icon theme that stays" || bad "--sem-icones-de-apps left the desktop on an icon theme it removed"
"$repo/install.sh" >> "$log" 2>&1 || bad "install.sh failed after dropping the app icons on a dark desktop"
# A dotfiles tool (stow, chezmoi) keeps gtk.css as a symlink: uninstall must not replace the link with a file.
mkdir "$tmp/dotfiles"
mv "$XDG_CONFIG_HOME/gtk-3.0/gtk.css" "$tmp/dotfiles/gtk3.css"
ln -s "$tmp/dotfiles/gtk3.css" "$XDG_CONFIG_HOME/gtk-3.0/gtk.css"

# What the user does next: apply the theme (here by hand, as plasma-apply-lookandfeel needs a Plasma session).
kwriteconfig6 --file kdeglobals --group KDE --key widgetStyle FlexokiRams
kwriteconfig6 --file kdeglobals --group General --key ColorScheme FlexokiRamsDark
kwriteconfig6 --file kdeglobals --group Icons --key Theme flexoki-rams-dark
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library org.pvca.flexokirams
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme FlexokiRams
kwriteconfig6 --file kcminputrc --group Mouse --key cursorTheme WhiteSur-cursors
kwriteconfig6 --file plasmarc --group Theme --key name flexoki-rams

"$repo/uninstall.sh" > "$tmp/remocao.log" 2>&1 || { tail -15 "$tmp/remocao.log"; bad "uninstall.sh failed"; }
ok "uninstall.sh ran"

want() { # file group key expected
    [ "$(kr "$1" "$2" "$3")" = "$4" ] && ok "$3 is back to $4" || bad "$3 is '$(kr "$1" "$2" "$3")', expected '$4'"
}
want kdeglobals KDE widgetStyle Breeze
want kdeglobals Icons Theme Papirus
want kwinrc org.kde.kdecoration2 library org.kde.breeze
want kwinrc org.kde.kdecoration2 theme Breeze
want kcminputrc Mouse cursorTheme breeze_cursors
[ -z "$(kr kdeglobals Icons FlexokiRamsInherits)" ] || bad "FlexokiRamsInherits left in kdeglobals"
[ -z "$(kr kdeglobals KDE DefaultDarkLookAndFeel)" ] || bad "DefaultDarkLookAndFeel left in kdeglobals"

for v in 3 4; do
    [ "$(cat "$XDG_CONFIG_HOME/gtk-$v.0/gtk.css")" = "@import 'colors.css';" ] || bad "GTK $v: gtk.css is not back to what kde-gtk-config wrote"
done
[ -L "$XDG_CONFIG_HOME/gtk-3.0/gtk.css" ] && ok "a symlinked gtk.css is still a symlink" || bad "uninstall.sh replaced the symlinked gtk.css with a file"
ok "GTK 3 and 4: gtk.css is back to kde-gtk-config's own line"
left=$(find "$HOME" -path "$backup" -prune -o -iname '*flexoki*' -print 2>/dev/null)
[ -z "$left" ] && ok "no Flexoki-Rams file left in the fake HOME (the backup folder stays on purpose)" || { echo "$left"; bad "files left after uninstall.sh"; }
[ -d "$backup" ] && ok "the backup is kept for the user" || bad "the backup folder was removed"
exit $fail

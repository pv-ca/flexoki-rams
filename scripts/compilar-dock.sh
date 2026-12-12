#!/usr/bin/env bash
# Build the dock's task manager backend (src/plasma/plasmoids/org.pvca.flexokidock/native)
# and copy the QML module into <out-dir>, with a plasma-version stamp: the module links
# Plasma's versioned libraries, so it must be rebuilt when Plasma is upgraded.
# Usage: scripts/compilar-dock.sh <out-dir>   (honors CMAKE_PREFIX_PATH for user-level devel files)
set -euo pipefail

out=${1:?usage: compilar-dock.sh <out-dir>}
repo=$(cd "$(dirname "$0")/.." && pwd)
build=$repo/build/dock

cmake -B "$build" -S "$repo/src/plasma/plasmoids/org.pvca.flexokidock/native" \
    -DCMAKE_BUILD_TYPE=Release ${CMAKE_PREFIX_PATH:+-DCMAKE_PREFIX_PATH="$CMAKE_PREFIX_PATH"} >/dev/null
cmake --build "$build" -j"$(nproc)" >/dev/null

mod=$build/org/pvca/flexokidock/backend
mkdir -p "$out"
cp "$mod/qmldir" "$mod/libflexokidockbackend.so" "$mod/flexokidockbackend.qmltypes" "$out/"
QT_QPA_PLATFORM=offscreen plasmashell --version > "$out/plasma-version" # offscreen: works from a TTY too

#!/usr/bin/env bash
# Build the modified Breeze (src/breeze-modificado: window decoration and application style)
# and install it under <prefix> (for a user: ~/.local). Qt finds the plugins only when
# <prefix>/lib64/plugins is in QT_PLUGIN_PATH; install.sh sets that for the Plasma session.
# Usage: scripts/compilar-breeze.sh <prefix>   (honors CMAKE_PREFIX_PATH and QT_ADDITIONAL_PACKAGES_PREFIX_PATH)
set -euo pipefail

prefix=${1:?usage: compilar-breeze.sh <prefix>}
repo=$(cd "$(dirname "$0")/.." && pwd)
build=$repo/build/breeze

cmake -B "$build" -S "$repo/src/breeze-modificado" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF \
    -DCMAKE_INSTALL_PREFIX="$prefix" -DKDE_INSTALL_QTPLUGINDIR=lib64/plugins \
    ${CMAKE_PREFIX_PATH:+-DCMAKE_PREFIX_PATH="$CMAKE_PREFIX_PATH"} \
    ${CMAKE_PREFIX_PATH:+-DQT_ADDITIONAL_PACKAGES_PREFIX_PATH="$CMAKE_PREFIX_PATH"} >/dev/null
cmake --build "$build" -j"$(nproc)" >/dev/null
cmake --install "$build" >/dev/null

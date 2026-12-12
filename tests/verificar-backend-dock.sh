#!/usr/bin/env bash
# Build the dock backend and check the QML module is complete and all its libraries resolve.
# Fails when a copied plasma-desktop file is missing, the CMake build breaks, or a Plasma
# upgrade changed a library the module links. Usage: tests/verificar-backend-dock.sh
set -euo pipefail

repo=$(cd "$(dirname "$0")/.." && pwd)
out=$(mktemp -d)
trap 'rm -rf "${out:?}"' EXIT

"$repo/scripts/compilar-dock.sh" "$out"

for f in qmldir libflexokidockbackend.so flexokidockbackend.qmltypes plasma-version; do
    [ -s "$out/$f" ] || { echo "FAIL: missing $f" >&2; exit 1; }
done
grep -q '^module org.pvca.flexokidock.backend$' "$out/qmldir" || { echo "FAIL: wrong module name in qmldir" >&2; exit 1; }
libs=$(ldd "$out/libflexokidockbackend.so") # captured: grep -q in a pipe could hide a match under pipefail
if grep 'not found' <<<"$libs" >&2; then
    echo "FAIL: unresolved libraries" >&2; exit 1
fi
echo "OK: dock backend builds and links ($(cat "$out/plasma-version"))"

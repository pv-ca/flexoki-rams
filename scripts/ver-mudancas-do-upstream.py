#!/usr/bin/env python3
"""Show what the installed Plasma changed under the files this repository generates from Breeze.

Run it after a Plasma update, before touching anything. It regenerates, into a temporary folder, the Plasma Style frames
(scripts/gerar-molduras.py) and the Plasma Style tray icons (scripts/gerar-icones.py, write_style_icons) from the Breeze
that is installed now, and lists every file whose content differs from the committed one (gzip bytes are ignored). It
also prints the Plasma version now against the Breeze version the window decoration and style were forked from
(src/breeze-modificado/README.md): that fork is not regenerated, so a newer Plasma means diffing it by hand, as the
README there says.

Exit 0: nothing generated would change. Exit 1: the listed files would change; read the diff, then run the generator.
Usage: scripts/ver-mudancas-do-upstream.py [breeze_dir]
"""
import gzip
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BREEZE = Path(sys.argv[1] if len(sys.argv) > 1 else "/usr/share/plasma/desktoptheme/default")
STYLE = REPO / "src/plasma/desktoptheme/flexoki-rams"


def plain(path):
    return gzip.decompress(path.read_bytes()) if path.suffix == ".svgz" else path.read_bytes()


def differing(fresh_root, committed_root):
    out = []
    for f in sorted(fresh_root.rglob("*.svg*")):
        rel = f.relative_to(fresh_root)
        old = committed_root / rel
        if not old.exists():
            out.append(f"{rel}: not in the repository")
        elif plain(f) != plain(old):
            out.append(f"{rel}: differs")
    return out


def main():
    forked = re.search(r"Breeze (\d+(?:\.\d+)+)", (REPO / "src/breeze-modificado/README.md").read_text())
    now = subprocess.run(["plasmashell", "--version"], capture_output=True, text=True,
                         env=dict(os.environ, QT_QPA_PLATFORM="offscreen")).stdout.strip() if shutil.which("plasmashell") else ""
    print(f"Plasma now: {now or 'unknown'}; window decoration and style forked from Breeze {forked and forked[1]}")
    changed = []
    with tempfile.TemporaryDirectory() as tmp:
        frames = Path(tmp) / "molduras"
        subprocess.run([sys.executable, str(REPO / "scripts/gerar-molduras.py"), str(BREEZE), str(frames)],
                       check=True, capture_output=True)
        changed += [f"{c}" for c in differing(frames, STYLE)]
        spec = importlib.util.spec_from_file_location("gerar_icones", REPO / "scripts/gerar-icones.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.BREEZE_STYLE_ICONS = str(BREEZE / "icons")
        mod.STYLE_ICONS = str(Path(tmp) / "icones")
        mod.write_style_icons()
        changed += [f"icons/{c}" for c in differing(Path(tmp) / "icones", STYLE / "icons")]
    print("\n".join(changed) if changed else f"ok: nothing generated from {BREEZE} would change")
    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main())

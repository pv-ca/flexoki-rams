#!/usr/bin/env python3
"""Check that Qt can create the FlexokiRams widget style from the built plugin.

  tests/verificar-estilo.py <prefix>     the prefix scripts/compilar-breeze.sh installed into

The plugin once shipped answering only to the key "breeze", so Qt got nothing for "FlexokiRams" and every app silently
fell back to Breeze. Without this check, the style looks installed while Breeze draws everything.
"""
import os
import sys
from pathlib import Path

prefix = Path(sys.argv[1]).resolve()
plugin = prefix / "lib64/plugins/styles/flexokirams6.so"
assert plugin.is_file(), f"{plugin} is missing: build it with scripts/compilar-breeze.sh {prefix}"

os.environ["QT_PLUGIN_PATH"] = str(plugin.parent.parent)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtWidgets import QApplication, QStyleFactory  # noqa: E402  (after the environment is set)

app = QApplication([])
assert "FlexokiRams" in QStyleFactory.keys(), f"Qt does not list FlexokiRams: {QStyleFactory.keys()}"
for key in ("FlexokiRams", "flexokirams"):
    assert QStyleFactory.create(key) is not None, f"QStyleFactory.create({key!r}) returned nothing"
print("ok: Qt creates the FlexokiRams style from", plugin)

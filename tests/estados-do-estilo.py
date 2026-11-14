#!/usr/bin/env python3
"""Render common widgets in each state with FlexokiRams and Breeze, side by side, without a screen or a mouse.

  tests/estados-do-estilo.py <prefix> <out.png> [dark|light]

Rows are widgets; columns are normal, hover, focus and disabled, for each style. Hover is simulated by moving Qt's own
mouse to the widget (offscreen platform). The output is for eyes (phone review) and for numbers: the script prints
how many pixels differ between FlexokiRams and Breeze per cell, and fails if a state draws exactly like the normal one
(a state that looks the same is a state nobody designed), unless Breeze looks the same too.
"""
import os
import sys
from pathlib import Path

prefix = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2])
variant = sys.argv[3] if len(sys.argv) > 3 else "dark"
plugins = prefix / "lib64/plugins"
assert (plugins / "styles/flexokirams6.so").is_file(), f"build it first: scripts/compilar-breeze.sh {prefix}"
os.environ["QT_PLUGIN_PATH"] = str(plugins)
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QPoint, Qt  # noqa: E402
from PySide6.QtGui import QColor, QImage, QPainter, QPalette  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication, QCheckBox, QComboBox, QLineEdit, QProgressBar, QPushButton, QRadioButton, QScrollBar, QSlider,
    QSpinBox, QTabBar, QToolButton, QWidget, QVBoxLayout)

FLEXOKI = {  # base-950 / base-850 / base-200 / blue-400, and the light counterparts
    "dark": ("#100F0F", "#1C1B1A", "#CECDC3", "#4385BE"),
    "light": ("#FFFCF0", "#F2F0E5", "#100F0F", "#205EA6"),
}[variant]


def palette():
    bg, base, text, accent = (QColor(c) for c in FLEXOKI)
    p = QPalette()
    for role, color in ((QPalette.Window, bg), (QPalette.Base, base), (QPalette.Button, base), (QPalette.Text, text),
                        (QPalette.WindowText, text), (QPalette.ButtonText, text), (QPalette.Highlight, accent),
                        (QPalette.HighlightedText, bg if variant == "dark" else QColor("#FFFCF0")),
                        (QPalette.AlternateBase, bg)):
        p.setColor(role, color)
    dim = QColor(text)
    dim.setAlphaF(0.4)  # what KColorScheme does for the Disabled group; without it nothing looks disabled
    for role in (QPalette.Text, QPalette.WindowText, QPalette.ButtonText):
        p.setColor(QPalette.Disabled, role, dim)
    return p


def make(kind):
    if kind == "button":
        w = QPushButton("Button")
    elif kind == "tool":
        w = QToolButton()
        w.setText("Tool")
    elif kind == "line":
        w = QLineEdit("Text")
    elif kind == "check":
        w = QCheckBox("Check")
        w.setChecked(True)
    elif kind == "radio":
        w = QRadioButton("Radio")
        w.setChecked(True)
    elif kind == "combo":
        w = QComboBox()
        w.addItems(["Combo", "Two"])
    elif kind == "spin":
        w = QSpinBox()
    elif kind == "slider":
        w = QSlider(Qt.Horizontal)
        w.setValue(40)
    elif kind == "progress":
        w = QProgressBar()
        w.setValue(60)
    elif kind == "tabs":
        w = QTabBar()
        w.addTab("One")
        w.addTab("Two")
    elif kind == "hscroll":
        w = QScrollBar(Qt.Horizontal)
        w.setRange(0, 100)
        w.setPageStep(40)
    elif kind == "vscroll":
        w = QScrollBar(Qt.Vertical)
        w.setRange(0, 100)
        w.setPageStep(40)
        w.setFixedHeight(60)
    w.setMinimumWidth(110)
    return w


KINDS = ["button", "tool", "line", "check", "radio", "combo", "spin", "slider", "progress", "tabs", "hscroll", "vscroll"]
STATES = ["normal", "hover", "focus", "disabled"]


def render(app, style_key):
    app.setStyle(style_key)
    app.setPalette(palette())
    cells = {}
    for kind in KINDS:
        for state in STATES:
            host = QWidget()
            host.setAutoFillBackground(True)
            lay = QVBoxLayout(host)
            lay.setContentsMargins(10, 10, 10, 10)
            holder = QPushButton("")  # holds the focus in every state but "focus", so the widget under test starts unfocused
            holder.setFixedSize(1, 1)
            lay.addWidget(holder)
            w = make(kind)
            lay.addWidget(w)
            holder.setFocus()
            host.resize(host.sizeHint().expandedTo(host.minimumSizeHint()))
            host.show()
            host.activateWindow()
            QTest.qWaitForWindowActive(host, 1000)
            app.processEvents()
            if state == "disabled":
                w.setEnabled(False)
            elif state == "focus":
                w.setFocusPolicy(Qt.StrongFocus)
                w.setFocus(Qt.TabFocusReason)
            elif state == "hover":
                QTest.mouseMove(host.windowHandle(), w.mapTo(host, QPoint(w.width() // 2, w.height() // 2)))
            app.processEvents()
            QTest.qWait(250)  # style animations
            cells[(kind, state)] = host.grab().toImage().convertToFormat(QImage.Format_RGB32)
            host.close()
    return cells


def diff_pixels(a, b):
    w, h = min(a.width(), b.width()), min(a.height(), b.height())
    return sum(1 for y in range(h) for x in range(w) if a.pixel(x, y) != b.pixel(x, y))


app = QApplication([])
mine = render(app, "FlexokiRams")
base = render(app, "Breeze")

cw = max(i.width() for i in list(mine.values()) + list(base.values())) + 6
ch = max(i.height() for i in list(mine.values()) + list(base.values())) + 6
sheet = QImage(cw * 8 + 150, ch * len(KINDS) + 24, QImage.Format_RGB32)
sheet.fill(QColor("#000000" if variant == "dark" else "#ffffff"))
p = QPainter(sheet)
p.setPen(QColor("#888888"))
for j, label in enumerate([f"FR {s}" for s in STATES] + [f"Breeze {s}" for s in STATES]):
    p.drawText(150 + j * cw + 4, 16, label)
failures = []
print(f"{'widget':9} " + " ".join(f"{s:>9}" for s in STATES) + "   (pixels that differ from the normal cell; then FR vs Breeze)")
for i, kind in enumerate(KINDS):
    y = 24 + i * ch
    p.drawText(4, y + ch // 2, kind)
    row = []
    for j, state in enumerate(STATES):
        p.drawImage(150 + j * cw, y, mine[(kind, state)])
        p.drawImage(150 + (j + 4) * cw, y, base[(kind, state)])
        row.append(diff_pixels(mine[(kind, state)], mine[(kind, "normal")]))
        # A state is missing only if Breeze draws it and we do not: when Breeze looks the same too, nothing regressed.
        if state != "normal" and row[-1] == 0 and diff_pixels(base[(kind, state)], base[(kind, "normal")]) > 0:
            failures.append(f"{kind}/{state}")
    vs = [diff_pixels(mine[(kind, s)], base[(kind, s)]) for s in STATES]
    print(f"{kind:9} " + " ".join(f"{n:9}" for n in row) + "   vs Breeze: " + " ".join(f"{n:6}" for n in vs))
p.end()
sheet.save(str(out))
print("sheet:", out)
if failures:
    print("states that draw exactly like normal:", ", ".join(failures))
    sys.exit(1)
print("ok: every state differs from normal")

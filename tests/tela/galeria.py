"""One window with the common Qt widgets, enabled beside disabled, drawn by the session's own style.

Prints one JSON line: {name: [[x, y, w, h] enabled, [x, y, w, h] disabled]}, in window coordinates.
"""
import json, sys
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QGridLayout, QLineEdit, QProgressBar, QPushButton,
                               QRadioButton, QSlider, QSpinBox, QWidget)


def made(widget, **values):
    for name, value in values.items():
        getattr(widget, "set" + name)(value)
    return widget


def combo():
    c = QComboBox()
    c.addItems(["Um", "Dois"])
    return c


WIDGETS = {
    "campo": lambda: QLineEdit("Texto"),
    "campo-vazio": lambda: made(QLineEdit(), PlaceholderText="Procurar"),
    "numero": QSpinBox,
    "lista": combo,
    "botao": lambda: QPushButton("Cancelar"),
    "caixa": lambda: QCheckBox("Caixa"),
    "caixa-marcada": lambda: made(QCheckBox("Caixa"), Checked=True),
    "opcao": lambda: QRadioButton("Opção"),
    "regua": lambda: made(QSlider(Qt.Orientation.Horizontal), Value=40),
    "barra": lambda: made(QProgressBar(), Value=40),
}

app = QApplication(sys.argv)
window = QWidget()
window.setWindowTitle("Galeria")
grid = QGridLayout(window)
pairs = {}
for row, (name, make) in enumerate(WIDGETS.items()):
    pairs[name] = [make(), make()]
    pairs[name][1].setEnabled(False)
    for column, widget in enumerate(pairs[name]):
        grid.addWidget(widget, row, column)
window.resize(520, 480)
window.show()


def report():
    def rect(w):
        p = w.mapTo(window, QPoint(0, 0))
        return [p.x(), p.y(), w.width(), w.height()]
    print(json.dumps({name: [rect(w) for w in pair] for name, pair in pairs.items()}), flush=True)


QTimer.singleShot(1500, report)
app.exec()

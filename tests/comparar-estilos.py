#!/usr/bin/env python3
"""Measure how far the FlexokiRams application style is from Darkly, widget by widget, with the theme's real colors.

  tests/comparar-estilos.py <prefix> <out-dir> [dark|light] [--contra Darkly] [cell ...]

<prefix> holds the built style (scripts/compilar-breeze.sh <prefix>). Both styles draw the same widgets offscreen, in the
same process and through KDE's platform theme, in a throwaway HOME whose kdeglobals is the theme's color scheme. For
each cell: the size each style asks for, the share of pixels a person could tell apart (OKLab distance over 2) and the
worst one. Writes <out-dir>/<variant>.png with FlexokiRams, the other style and the difference in each row.
QT_SCALE_FACTOR=1.25 compares them on a scaled screen.
"""
import importlib.util, os, shutil, sys, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
args = sys.argv[1:]
other = args.pop(args.index("--contra") + 1) if "--contra" in args else "Darkly"
args = [a for a in args if a != "--contra"]
prefix, out = Path(args[0]).resolve(), Path(args[1])
variant = args[2] if len(args) > 2 else "dark"
only = args[3:]
if "COMPARAR_HOME" not in os.environ:  # start over with a clean environment, so nothing of the live session leaks in
    home = tempfile.mkdtemp()
    try:
        config = Path(home, ".config")
        config.mkdir()
        shutil.copy(REPO / f"src/color-schemes/FlexokiRams{variant.title()}.colors", config / "kdeglobals")
        env = {"HOME": home, "COMPARAR_HOME": home, "PATH": os.environ["PATH"], "LANG": "C.UTF-8", "QT_QPA_PLATFORM": "offscreen",
               "QT_QPA_PLATFORMTHEME": "kde", "XDG_CURRENT_DESKTOP": "KDE", "KDE_SESSION_VERSION": "6",
               "XDG_CONFIG_DIRS": "/etc/xdg", "XDG_RUNTIME_DIR": home, "QT_PLUGIN_PATH": str(prefix / "lib64/plugins"),
               "QT_SCALE_FACTOR": os.environ.get("QT_SCALE_FACTOR", "1")}
        status = os.spawnvpe(os.P_WAIT, sys.executable, [sys.executable, *sys.argv], env)
    finally:
        shutil.rmtree(home)
    sys.exit(status)

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QAction, QEnterEvent, QHoverEvent, QImage, QKeySequence
from PySide6.QtTest import QTest
from PySide6.QtWidgets import *
from PIL import Image, ImageDraw

_spec = importlib.util.spec_from_file_location("cores", REPO / "scripts/analisar-cores.py")
cores = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cores)


def made(widget, **values):
    for name, value in values.items():
        value = value if isinstance(value, tuple) else (value,)
        getattr(widget, "set" + name)(*value)
    return widget


def filled(widget, *items):
    widget.addItems(items)
    return widget


def tabs(**values):
    w = QTabWidget()
    for name in ("One", "Two", "Three"):
        w.addTab(QWidget(), name)
    return made(w, FixedSize=(260, 90), **values)


def menu():
    w = QMenu()
    w.addSection("Section")
    w.addAction(QAction("Open", w, shortcut=QKeySequence("Ctrl+O")))
    w.addAction(QAction("Checked", w, checkable=True, checked=True))
    w.addAction(QAction("Unchecked", w, checkable=True))
    w.addAction(QAction("Disabled", w, enabled=False))
    w.addSeparator()
    w.addMenu("More").addAction("Inside")
    w.setActiveAction(w.actions()[1])
    return w


def menubar():
    w = QMenuBar()
    for name in ("File", "Edit", "View"):
        w.addMenu(name).addAction("x")
    return made(w, FixedWidth=220)


def tree():
    w = QTreeWidget()
    w.setHeaderLabels(["Name", "Size"])
    for i in range(4):
        item = QTreeWidgetItem(w, [f"Row {i}", str(i)])
        QTreeWidgetItem(item, ["Child", "0"])
    w.setCurrentItem(w.topLevelItem(1))
    w.expandItem(w.topLevelItem(0))
    return made(w, FixedSize=(240, 170), AlternatingRowColors=True)


def table():
    w = QTableWidget(3, 2)
    w.setCurrentCell(1, 0)
    return made(w, FixedSize=(260, 140))


def longlist():
    w = filled(QListWidget(), *(f"Line {i}" for i in range(20)))
    w.setCurrentRow(1)
    return made(w, FixedSize=(180, 110))


def group(**values):
    w = QGroupBox("Group")
    QVBoxLayout(w).addWidget(QCheckBox("Inside"))
    return made(w, **values)


def toolbar():
    w = QToolBar()
    style = QApplication.style()
    w.addAction(style.standardIcon(QStyle.StandardPixmap.SP_ArrowBack), "Back")
    w.addAction("Text")
    w.addAction(made(QAction("On", w), Checkable=True, Checked=True))
    w.addSeparator()
    button = made(QToolButton(), Text="Menu", Menu=QMenu(w), PopupMode=QToolButton.ToolButtonPopupMode.MenuButtonPopup)
    w.addWidget(button)
    return made(w, ToolButtonStyle=Qt.ToolButtonStyle.ToolButtonTextBesideIcon, FixedWidth=300)


def window():
    w = QMainWindow()
    w.setMenuBar(menubar())
    w.addToolBar(toolbar())
    side = QDockWidget("Side")
    side.setWidget(longlist())
    w.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, side)
    w.setCentralWidget(QPlainTextEdit("Text"))
    w.statusBar().showMessage("Ready")
    return made(w, FixedSize=(560, 300))


def bar(orientation, value=30):
    w = made(QScrollBar(orientation), Range=(0, 100), PageStep=40, Value=value)
    return made(w, FixedWidth=160) if orientation == Qt.Orientation.Horizontal else made(w, FixedHeight=110)


H, V = Qt.Orientation.Horizontal, Qt.Orientation.Vertical
FOUR = ("normal", "hover", "focus", "disabled")
def proxied(widget):
    """Focused through another widget, like the buttons of Kate's status bar."""
    widget.setFocusProxy(made(QLineEdit(widget), FixedSize=(0, 0)))
    return widget


def popup(widget, **values):
    """With a menu that the button owns: without an owner Python deletes it at once."""
    return made(widget, Menu=QMenu(widget), **values)


def tool(mode="MenuButtonPopup", **values):
    return popup(made(QToolButton(), Text="Tool", PopupMode=QToolButton.ToolButtonPopupMode[mode]), **values)


CELLS = {
    "button": (lambda: QPushButton("Button"), (*FOUR, "pressed")),
    "button-default": (lambda: made(QPushButton("Default"), Default=True), FOUR),
    "button-checked": (lambda: made(QPushButton("Checked"), Checkable=True, Checked=True), FOUR),
    "button-flat": (lambda: made(QPushButton("Flat"), Flat=True), (*FOUR, "pressed")),
    "button-proxy": (lambda: proxied(made(QPushButton("Flat"), Flat=True)), ("focus",)),
    "button-menu": (lambda: popup(QPushButton("Menu")), ("normal",)),
    "tool": (lambda: made(QToolButton(), Text="Tool"), (*FOUR, "pressed")),
    "tool-raised": (lambda: made(QToolButton(), Text="Tool", AutoRaise=True), (*FOUR, "pressed")),
    "tool-proxy": (lambda: proxied(made(QToolButton(), Text="Tool")), ("focus",)),
    "tool-checked": (lambda: made(QToolButton(), Text="Tool", AutoRaise=True, Checkable=True, Checked=True), FOUR),
    "tool-popup": (tool, (*FOUR, "pressed")),
    "tool-popup-raised": (lambda: tool(AutoRaise=True), (*FOUR, "pressed")),
    "tool-popup-checked": (lambda: tool(Checkable=True, Checked=True), ("normal",)),
    "tool-instant": (lambda: tool("InstantPopup"), ("normal", "focus", "pressed")),
    "line": (lambda: QLineEdit("Text"), FOUR),
    "check-off": (lambda: QCheckBox("Check"), (*FOUR, "pressed")),
    "check-on": (lambda: made(QCheckBox("Check"), Checked=True), FOUR),
    "check-partial": (lambda: made(QCheckBox("Check"), CheckState=Qt.CheckState.PartiallyChecked), ("normal", "disabled")),
    "radio-off": (lambda: QRadioButton("Radio"), FOUR),
    "radio-on": (lambda: made(QRadioButton("Radio"), Checked=True), FOUR),
    "combo": (lambda: filled(QComboBox(), "Combo", "Two"), (*FOUR, "pressed")),
    "combo-flat": (lambda: made(filled(QComboBox(), "Combo", "Two"), Frame=False), (*FOUR, "pressed")),
    "combo-edit": (lambda: made(filled(QComboBox(), "Combo", "Two"), Editable=True), FOUR),
    "spin": (QSpinBox, FOUR),
    "slider-h": (lambda: made(QSlider(H), Value=40, FixedWidth=160), FOUR),
    "slider-ticks": (lambda: made(QSlider(H), Value=40, FixedWidth=160, TickPosition=QSlider.TickPosition.TicksBelow), ("normal",)),
    "slider-v": (lambda: made(QSlider(V), Value=40, FixedHeight=100), ("normal", "disabled")),
    "dial": (lambda: made(QDial(), Value=40, FixedSize=(60, 60)), FOUR),
    "progress": (lambda: made(QProgressBar(), Value=60, FixedWidth=180), ("normal", "disabled")),
    "tabs": (tabs, ("normal", "disabled")),
    "tabs-document": (lambda: tabs(DocumentMode=True), ("normal",)),
    "tabs-closable": (lambda: tabs(TabsClosable=True, Movable=True), ("normal",)),
    "tabs-south": (lambda: tabs(TabPosition=QTabWidget.TabPosition.South), ("normal",)),
    "tabs-west": (lambda: tabs(TabPosition=QTabWidget.TabPosition.West), ("normal",)),
    "scroll-h": (lambda: bar(H), ("normal", "hover", "disabled")),
    "scroll-v": (lambda: bar(V), ("normal", "hover", "disabled")),
    "menu": (menu, ("normal",)),
    "menubar": (menubar, ("normal", "hover")),
    "list": (longlist, ("normal", "focus", "disabled")),
    "tree": (tree, ("normal", "focus")),
    "table": (table, ("normal",)),
    "text": (lambda: made(QPlainTextEdit("Text"), FixedSize=(160, 60)), FOUR),
    "group": (group, ("normal", "disabled")),
    "group-check": (lambda: group(Checkable=True), ("normal",)),
    "toolbar": (toolbar, ("normal",)),
    "toolbox": (lambda: [w := QToolBox(), w.addItem(QWidget(), "One"), w.addItem(QWidget(), "Two"), w.setFixedSize(180, 110)][0], ("normal",)),
    "frame": (lambda: made(QFrame(), FrameShape=QFrame.Shape.StyledPanel, FixedSize=(120, 40)), ("normal",)),
    "line-h": (lambda: made(QFrame(), FrameShape=QFrame.Shape.HLine, FixedWidth=120), ("normal",)),
    "window": (window, ("normal",)),
}


def draw(kind, state):
    """The widget in that state, on a window background, and the size its style asked for."""
    host = QWidget()
    holder = QPushButton("", host)  # holds the focus in every state but "focus"
    holder.setGeometry(0, 0, 0, 0)
    w = CELLS[kind][0]()
    if isinstance(w, QMenu):
        size = w.sizeHint()
        w.popup(QPoint(0, 0))
        QTest.qWait(150)
        image = w.grab().toImage()
        w.close()
        return image, size
    # Placed by hand: a layout would add each style's own margins and spacing to the measure.
    w.setParent(host)
    size = w.sizeHint()
    w.setGeometry(10, 10, *(max(low, min(high, hint)) for low, high, hint in (
        (w.minimumWidth(), w.maximumWidth(), size.width()), (w.minimumHeight(), w.maximumHeight(), size.height()))))
    host.resize(w.width() + 20, w.height() + 20)
    if state == "disabled":
        w.setEnabled(False)
    holder.setFocus()
    host.show()
    host.activateWindow()
    QTest.qWaitForWindowActive(host, 1000)
    center = w.mapTo(host, QPoint(w.width() // 2, w.height() // 2))
    if state == "focus":
        w.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        w.setFocus(Qt.FocusReason.TabFocusReason)
    elif state in ("hover", "pressed"):
        # Sent to the widget itself: Qt drops the synthetic move when the pointer was already there in the last window.
        target = w.childAt(w.rect().center()) or w
        for one in {w, target}:
            here = QPointF(one.rect().center())
            one.setAttribute(Qt.WidgetAttribute.WA_UnderMouse, True)
            QApplication.sendEvent(one, QEnterEvent(here, here, here))
            for kind_of in (QEvent.Type.HoverEnter, QEvent.Type.HoverMove):
                QApplication.sendEvent(one, QHoverEvent(kind_of, here, here, QPointF(-1, -1)))
        if state == "pressed":
            QTest.mousePress(host.windowHandle(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, center)
    QTest.qWait(350)  # style animations
    image = host.grab().toImage()
    if state == "pressed":  # let go elsewhere, so a combo box or a menu does not stay open
        QApplication.closeAllWindows()
        if popup := QApplication.activePopupWidget():
            popup.close()
    host.close()
    return image, size


def picture(image):
    image = image.convertToFormat(QImage.Format.Format_RGB888)
    return Image.frombytes("RGB", (image.width(), image.height()), bytes(image.constBits()), "raw", "RGB", image.bytesPerLine())


app = QApplication([])
app.setCursorFlashTime(0)
made_by = {}
for style in ("FlexokiRams", other):
    if app.setStyle(style) is None or style.lower() not in QStyleFactory.create(style).name().lower():
        sys.exit(f"Qt cannot create the style {style}")
    made_by[style] = {(k, s): draw(k, s) for k, (_, states) in CELLS.items() if not only or k in only for s in states}

near = {}


def far(a, b):
    if a == b:
        return 0.0
    if (a, b) not in near:
        near[a, b] = cores.delta(a, b)
    return near[a, b]


rows, total, same_size = [], [], 0
print(f"{'cell':24} {'FlexokiRams':>12} {other:>12} {'differs':>8} {'worst':>6}")
for key in made_by["FlexokiRams"]:
    (a, asize), (b, bsize) = (made_by[s][key] for s in ("FlexokiRams", other))
    a, b = picture(a), picture(b)
    w, h = max(a.width, b.width), max(a.height, b.height)
    pa, pb = (Image.new("RGB", (w, h), (255, 0, 255)) for _ in "ab")
    pa.paste(a)
    pb.paste(b)
    distance = [far(p, q) for p, q in zip(pa.get_flattened_data(), pb.get_flattened_data())]
    share = sum(d > 2 for d in distance) / len(distance)
    total.append(share)
    same_size += asize == bsize
    mask = Image.new("L", (w, h))
    mask.putdata([min(255, int(d * 8)) for d in distance])
    rows.append((" ".join(key), pa, pb, mask.convert("RGB")))
    print(f"{' '.join(key):24} {asize.width():>5}x{asize.height():<6} {bsize.width():>5}x{bsize.height():<6} {share:>8.1%} {max(distance):>6.1f}")
print(f"{len(rows)} cells: {same_size} ask for the same size, {sum(t < 0.005 for t in total)} look the same, mean difference {sum(total) / len(total):.2%}")

out.mkdir(parents=True, exist_ok=True)
columns, cell_w = 2, 150 + 3 * 270
heights = [max(p.height for p in r[1:]) + 8 for r in rows]
split = len(rows) - next(i for i in range(len(rows)) if sum(heights[-i - 1:]) > sum(heights) / 2)
sheet = Image.new("RGB", (cell_w * columns, max(sum(heights[:split]), sum(heights[split:])) + 10), (128, 128, 128))
pen = ImageDraw.Draw(sheet)
y = {0: 4, 1: 4}
for i, (name, *pictures) in enumerate(rows):
    c = int(i >= split)
    pen.text((c * cell_w + 4, y[c] + 6), name, fill="white")
    for j, p in enumerate(pictures):
        sheet.paste(p.crop((0, 0, min(p.width, 266), p.height)), (c * cell_w + 150 + j * 270, y[c]))
    y[c] += heights[i]
sheet.save(out / f"{variant}.png")

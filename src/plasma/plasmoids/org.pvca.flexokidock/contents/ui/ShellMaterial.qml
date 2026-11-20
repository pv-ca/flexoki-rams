pragma Singleton
import QtQuick
QtObject {
    // The dock plate and the Plasma Style frames (dialogs/background.svgz: preview popups, menus, tooltips) are one
    // surface: the window color at this opacity. Keep it equal to the frames' fill opacity (scripts/gerar-molduras.py).
    readonly property real barOpacity: 0.85
    readonly property real borderOpacity: 0.22
    readonly property real barRadius: 24
}

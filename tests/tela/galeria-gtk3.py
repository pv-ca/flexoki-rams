"""One GTK 3 window with a header bar and a text field, enabled and disabled.

Prints one JSON line with their rectangles, from the window's visible corner (the shadow left out).
"""
import json

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk

window = Gtk.Window(title="Galeria GTK")
header = Gtk.HeaderBar(title="Galeria GTK", show_close_button=True)
window.set_titlebar(header)
fields = [Gtk.Entry(text="Texto"), Gtk.Entry(text="Texto", sensitive=False)]
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=24)
for field in fields:
    box.pack_start(field, False, False, 0)
window.add(box)
window.set_default_size(460, 320)
window.show_all()


def report():
    origin = header.translate_coordinates(window, 0, 0)

    def rect(w):
        x, y = w.translate_coordinates(window, 0, 0)
        return [x - origin[0], y - origin[1], w.get_allocated_width(), w.get_allocated_height()]
    print(json.dumps({"cabecalho": rect(header), "campo": rect(fields[0]), "campo-desativado": rect(fields[1])}), flush=True)


GLib.timeout_add(1200, report)
Gtk.main()

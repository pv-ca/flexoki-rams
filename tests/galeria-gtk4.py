import sys
import gi
gi.require_version('Gtk','4.0'); gi.require_version('Adw','1')
from gi.repository import Gtk, Adw
def shapes_window(app):
    """Three accent buttons on a plain window: normal, .pill and .circular. The test reads their corners."""
    win = Adw.ApplicationWindow(application=app, default_width=420, default_height=160)
    box = Gtk.Box(spacing=40, margin_top=40, margin_start=40, margin_end=40, margin_bottom=40, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
    for css, size in (("", (110, 44)), ("pill", (110, 44)), ("circular", (44, 44))):
        b = Gtk.Button(label="" if css == "circular" else "Button"); b.add_css_class("suggested-action")
        if css:
            b.add_css_class(css)
        b.set_size_request(*size); b.set_halign(Gtk.Align.START); b.set_valign(Gtk.Align.CENTER); box.append(b)
    win.set_content(box); win.present()

def on_activate(app):
    if sys.argv[1:] == ["shapes"]:
        return shapes_window(app)
    win = Adw.ApplicationWindow(application=app, default_width=520, default_height=420)
    tv = Adw.ToolbarView(); hb = Adw.HeaderBar(); tv.add_top_bar(hb); win.set_content(tv)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_top=12, margin_bottom=12, margin_start=12, margin_end=12)
    row = Gtk.Box(spacing=8)
    row.append(Gtk.Button(label="Normal")); b = Gtk.Button(label="Suggested"); b.add_css_class("suggested-action"); row.append(b)
    d = Gtk.Button(label="Destructive"); d.add_css_class("destructive-action"); row.append(d)
    lk = Gtk.Box(); lk.add_css_class("linked")
    for t in ("A","B","C"): lk.append(Gtk.ToggleButton(label=t))
    row.append(lk); box.append(row)
    shapes = Gtk.Box(spacing=12)
    pill = Gtk.Button(label="Pill"); pill.add_css_class("pill"); shapes.append(pill)
    circ = Gtk.Button(icon_name="list-add-symbolic"); circ.add_css_class("circular"); shapes.append(circ)
    vert = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); vert.add_css_class("linked")
    for t in ("V1", "V2", "V3"): vert.append(Gtk.Button(label=t))
    shapes.append(vert)
    box.append(shapes)
    box.append(Gtk.Entry(text="Entry")); box.append(Gtk.SpinButton.new_with_range(0,10,1))
    r2 = Gtk.Box(spacing=12); r2.append(Gtk.Switch(active=True)); r2.append(Gtk.CheckButton(label="Check", active=True)); r2.append(Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,100,1)); box.append(r2)
    box.append(Gtk.ProgressBar(fraction=0.6))
    lb = Gtk.ListBox(); lb.add_css_class("boxed-list")
    for t in ("Um","Dois"): lb.append(Adw.ActionRow(title=t, subtitle="subtítulo"))
    box.append(lb)
    text = Gtk.TextView(); text.get_buffer().set_text("TextView: draws the view color"); text.set_size_request(-1, 50); box.append(text)
    tv.set_content(box); win.present()
app = Adw.Application(application_id="org.pvca.galeria"); app.connect("activate", on_activate); app.run()

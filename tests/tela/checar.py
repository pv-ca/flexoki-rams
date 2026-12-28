#!/usr/bin/env python3
"""Look at the theme on screen and accuse what a person would trip over. Runs inside a session of verificar-tela.sh.

  checar.py <dark|light> <out-dir> [check ...]

Each check returns the defects it found as (text, photo). The limits live in limites.json, apart from the code, so that
loosening one shows up in a diff. A check that cannot find what it has to look at raises: that is a broken check
(exit 2), never a pass. Exit 1 when a defect was accused.
"""
import contextlib, gettext, importlib.util, json, os, re, subprocess, sys, tempfile, threading, time, traceback
from pathlib import Path

import gi
from gi.repository import Gio, GLib
from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("cores", HERE.parents[1] / "scripts" / "analisar-cores.py")
cores = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cores)
LIMITS = json.loads((HERE / "limites.json").read_text())
CHECKS = {}
LEFT, RIGHT = 272, 273
ESC, TAB, META, ALT, P, DOWN = 1, 15, 125, 56, 25, 108
BAR = 30  # the layout's top bar at the default font
DOCK = "org.pvca.flexokidock"
MENU_CATALOG = "plasma_applet_org.kde.plasma.taskmanager"


def check(name):
    return lambda f: CHECKS.setdefault(name, f)


_hand = None


def act(*steps):
    """Mouse and keyboard steps, in the words entrada.c reads."""
    global _hand
    _hand = _hand or subprocess.Popen([os.environ["TELA_ENTRADA"]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    print(*steps, file=_hand.stdin, flush=True)
    if (answer := _hand.stdout.readline().strip()) != "ok":
        raise RuntimeError(f"input refused {steps}: {answer!r}")


def photo(method, *args, **options):
    """KWin's own screenshot (ScreenShot2): the pixels as composed, with no capture app on the screen."""
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    options = {k.replace("_", "-"): GLib.Variant("b", v) for k, v in {"native_resolution": True, **options}.items()}
    r, w = os.pipe()
    data = bytearray()
    reader = threading.Thread(target=lambda: [data.extend(b) for b in iter(lambda: os.read(r, 1 << 20), b"")])
    reader.start()
    fds = Gio.UnixFDList.new()
    handle = fds.append(w)
    os.close(w)
    signature = {"CaptureWorkspace": "(a{sv}h)", "CaptureActiveWindow": "(a{sv}h)"}[method]
    try:
        reply, _ = bus.call_with_unix_fd_list_sync("org.kde.KWin", "/org/kde/KWin/ScreenShot2", "org.kde.KWin.ScreenShot2",
                                                   method, GLib.Variant(signature, (*args, options, handle)), None, 0, 10000, fds, None)
    finally:
        del fds
    reader.join(10)
    os.close(r)
    meta = reply.unpack()[0]
    # QImage formats: RGB32, ARGB32 and its premultiplied twin are BGRA bytes on little endian; RGBX8888 and its two are RGBA.
    order = {4: "BGRX", 5: "BGRX", 6: "BGRX", 16: "RGBX", 17: "RGBX", 18: "RGBX"}[meta["format"]]
    return Image.frombytes("RGB", (meta["width"], meta["height"]), bytes(data), "raw", order, meta["stride"])


def kwin(script):
    """Run JavaScript inside KWin; the value it passes to answer() comes back."""
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    loop, got = GLib.MainLoop(), []

    def called(_bus, _sender, _path, _interface, _method, parameters, invocation):
        got.append(json.loads(parameters.unpack()[0]))
        invocation.return_value(None)
        loop.quit()
    interface = Gio.DBusNodeInfo.new_for_xml(
        '<node><interface name="tela.t"><method name="r"><arg type="s" direction="in"/></method></interface></node>').interfaces[0]
    registered = bus.register_object("/tela", interface, called, None, None)
    with tempfile.NamedTemporaryFile("w", suffix=".js") as f:
        f.write(f"function answer(v) {{ callDBus({bus.get_unique_name()!r}, '/tela', 'tela.t', 'r', JSON.stringify(v)); }}\n{script}")
        f.flush()

        def call(path, name, method, args=None):
            return bus.call_sync("org.kde.KWin", path, name, method, args, None, 0, 5000, None)
        number = call("/Scripting", "org.kde.kwin.Scripting", "loadScript", GLib.Variant("(ss)", (f.name, f.name))).unpack()[0]
        call(f"/Scripting/Script{number}", "org.kde.kwin.Script", "run")
        GLib.timeout_add(5000, loop.quit)
        if not got:
            loop.run()
        call("/Scripting", "org.kde.kwin.Scripting", "unloadScript", GLib.Variant("(s)", (f.name,)))
    bus.unregister_object(registered)
    if not got:
        raise RuntimeError("KWin did not answer the script")
    return got[0]


def windows():
    """Normal windows: class, title, active, frame and client rectangles."""
    return kwin("""const r = g => [g.x, g.y, g.width, g.height].map(Math.round);
        answer(workspace.windowList().filter(w => w.normalWindow || w.dialog).map(w => ({cls: String(w.resourceClass),
        title: w.caption, active: w === workspace.activeWindow, frame: r(w.frameGeometry), client: r(w.clientGeometry)})));""")


def wait_for(what, get, seconds=10):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        value = get()
        if value:
            return value
        time.sleep(0.3)
    raise LookupError(f"waited {seconds} s for {what}")


def window(match):
    return next((w for w in windows() if match in w["cls"] or match in w["title"]), None)


@contextlib.contextmanager
def app(match, *command, at=None):
    """An app window for the length of a check; `at` is its frame rectangle."""
    found = f"workspace.windowList().filter(w => (w.resourceClass + w.caption).includes({match!r}))"
    before = kwin(f"answer({found}.map(w => String(w.internalId)));")
    new = f"{found}.filter(w => !{json.dumps(before)}.includes(String(w.internalId)))"
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        wait_for(f"the window of {command[0]}", lambda: kwin(f"answer({new}.length);"))
        if at:
            kwin(f"{new}[0].frameGeometry = {{x: {at[0]}, y: {at[1]}, width: {at[2]}, height: {at[3]}}}; answer(1);")
        time.sleep(1.5)  # the first paint, and the dock making room for it
        yield process
    finally:
        kwin(f"{new}.forEach(w => w.closeWindow()); answer(1);")  # the process may be gone: Dolphin hands over to a running one
        wait_for("the window to close", lambda: not kwin(f"answer({new}.length);"))
        process.kill()
        process.wait()
        time.sleep(0.5)


def gallery(**options):
    return app("Galeria", sys.executable, str(HERE / "galeria.py"), **options)


def dolphin(**options):
    return app("dolphin", "dolphin", "--new-window", os.environ["HOME"], **options)


def plasma(script):
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    return bus.call_sync("org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell", "evaluateScript",
                         GLib.Variant("(s)", (script,)), None, 0, 10000, None).unpack()[0]


def changed(before, after, area):
    """The part of `area` that differs between two photos: its rectangle and the (before, after) color pairs."""
    x, y, w, h = area
    a, b = (i.crop((x, y, x + w, y + h)) for i in (before, after))
    box = ImageChops.difference(a, b).convert("L").point(lambda v: 255 * (v > 6)).getbbox()
    if not box:
        return None, []
    pairs = [(p, q) for p, q in zip(a.crop(box).get_flattened_data(), b.crop(box).get_flattened_data()) if p != q]
    return (x + box[0], y + box[1], box[2] - box[0], box[3] - box[1]), pairs


def main_colors(image, rect, share=0.05):
    """The colors that fill at least `share` of the rectangle, most common first. Near colors count as one: the shell's
    surfaces are translucent, so the wallpaper makes them vary by a few units."""
    x, y, w, h = rect
    groups = {}
    for n, c in image.crop((x, y, x + w, y + h)).getcolors(w * h):
        groups.setdefault(tuple(v // 12 for v in c), []).append((n, c))
    totals = sorted(((sum(n for n, _ in g), max(g)[1]) for g in groups.values()), reverse=True)
    return [c for n, c in totals if n >= share * w * h]


def chroma(color):
    return 100 * cores.oklch(color)[1]


def accessible(role=None, name="", below=None):
    """Every element plasmashell exposes with that role and `name` in its name, as (element, (x, y, w, h)) on the screen."""
    import pyatspi
    found = []

    def walk(node, depth=0):
        try:
            if (role is None or node.getRoleName() == role) and name in node.name:
                e = node.queryComponent().getExtents(pyatspi.DESKTOP_COORDS)
                if e.width > 0 and (below is None or e.y >= below):
                    found.append((node, (e.x, e.y, e.width, e.height)))
            if depth < 16:
                for child in node:
                    if child:
                        walk(child, depth + 1)
        except (NotImplementedError, LookupError, GLib.Error):
            pass
    for app in pyatspi.Registry.getDesktop(0):
        if app and app.name == "plasmashell":
            walk(app)
    return found


DOCK_SETTINGS = HERE.parents[1] / "src/plasma/plasmoids/org.pvca.flexokidock/contents/config/main.xml"


def restart_shell():
    subprocess.run(["kquitapp6", "plasmashell"], check=True, capture_output=True)
    time.sleep(1)
    subprocess.Popen(["plasmashell"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(8)


def dock_rect(name):
    """The cell of an app in the dock, once it stands still: the dock grows and shrinks as windows open and close."""
    half = photo("CaptureWorkspace").height // 2
    before = None
    for _ in range(20):
        rects = [rect for _, rect in accessible("button", name, below=half)]
        if rects and rects == before:
            return rects[0]
        before = rects
        time.sleep(0.5)
    raise LookupError(f"no {name} button standing still in the dock: {before}")


def dock_item(name):
    x, y, w, h = dock_rect(name)
    return x + w // 2, y + h // 2


def menu_texts(x, y):
    """Open the context menu at a point and read it. Qt lists no popup among its windows, but the item that Down
    focuses leads to its menu."""
    from pyatspi import Registry
    texts = []

    def focused(event):
        try:
            if event.detail1 and "menu" in event.source.getRoleName() and not texts:
                texts.extend(item.name for item in event.source.parent if item.name)
                GLib.idle_add(Registry.stop)
        except (LookupError, GLib.Error):
            pass
    Registry.registerEventListener(focused, "object:state-changed:focused")
    hand = threading.Thread(target=act, args=("k", ESC, "m", x, y, "s", 500, "c", RIGHT, "s", 800, "k", DOWN, "s", 200))
    hand.start()
    limit = GLib.timeout_add(8000, Registry.stop)
    Registry.start()
    if texts:
        GLib.source_remove(limit)  # left behind, it would cut the next reading short
    hand.join()
    Registry.deregisterEventListener(focused, "object:state-changed:focused")
    image = photo("CaptureWorkspace")
    act("k", ESC, "s", 200, "k", ESC, "s", 200)
    return texts, image


def plain(text):
    return re.sub(r"&(?!&)|…$|\.\.\.$", "", text).strip()


@check("atalhos")
def meta_number_works_right_away(variant):
    """Meta+number must reach the dock from the first minute. Keep this check first: a shell restart hides the defect."""
    with dolphin(), gallery():
        x = dock_rect("Dolphin")[0]
        half = photo("CaptureWorkspace").height // 2
        number = 1 + len({r[0] for _, r in accessible("button", below=half) if r[0] < x})
        for _ in range(2):
            act("k", f"{META}+{number + 1}", "s", 900)  # the key code of 1 is 2
            if window("dolphin")["active"]:
                return []
        return [(f"Meta+{number} não trouxe o Dolphin", photo("CaptureWorkspace"))]


@check("janela-inativa")
def inactive_window_looks_inactive(variant):
    """The title bar of the active window and of the others must differ at a glance."""
    with dolphin(at=(60, 80, 700, 600)), gallery(at=(800, 80, 700, 600)):
        image = photo("CaptureWorkspace")
        title = {}
        for w in windows():
            x, y, width, _ = w["frame"]
            title[w["active"]] = main_colors(image, (x + 40, y + 4, width - 80, w["client"][1] - y - 6))[0]
        distance = cores.delta(title[True], title[False])
        if distance < LIMITS["distancia-do-titulo-inativo"]:
            return [(f"título ativo {title[True]} e inativo {title[False]}, distância {distance:.1f}", image)]
        return []


@check("desativados")
def disabled_stays_quiet(variant):
    """A disabled control must not be more colorful than the same control enabled."""
    with gallery() as process:
        rects = json.loads(process.stdout.readline())
        image = photo("CaptureActiveWindow", include_decoration=False, include_shadow=False)
    found = []
    for name, (enabled, disabled) in rects.items():
        on, off = (max(main_colors(image, r), key=chroma) for r in (enabled, disabled))
        if chroma(off) - chroma(on) > LIMITS["ganho-de-croma-ao-desativar"]:
            found.append((f"{name}: desativado {off} contra ativo {on}, croma +{chroma(off) - chroma(on):.1f}", image))
    return found


def translations(domain):
    """KDE's catalog for the session's language as {English: {translations}}; empty in English."""
    catalog = gettext.translation(domain, "/usr/share/locale", [os.environ["TELA_IDIOMA"]], fallback=True)
    known = {}
    for key, value in getattr(catalog, "_catalog", {}).items():
        if isinstance(key, str) and key and value:
            known.setdefault(key.split("\x04")[-1], set()).add(value)
    return known


def settings_app():
    """System Settings, as the launcher and the dock call it in the session's language."""
    entry = Path("/usr/share/applications/systemsettings.desktop").read_text().split("\n[Desktop Action")[0]
    names = dict(re.findall(r"^Name(?:\[(.+)\])?=(.+)$", entry, re.M))
    return names.get(os.environ["TELA_IDIOMA"], names[""])


@check("idioma-do-menu")
def dock_menu_speaks_the_system_language(variant):
    """No dock menu item may show an English text that KDE's own task manager translates."""
    known = {plain(en): {plain(v) for v in values} for en, values in translations(MENU_CATALOG).items()}
    texts, image = menu_texts(*dock_item("Dolphin"))  # hidden items too: they show for other windows
    if len(texts) < 5:  # an app's menu has more; the panel's own has four
        raise LookupError(f"not the menu of an app: {texts}")
    return [(f"{t!r} em vez de {known[plain(t)]}", image) for t in dict.fromkeys(texts)
            if plain(t) not in known.get(plain(t), {plain(t)})]


@contextlib.contextmanager
def dock_settings():
    """The dock's settings window, as (title, client rectangle)."""
    plasma(f'panels().forEach(p => p.widgets("{DOCK}").forEach(w => w.showConfigurationInterface()));')
    try:
        yield wait_for("the dock's settings", lambda: next((w for w in windows() if "plasmashell" in w["cls"]), None))
    finally:
        act("k", ESC, "s", 800)


def texts_in(title):
    """What the plasmashell window with that title shows: (role, text, (x, y, w, h)), in window coordinates."""
    time.sleep(1.5)
    frames = [e for e, _ in accessible("frame", title)] or [e for e, _ in accessible("window", title)]
    if not frames:
        raise LookupError(f"no window {title!r} in the accessibility tree")
    import pyatspi
    found = []

    def walk(node):
        for child in node:
            if not child:
                continue
            state = child.getState()
            if child.name and state.contains(pyatspi.STATE_SHOWING):
                e = child.queryComponent().getExtents(pyatspi.WINDOW_COORDS)
                found.append((child.getRoleName(), child.name, (e.x, e.y, e.width, e.height)))
            walk(child)
    walk(frames[0])
    return found


@check("configuracao-cortada")
def dock_settings_fit_their_window(variant):
    with dock_settings() as w:
        texts = texts_in(w["title"])
        image = photo("CaptureActiveWindow", include_decoration=False, include_shadow=False)
        width = w["client"][2]
        if not texts:
            raise LookupError("no text in the dock's settings")
        return [(f"{t[:40]!r} vai até {x + tw} em uma janela de {width} px", image) for _, t, (x, _, tw, _) in texts if x + tw > width]


@check("idioma-da-configuracao")
def dock_settings_speak_the_system_language(variant):
    """The dock's own texts must be in the system's language, or in English where there is no translation."""
    po = HERE.parents[1] / "src/plasma/plasmoids/org.pvca.flexokidock/po/pt_BR.po"
    translated = dict(re.findall(r'^msgid "(.+)"\nmsgstr "(.+)"$', po.read_text(), re.M))
    wrong = translated if os.environ["TELA_IDIOMA"] == "pt_BR" else {pt: en for en, pt in translated.items()}
    with dock_settings() as w:
        texts = {t for _, t, _ in texts_in(w["title"])}
        image = photo("CaptureActiveWindow", include_decoration=False, include_shadow=False)
    if not texts & {*translated, *translated.values()}:
        raise LookupError(f"not the dock's settings: {texts}")
    return [(f"{t!r} em vez de {wrong[t]!r}", image) for t in sorted(texts) if wrong.get(t, t) != t]


@check("progresso")
def progress_is_a_thin_bar(variant):
    """Progress reads as a bar: thin, and apart from the dock's plate."""
    x, y, w, h = dock_rect("Dolphin")
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)

    def announce(visible):
        values = {"progress": GLib.Variant("d", 0.4), "progress-visible": GLib.Variant("b", visible)}
        bus.emit_signal(None, "/tela", "com.canonical.Unity.LauncherEntry", "Update",
                        GLib.Variant("(sa{sv})", ("application://org.kde.dolphin.desktop", values)))
        bus.flush_sync(None)
        time.sleep(1)
    act("m", 700, 400, "s", 600)
    before = photo("CaptureWorkspace")
    announce(True)
    after = photo("CaptureWorkspace")
    announce(False)
    box, pairs = changed(before, after, (x, y, w, h))
    if not box:
        return [("40% de progresso não muda nada na dock", after)]
    best = max(cores.wcag(a, b) for a, b in pairs)
    if box[3] > LIMITS["altura-do-progresso"] or best < LIMITS["contraste-de-elemento"]:
        return [(f"o progresso ocupa {box[2]}x{box[3]} px, contraste {best:.2f}", after)]
    return []


@check("foco-da-dock")
def dock_shows_the_keyboard_focus(variant):
    """Reaching the dock with the keyboard must show where the focus is; the pointer must leave no such ring behind."""
    import pyatspi
    ring_pixels = lambda pairs: sum(cores.wcag(a, b) >= LIMITS["contraste-de-elemento"] for a, b in pairs)
    with dolphin(at=(60, 60, 700, 560)):
        x, y, w, h = dock_rect("Dolphin")
        act("m", 700, 400, "s", 600)
        before = photo("CaptureWorkspace")
        # two clicks: minimize and back, so the app's own mark ends as it began
        act("m", x + w // 2, y + h // 2, "s", 400, "c", LEFT, "s", 900, "c", LEFT, "s", 900, "m", 700, 400, "s", 900)
        after = photo("CaptureWorkspace")
        left = ring_pixels(changed(before, after, dock_rect("Dolphin"))[1])
        if left >= LIMITS["pixels-do-foco"]:
            return [(f"o mouse saiu da dock e deixou {left} px de destaque no ícone", after)]
    before = photo("CaptureWorkspace")
    half = before.height // 2
    for _ in range(12):
        act("k", f"{META}+{ALT}+{P}", "s", 400, "k", TAB, "s", 500)
        focused = [r for e, r in accessible("button", below=half) if e.getState().contains(pyatspi.STATE_FOCUSED)]
        if focused:
            break
    else:
        raise LookupError("the keyboard never reached the dock")
    after = photo("CaptureWorkspace")
    act("k", ESC, "s", 300)
    _, pairs = changed(before, after, focused[0])
    seen = ring_pixels(pairs)
    if seen < LIMITS["pixels-do-foco"]:
        return [(f"só {seen} px do destaque têm contraste de {LIMITS['contraste-de-elemento']}:1", after)]
    return []


@check("sobra-maximizada")
def maximized_window_uses_the_screen(variant):
    with gallery():
        kwin("workspace.activeWindow.setMaximize(true, true); answer(1);")
        time.sleep(1.5)
        image = photo("CaptureWorkspace")
        _, y, _, h = window("Galeria")["frame"]
        left = image.height - y - h
        return [(f"sobram {left} px embaixo", image)] if left > LIMITS["sobra-sob-maximizada"] else []


def ring(image, rect, against, width=3):
    """How much of the rectangle's outer frame stands out from a color, 0 to 1."""
    x, y, w, h = rect
    crop = image.crop((x, y, x + w, y + h))
    edge = [crop.getpixel((i, j)) for i in range(w) for j in range(h) if min(i, j, w - 1 - i, h - 1 - j) < width]
    return sum(cores.wcag(c, against) >= LIMITS["contraste-de-elemento"] for c in edge) / len(edge)


def outline(image, rect, against, inside=3):
    """The strongest contrast a popup's or window's left and right edges make with what is behind, at mid height, looking
    up to `inside` px into the rectangle (a rectangle of changed pixels starts at the shadow, not at the edge)."""
    x, y, w, h = rect
    lines = [[image.getpixel((edge + i * into, y + h // 2 + j)) for j in range(-3, 4)] for edge, into in ((x, 1), (x + w - 1, -1)) for i in range(-2, inside)]
    strength = [min(cores.wcag(c, against) for c in line) for line in lines]  # a line, not a letter that happens to be there
    half = len(strength) // 2
    return min(max(strength[:half]), max(strength[half:]))


def look(image, rect, size=32):
    x, y, w, h = rect
    return list(image.crop((x, y, x + w, y + h)).resize((size, size), Image.Resampling.BOX).get_flattened_data())


def difference(a, b):
    """Mean perceptual distance between two pictures from look()."""
    return sum(map(cores.delta, a, b)) / len(a)


@contextlib.contextmanager
def launcher(*steps):
    """The application launcher, open."""
    act("m", 1200, 500)
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    bus.call_sync("org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell", "activateLauncherMenu", None, None, 0, 5000, None)
    time.sleep(1.5)
    try:
        if steps:
            act(*steps)
            time.sleep(1.5)
        yield photo("CaptureWorkspace")
    finally:
        act("k", ESC, "s", 300, "k", ESC, "s", 500)


@contextlib.contextmanager
def calendar():
    x, y, w, h = clock()
    act("m", x + w // 2, y + h // 2, "s", 400, "c", LEFT, "s", 1500)
    try:
        yield photo("CaptureWorkspace")
    finally:
        act("k", ESC, "s", 500, "m", 1200, 500, "s", 300)


def clock():
    """The clock: the last button of the top bar."""
    return max((r for _, r in accessible("button") if 0 < r[1] < BAR // 2 and r[2] > 40 and r[3] < 40), key=lambda r: r[0])


@check("busca-selecionada")
def search_shows_what_enter_opens(variant):
    with launcher("k", 31, "k", 24, "k", 50) as image:  # "som"
        rows = sorted({r for _, r in accessible("list item") if r[3] > 38 and r[2] > 400}, key=lambda r: r[1])
        plain_row = main_colors(image, rows[2])[0]
        share = ring(image, rows[0], plain_row)
        return [(f"só {share:.0%} do contorno da linha escolhida se destaca", image)] if share < LIMITS["contorno-da-selecao"] else []


@check("nome-do-app")
def top_bar_names_the_active_app(variant):
    """The top bar shows the active window's application beside its menu, and nothing on the bare desktop."""
    def named():
        return [r for e, r in accessible("label") if e.name == "Dolphin" and r[1] < BAR and r[0] < 300]

    found = []
    with dolphin():
        time.sleep(1.5)
        if not named():
            found.append(("o nome do aplicativo ativo não aparece na barra", photo("CaptureWorkspace")))
    time.sleep(1.5)
    if named():
        found.append(("o nome continua na barra sem janela nenhuma", photo("CaptureWorkspace")))
    return found


@check("contorno-dos-popups")
def popups_end_somewhere(variant):
    """A notification and the launcher over a maximized window need a visible edge."""
    found = []
    with gallery():
        kwin("workspace.activeWindow.setMaximize(true, true); answer(1);")
        time.sleep(1.5)
        before = photo("CaptureWorkspace")
        back = main_colors(before, (900, 100, 600, 500))[0]
        subprocess.run(["notify-send", "-t", "4000", "-a", "KWrite", "Arquivo salvo", "lista.txt"], check=True)
        time.sleep(1.5)
        image = photo("CaptureWorkspace")
        # The card is all that changes in the right half below the bar; on the left the text cursor blinks.
        box, _ = changed(before, image, (image.width // 2, BAR, image.width // 2, 200))
        if not box:
            raise LookupError("no notification")
        contrast = outline(image, box, back, inside=14)
        if contrast < LIMITS["contraste-de-contorno"]:
            found.append((f"notificação: contorno {contrast:.2f}", image))
        time.sleep(3.5)
        with launcher() as image:
            box = max((r for _, r in accessible("frame") if 400 < r[2] < 900 and r[3] > 400), key=lambda r: r[2] * r[3])
            strength = max(min(cores.wcag(image.getpixel((box[2] + i, 400 + j)), back) for j in range(-3, 4)) for i in range(-4, 5))
            if strength < LIMITS["contraste-de-contorno"]:
                found.append((f"lançador: contorno {strength:.2f}", image))
    return found


@check("janela-gtk")
def gtk_windows_match_the_others(variant):
    """GTK 3: an edge over a window of the same color, clean corners under the header, quiet disabled fields."""
    found = []
    with gallery():
        kwin("workspace.activeWindow.setMaximize(true, true); answer(1);")
        with app("Galeria GTK", sys.executable, str(HERE / "galeria-gtk3.py")) as process:
            rects = json.loads(process.stdout.readline())
            image = photo("CaptureWorkspace")
            x, y, w, h = window("Galeria GTK")["frame"]
            back = main_colors(image, (x + w + 60, y, 200, h))[0]
            contrast = outline(image, (x, y, w, h), back)
            if contrast < LIMITS["contraste-de-contorno"]:
                found.append((f"contorno {contrast:.2f}", image))
            # Inwards along the diagonal, a pixel to each side: the curve is not on every pixel at full strength.
            corners = [max(cores.wcag(image.getpixel((cx + (i + d) * sx, cy + i * sy)), back) for i in range(6) for d in (-1, 0, 1))
                       for cx, sx in ((x, 1), (x + w - 1, -1)) for cy, sy in ((y, 1), (y + h - 1, -1))]
            if min(corners) < LIMITS["contraste-de-contorno"]:
                found.append((f"cantos com contorno {', '.join(f'{c:.2f}' for c in corners)}", image))
            header = y + rects["cabecalho"][1] + rects["cabecalho"][3]
            face = main_colors(image, (x + 20, header + 4, w - 40, 10))[0]
            for side in (x, x + w - 14):
                corner = image.crop((side, header - 4, side + 14, header + 12)).get_flattened_data()
                alien = sum(cores.wcag(c, face) > LIMITS["contraste-de-canto"] for c in corner)
                if alien > LIMITS["pixels-de-canto"]:
                    found.append((f"canto sob o cabeçalho com {alien} px escuros", image))
            on, off = (max(main_colors(image, (x + r[0], y + r[1], r[2], r[3])), key=chroma)
                       for r in (rects["campo"], rects["campo-desativado"]))
            if chroma(off) - chroma(on) > LIMITS["ganho-de-croma-ao-desativar"]:
                found.append((f"campo desativado {off} contra ativo {on}", image))
    return found


@check("mesmo-icone")
def an_app_has_one_icon(variant):
    """System Settings must look the same in the dock and in the launcher."""
    name = settings_app()
    with launcher() as image:
        x, y, w, _ = next(r for _, r in accessible("table cell", name))
        in_launcher = look(image, (x + w // 2 - 21, y + 11, 42, 42))
        x, y, w, h = dock_rect(name)
        distance = min(difference(in_launcher, look(image, (x + w // 2 - 21 + i, y + h - 14 - 45 + j, 42, 42)))
                       for i in range(-2, 3) for j in range(-2, 3))  # where each one rounds its position
        return [(f"distância média {distance:.1f} entre os dois ícones", image)] if distance > LIMITS["mesmo-icone"] else []


@check("categorias")
def categories_have_their_own_icons(variant):
    with launcher() as image:
        rows = {e.name: look(image, (r[0] + 6, r[1] + 4, 22, 22)) for e, r in accessible("list item") if r[2] < 400 and r[3] == 30}
        names = list(rows)
        if len(names) < 8 or any(len(set(pixels)) < 8 for pixels in rows.values()):
            raise LookupError(f"no icons beside {names} in the launcher's sidebar")
        return [(f"{a} e {b} têm o mesmo ícone", image) for i, a in enumerate(names) for b in names[i + 1:]
                if difference(rows[a], rows[b]) < LIMITS["icones-iguais"]]


@check("locais-do-lancador")
def places_symbols_can_be_read(variant):
    with launcher() as image:
        tab = translations("plasma_applet_org.kde.plasma.kickoff").get("Places", {"Places"})
        x, y, w, h = next(r for e, r in accessible("page tab") if e.name in tab)
        act("m", x + w // 2, image_y(image, y, h), "s", 300, "c", LEFT, "s", 1500, "m", 1200, 500, "s", 500)
        image = photo("CaptureWorkspace")
        found = []
        known = translations("kio6")
        names = {t for en in ("Home", "Downloads", "Network", "Documents") for t in known.get(en, {en})}
        rows = [(e, r) for e, r in accessible("list item") if 26 <= r[3] <= 50 and r[2] > 300 and e.name in names]
        if not rows:
            raise LookupError("no known place in the launcher")
        for e, (x, y, w, h) in rows:
            colors = main_colors(image, (x + 6, y + h // 2 - 11, 24, 22), share=0.01)
            tile = max(colors[:4], key=chroma)
            back = main_colors(image, (x + 200, y + 4, 60, h - 8))[0]
            best = max(cores.wcag(c, tile) for c in colors if cores.delta(c, back) > 8)
            if chroma(tile) > 5 and best < LIMITS["contraste-de-elemento"]:
                found.append((f"símbolo de {e.name} com contraste {best:.2f} sobre a pasta", image))
        return found


def image_y(image, y, h):
    """The launcher's footer is reported above the window; on the screen it closes the popup."""
    return y + h // 2 if y > 0 else max(r[1] + r[3] for _, r in accessible("frame") if 400 < r[2] < 900) + y + BAR


@check("calendario")
def calendar_shows_today(variant):
    import pyatspi
    with calendar() as image:
        # Only the days on screen: the months before and after are there too, hidden, with places of their own.
        cells = [(int(e.name), r) for e, r in accessible("label") if e.name.isdigit() and r[2] > 60 and r[1] > 100
                 and e.getState().contains(pyatspi.STATE_SHOWING)]
        today = time.localtime().tm_mday
        plain_day = next(r for n, r in cells if n == (16 if today == 15 else 15))
        found = []
        back = main_colors(image, plain_day)[0]
        stands_out = max(max(cores.wcag(main_colors(image, r)[0], back), outline(image, r, back)) for n, r in cells if n == today)
        if stands_out < LIMITS["contraste-de-elemento"]:
            found.append((f"hoje se destaca com {stands_out:.2f}:1", image))
        x, y, _, _ = next(r for n, r in cells if n < 14 and r[1] > plain_day[1])  # next month's: the grid has six weeks
        text = max(cores.wcag(c, back) for c in image.crop((x + 20, y + 10, x + 60, y + 40)).get_flattened_data())
        if text < LIMITS["contraste-de-texto-apagado"]:
            found.append((f"dias de outro mês com {text:.2f}:1", image))
        return found


@check("relogio-aberto")
def clock_text_stays_inside_its_highlight(variant):
    act("m", 1200, 500, "s", 300)
    before = photo("CaptureWorkspace")
    with calendar() as image:
        x, y, w, h = clock()
        box, _ = changed(before, image, (x - 12, 0, min(w + 24, image.width - x + 12), 2 * y + h))
        texts = [r for e, r in accessible("label") if x <= r[0] < x + w and r[1] < y + h and r[2] > 0]
        left, right = min(r[0] for r in texts) - box[0], box[0] + box[2] - max(r[0] + r[2] for r in texts)
        if min(left, right) < LIMITS["folga-do-relogio"]:
            return [(f"folga de {left} px à esquerda e {right} px à direita", image)]
        return []


@check("dica-da-dock")
def dock_tooltip_shows_the_whole_text(variant):
    """The tooltip's text must fit: its width in the system font against the room it gets."""
    x, y = dock_item(settings_app())
    act("m", 700, 400, "s", 600, "m", x, y, "s", 1800)
    image = photo("CaptureWorkspace")
    texts = [(e.name, r) for e, r in accessible("label") if len(e.name) > 25 and r[1] < y and r[3] < 80]
    act("m", 700, 400, "s", 800)
    if not texts:
        raise LookupError("no tooltip text")
    from PySide6.QtCore import QRect, Qt
    from PySide6.QtGui import QFontMetrics, QGuiApplication
    qt = QGuiApplication.instance() or QGuiApplication([])
    text, (_, _, w, h) = max(texts, key=lambda t: len(t[0]))
    metrics = QFontMetrics(qt.font())
    lines = h / metrics.height()
    if lines != int(lines):
        raise LookupError(f"the tooltip's font is not the system's: {h} px high, {metrics.height()} a line")
    needs = metrics.boundingRect(QRect(0, 0, w, 1000), Qt.TextFlag.TextWordWrap, text).height()
    return [(f"{text[:50]!r} precisa de {needs} px de altura em {w} px de largura e tem {h}", image)] if needs > h else []


@check("vao-da-dock")
def every_point_of_the_dock_answers(variant):
    """From one icon to the next, each point must belong to one of the two."""
    act("m", 700, 400, "s", 600)
    x, y, w, h = dock_rect("Discover")
    known = {"&Unpin from Task Manager": set(), **translations(MENU_CATALOG)}
    unpin = {plain(t) for en, others in known.items() if "Unpin" in en for t in (en, *others)}
    dead = []
    for offset in (0, *(round(w * (step + 0.5) / 7) for step in range(7))):
        texts, image = menu_texts(x + w // 2 + offset, y + h // 2)
        if not unpin & {plain(t) for t in texts}:
            if offset == 0:
                raise LookupError(f"no menu on the icon itself: {texts}")
            dead.append(offset)
        act("m", 700, 400, "s", 500)
    return [(f"sem resposta a {dead} px do centro do ícone (o próximo está a {w} px)", image)] if dead else []


@check("dock-que-cresce")
def the_last_icon_answers_after_a_jump(variant):
    """Several icons that arrive at once (a restored session) must all react to the pointer."""
    def launchers(value=None):
        return plasma("panels().forEach(p => p.widgets('org.pvca.flexokidock').forEach(w => { w.currentConfigGroup = ['General'];"
                      + (f"w.writeConfig('launchers', {json.dumps(value)});" if value is not None else "")
                      + "print(w.readConfig('launchers')) }))").strip()
    before = launchers() or re.search(r'name="launchers".*?<default>(.*?)</default>', DOCK_SETTINGS.read_text(), re.S)[1]
    more = ["ark", "kwrite", "konsole", "gwenview", "okular"]
    launchers([*filter(None, before.split(",")), *(f"applications:org.kde.{name}.desktop" for name in more)])
    time.sleep(2)
    try:
        act("m", 700, 400, "s", 600)
        _, y, w, h = dock_rect("Discover")
        rest = photo("CaptureWorkspace")
        cells = sorted({r for _, r in accessible("button", below=rest.height * 0.7) if r[1:] == (y, w, h)})
        if len(cells) < 6:
            raise LookupError(f"the dock did not grow: {len(cells)} icons")
        x = cells[-1][0]
        act("m", x + w // 2, y + h // 2, "s", 500)
        image = photo("CaptureWorkspace")
        act("m", 700, 400, "s", 300)
        if changed(rest, image, (x - w, y, 3 * w, h))[0] is None:
            return [(f"o último de {len(cells)} ícones não reage ao mouse", image)]
        return []
    finally:
        launchers(before.split(","))
        time.sleep(2)


@check("ampliacao")
def dock_magnifies_then_rests(variant):
    """An icon grows under the pointer, the dock comes back to the very same picture, and at rest it uses no processor.
    In a shell of its own: a search in KDE's launcher leaves the shell busy, with Breeze and without this dock too."""
    restart_shell()
    act("m", 700, 400, "s", 600)
    x, y, w, h = dock_rect("Discover")
    before = photo("CaptureWorkspace")
    dock = (0, before.height - 160, before.width, 160)
    act("m", x + w // 2, y + h // 2, "s", 400)
    hovered = photo("CaptureWorkspace")
    act("m", 700, 400, "s", 700)
    after = photo("CaptureWorkspace")
    found = []
    # The neighbors make room, so the change is wider than the icon's own cell.
    if (grown := changed(before, hovered, dock)[0]) is None or grown[2] < 2 * w:
        found.append((f"o ícone não cresce sob o mouse: mudou {grown}", hovered))
    if left := changed(before, after, dock)[0]:
        found.append((f"a dock não volta ao que era: difere em {left}", after))
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    pid = bus.call_sync("org.freedesktop.DBus", "/", "org.freedesktop.DBus", "GetConnectionUnixProcessID",
                        GLib.Variant("(s)", ("org.kde.plasmashell",)), None, 0, 5000, None).unpack()[0]

    def busy():  # ms the shell's main thread has spent on a processor
        return int(Path(f"/proc/{pid}/task/{pid}/schedstat").read_text().split()[0]) / 1e6
    start = busy()
    time.sleep(3)
    if (spent := busy() - start) > LIMITS["repouso-da-dock"]:
        found.append((f"parada, a dock gastou {spent:.0f} ms de processador em 3 s", after))
    return found


@check("selo-de-som")
def sound_badge_keeps_to_its_corner(variant):
    """On a magnified icon, a click near the middle opens the app and one on the speaker mutes it. The sound is made up:
    this session has no audio server, so its copy of the dock gets a stream for Dolphin."""
    task = Path(os.environ["XDG_DATA_HOME"], "plasma/plasmoids/org.pvca.flexokidock/contents/ui/Task.qml")
    before, place = task.read_text(), "        var pa = pulseAudio.item;\n"
    if place not in before:
        raise LookupError("Task.qml no longer reads its streams where this check puts one")
    task.write_text(before.replace(place, """        task.audioStreams = !task.isWindow || !task.appId.includes("dolphin") ? [] : [{corked: false, muted: false,
            mute: () => { task.audioStreams = [{corked: false, muted: true}]; }}];
        return;
""" + place))
    try:
        restart_shell()
        with dolphin(at=(60, 60, 700, 560)), gallery(at=(800, 60, 700, 560)):
            x, y, w, h = dock_rect("Dolphin")
            middle = x + w // 2, y + h - 50  # of the magnified icon: 72 px, 14 px above the dock's edge

            def speaker():
                act("m", *middle, "s", 700)
                return min(((r, e.name) for e, r in accessible("button", below=y) if r[2] < 40), default=(None, None))
            rect, name = speaker()
            if not rect or window("dolphin")["active"]:
                raise LookupError(f"speaker at {rect}, Dolphin active: {window('dolphin')['active']}")
            act("m", middle[0] + 12, middle[1] - 6, "s", 300, "c", LEFT, "s", 700)
            rect, now = speaker()
            if not window("dolphin")["active"] or now != name:
                return [("um clique 12 px à direita do meio do ícone ampliado não abre o app, ou o silencia", photo("CaptureWorkspace"))]
            x, y2, w, h = rect  # of the speaker; the plate goes 0.74 of it from the middle; to the right is the next app
            act("m", x + w // 2, y2 + h // 2 - round(h * 0.6), "s", 300, "c", LEFT, "s", 700)
            if speaker()[1] == name:
                return [("um clique na borda do disco do alto-falante não silencia o app", photo("CaptureWorkspace"))]
            return []
    finally:
        task.write_text(before)
        restart_shell()


def active():
    return next((w["title"] for w in windows() if w["active"]), None)


@check("grupo")
def a_group_goes_through_its_windows(variant):
    """A click on a group brings its other window forward, and the next click the first one again."""
    with app("dolphin", "dolphin", "--new-window", "/usr", at=(60, 60, 700, 560)), dolphin(at=(800, 60, 700, 560)):
        x, y = dock_item("Dolphin")
        seen = [active()]
        for _ in range(2):
            act("m", 780, 700, "s", 600, "m", x, y, "s", 600, "c", LEFT, "s", 900)
            seen.append(active())
        if not seen[0] == seen[2] != seen[1]:
            return [(f"o clique no grupo não alterna entre as janelas: {seen}", photo("CaptureWorkspace"))]
    return []


@check("arquivo-arrastado")
def a_file_held_over_an_app_brings_it_forward(variant):
    """So that it can be dropped there: an app with one window, then one with two. A file that only passes by does not."""
    folder = Path(os.environ["HOME"], "arraste")
    folder.mkdir(exist_ok=True)
    (folder / "arquivo.txt").write_text("x")

    def drag():
        act("m", 1033, 178, "s", 300, "c", LEFT, "s", 600)  # the only file, the first in Dolphin's grid
        try:
            act("p", LEFT, "s", 200, "m", 1010, 230, "s", 100, "m", 900, 700, "s", 100, "m", x, y, "s", 60, "m", 780, 700, "s", 800)
            passed = active()
            act("m", x, y - 6, "s", 200, "m", x + 2, y, "s", 700)
            return passed, active(), photo("CaptureWorkspace")
        finally:
            act("m", 780, 700, "s", 300, "r", LEFT, "s", 500)
    with gallery(at=(60, 60, 700, 560)), app("dolphin", "dolphin", "--new-window", str(folder), at=(800, 60, 700, 560)):
        act("m", 780, 700, "s", 600)  # off the dock, whose icons move while magnified
        x, y = dock_item("Galeria")  # a group has another name and the same place
        one = drag()
        with gallery(at=(60, 60, 700, 560)):
            two = drag()
    return [(f"{what}: depois de só passar, {passed}; depois de segurar, {held}", image)
            for what, (passed, held, image) in (("uma janela", one), ("duas janelas", two))
            if "Galeria" in str(passed) or "Galeria" not in str(held)]


@check("ativo-e-aberto")
def active_and_open_differ_in_shape(variant):
    """The active app must differ from an open one by more than the color of a dot, and a group's + must say neither."""
    with dolphin():
        act("m", 700, 400, "s", 600)

        def mark():
            image = photo("CaptureWorkspace")
            x, y, w, h = dock_rect("Dolphin")  # again each time: a new icon moves the others
            area = (x + 8, y + h - 11, w - 16, 10)
            plate = main_colors(image, area)[0]
            crop = image.crop((area[0], area[1], area[0] + area[2], area[1] + area[3]))
            columns = [i for i in range(crop.width) if any(cores.delta(crop.getpixel((i, j)), plate) > 12 for j in range(crop.height))]
            colors = [c for c in crop.get_flattened_data() if cores.delta(c, plate) > 12]
            if not colors:
                raise LookupError("no mark under the Dolphin icon")
            return len(columns), max(colors, key=chroma, default=plate), image
        active, _, image = mark()
        with gallery():
            still = mark()[0]
        found = [] if active >= still * LIMITS["marca-do-ativo"] else [(f"marca do ativo com {active} px e do aberto com {still} px", image)]
        with dolphin(), gallery():
            _, color, image = mark()
            if chroma(color) > LIMITS["croma-do-mais"]:
                found.append((f"o + de um grupo sem foco é {color}", image))
        return found


@check("pastas-grandes")
def places_come_from_one_set(variant):
    """Every place name Gwenview and the file dialogs draw large must be one of the theme's own folders."""
    names = ["folder", "user-home", "user-desktop", "user-trash", "folder-remote", "folder-documents", "folder-download",
             "folder-pictures", "folder-music", "folder-videos"]
    paths = {n: subprocess.run(["kiconfinder6", n, "128"], capture_output=True, text=True).stdout.strip() for n in names}
    if not all(paths.values()):  # its exit status says nothing useful
        raise LookupError(f"kiconfinder6 found {paths}")
    alien = [n for n, p in paths.items() if "/flexoki-rams/places-color/" not in p]
    if not alien:
        return []
    from PySide6.QtGui import QGuiApplication, QIcon
    qt = QGuiApplication.instance() or QGuiApplication([])
    sheet = Image.new("RGB", (110 * len(names), 110), "#808080")
    for i, name in enumerate(names):
        QIcon(paths[name]).pixmap(96, 96).save(f"{sys.argv[2]}/icone.png")
        icon = Image.open(f"{sys.argv[2]}/icone.png").convert("RGBA")
        sheet.paste(icon, (110 * i + 7, 7), icon)
    os.remove(f"{sys.argv[2]}/icone.png")
    return [(f"fora do conjunto: {', '.join(alien)}", sheet)]


@check("instalacao-limpa")
def install_is_not_mixed_with_the_users_theme(variant):
    index = Path(os.environ["HOME"], ".local/share/icons/flexoki-rams/index.theme").read_text()
    parents = re.search("^Inherits=(.*)$", index, re.M)[1]
    return [] if parents == "breeze,hicolor" else [(f"os ícones herdam de {parents}", photo("CaptureWorkspace"))]


@check("vitrine")
def pictures_for_the_readme(variant):
    """No verdict, only pictures over the project's own wallpaper; runs when asked by name. desktop-* go to the README and
    the Global Themes. The launcher still shows this computer's user: look before publishing it."""
    wallpaper = HERE.parents[1] / f"src/fundos/flexoki-rams-{'escuro' if variant == 'dark' else 'claro'}.jpg"
    subprocess.run(["plasma-apply-wallpaperimage", str(wallpaper)], check=True, stdout=subprocess.DEVNULL)

    def keep(name):
        photo("CaptureWorkspace").save(Path(sys.argv[2], f"{name}-{variant}.png"))
    for backup in Path.home().glob("tema-backup-*"):  # this home is a throwaway one, see verificar-tela.sh
        backup.rename(Path(os.environ["XDG_CACHE_HOME"], backup.name))
    for folder in ("Documents", "Downloads", "Music", "Pictures", "Projects", "Videos"):
        Path.home().joinpath(folder).mkdir(exist_ok=True)
    apps = ("org.kde.dolphin", "org.kde.konsole", "org.kde.kwrite", "org.kde.okular", "org.kde.gwenview", "org.kde.elisa",
            "org.kde.korganizer", "org.kde.kcalc", "org.kde.discover", "systemsettings")
    # The headless session has no network or sound card, and the tray would complain about both.
    plasma("panels().forEach(p => p.widgets().forEach(w => { if (w.type == 'org.pvca.flexokidock') { w.currentConfigGroup = ['General'];"
           f" w.writeConfig('launchers', {json.dumps([f'applications:{name}.desktop' for name in apps])}); }}"
           " if (w.type == 'org.kde.plasma.systemtray') w.remove(); }))")
    places = Path(os.environ["XDG_DATA_HOME"], "user-places.xbel")
    with dolphin():
        time.sleep(3)
    hidden = re.sub(r"<(GroupState-(?:Remote|Devices|RemovableDevices)-IsHidden)>false<", r"<\1>true<", places.read_text())
    if hidden.count("IsHidden>true<") < 3:
        raise LookupError("Dolphin's places have no groups to hide")
    places.write_text(hidden)
    scheme = f"FlexokiRams{variant.capitalize()}"
    # A fixed text: a shell prompt would show this computer's user and name.
    colors = "".join(f"\\033[3{n}m  {name:<9}\\033[4{n}m          \\033[0m\\n\\n" for n, name in enumerate(
        ("red", "green", "yellow", "blue", "magenta", "cyan"), 1))
    with dolphin(at=(290, 170, 960, 560)), app("konsole", "konsole", "--hide-menubar", "--hide-tabbar", "-p", f"ColorScheme={scheme}",
                                               "-p", "LocalTabTitleFormat=Flexoki", "-e", "sh", "-c", f"printf '\\033[?25l\\n{colors}'; exec sleep 600",
                                               at=(1090, 470, 540, 320)):
        act("m", 960, 90)
        time.sleep(3)
        keep("desktop")
        with launcher():
            keep("lancador")
    subprocess.run(["kwriteconfig6", "--file", "kscreenlockerrc", "--group", "Greeter", "--group", "Wallpaper", "--group", "org.kde.image",
                    "--group", "General", "--key", "Image", wallpaper.as_uri()], check=True)
    lock = subprocess.Popen(["/usr/libexec/kscreenlocker_greet", "--testing"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(6)
    if lock.poll() is not None:
        raise RuntimeError("the lock screen closed by itself")
    keep("bloqueio")
    lock.terminate()
    lock.wait()
    return []


def main():
    if "TELA_ENTRADA" not in os.environ:
        print("run tests/verificar-tela.sh: these checks restart the panel and change the dock of the session they run in", file=sys.stderr)
        return 2
    variant, out, names = sys.argv[1], Path(sys.argv[2]), sys.argv[3:] or [n for n in CHECKS if n != "vitrine"]
    out.mkdir(parents=True, exist_ok=True)
    accused = broken = 0
    for name in names:
        try:
            found = CHECKS[name](variant)
        except Exception:
            broken += 1
            print(f"QUEBROU {name} {variant}\n{traceback.format_exc()}", flush=True)
            continue
        print(f"{'ACUSA' if found else 'limpo'} {name} {variant}", flush=True)
        for i, (text, image) in enumerate(found):
            print(f"    {text}")
            if i == 0:
                image.save(out / f"{name}-{variant}.png")
        accused += bool(found)
    return 2 if broken else int(accused > 0)


if __name__ == "__main__":
    sys.exit(main())

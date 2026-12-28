#!/usr/bin/env python3
"""Measure Plasma's cost on the current desktop, to compare a theme with Breeze.

Subcommands:
  sessao   restart plasmashell, then measure idle memory/CPU, CPU while the
           pointer sweeps the bottom panel, and plasmashell frame times.
  login    read the startup time of the current login from systemd (run once
           after each fresh login).
  comparar check a theme run against a Breeze run using the budget below
           (memory and login +5%, no idle CPU increase, no slow frames).

Results are JSON files in tests/medicoes/. Needs: ydotool (with access to
/dev/uinput), systemd user session, journalctl. Run inside the Plasma session
being measured.
"""
import argparse, json, os, re, signal, statistics, subprocess, sys, time
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT_DIR = REPO / "tests" / "medicoes"
TICK = os.sysconf("SC_CLK_TCK")
SHELL_UNIT = "plasma-plasmashell.service"
FRAME_RULE = "qt.scenegraph.time.renderloop.debug=true"
FRAME_RE = re.compile(r"rendered (?:with '\w+' renderloop )?in \d+ ?ms, sync=(\d+), render=(\d+)")


def run(*cmd, check=True):
    return subprocess.run(cmd, check=check, capture_output=True, text=True).stdout.strip()


def pid(name):
    out = run("pgrep", "-u", str(os.getuid()), "-x", name, check=False).split()
    if len(out) != 1:
        sys.exit(f"expected one {name} process, found {len(out)}")
    return int(out[0])


def mem_kib(p):
    """PSS when readable; kwin_wayland has capabilities, so its smaps is closed and RSS is used."""
    try:
        text, key = Path(f"/proc/{p}/smaps_rollup").read_text(), "Pss:"
    except PermissionError:
        text, key = Path(f"/proc/{p}/status").read_text(), "VmRSS:"
    for line in text.splitlines():
        if line.startswith(key):
            return int(line.split()[1])
    raise RuntimeError(f"no {key} line")


def mem_kind(p):
    try:
        Path(f"/proc/{p}/smaps_rollup").read_bytes()
        return "pss"
    except PermissionError:
        return "rss"


def cpu_ticks(p):
    fields = Path(f"/proc/{p}/stat").read_text().rsplit(")", 1)[1].split()
    return int(fields[11]) + int(fields[12])  # utime + stime


def restart_shell(settle):
    run("systemctl", "--user", "restart", SHELL_UNIT)
    time.sleep(settle)


def window(procs, seconds, during=None):
    """Sample PSS every 5 s and CPU over the whole window; `during` runs in the meantime."""
    start = {n: cpu_ticks(p) for n, p in procs.items()}
    t0 = time.monotonic()
    pss = {n: [] for n in procs}
    if during:
        during(seconds, lambda: [pss[n].append(mem_kib(p)) for n, p in procs.items()])
    else:
        while time.monotonic() - t0 < seconds:
            for n, p in procs.items():
                pss[n].append(mem_kib(p))
            time.sleep(5)
    elapsed = time.monotonic() - t0
    return {
        n: {
            "mem_mib_mediana": round(statistics.median(pss[n]) / 1024, 1),
            "mem_tipo": mem_kind(p),
            "cpu_pct": round(100 * (cpu_ticks(p) - start[n]) / TICK / elapsed, 2),
        }
        for n, p in procs.items()
    }


KWIN_INPUT = ("org.kde.KWin", "/org/kde/KWin/InputDevice")


def showing_desktop():
    return run("busctl", "--user", "get-property", "org.kde.KWin", "/KWin", "org.kde.KWin",
               "showingDesktop").endswith("true")


def show_desktop(on):
    """Set KWin's Show Desktop, so no window covers the panel or keeps the compositor busy."""
    run("busctl", "--user", "call", "org.kde.KWin", "/KWin", "org.kde.KWin",
        "showDesktop", "b", "true" if on else "false")


class Pointer:
    """Drive the pointer through a private ydotoold, with pointer acceleration off for its device."""

    def __init__(self):
        self.sock = f"{os.environ['XDG_RUNTIME_DIR']}/flexoki-medicao.ydotool"
        self.env = {**os.environ, "YDOTOOL_SOCKET": self.sock}
        self.daemon = subprocess.Popen(["ydotoold", "-p", self.sock],
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)
        try:
            self._flat_acceleration()
        except BaseException:
            self.close()
            raise

    def _flat_acceleration(self):
        """Without this, libinput scales each move by speed and the panel is missed."""
        names = re.findall(r"event\d+", run("busctl", "--user", "get-property", *KWIN_INPUT,
                                             "org.kde.KWin.InputDeviceManager", "devicesSysNames"))
        for n in names:
            path = f"{KWIN_INPUT[1]}/{n}"
            name = run("busctl", "--user", "get-property", KWIN_INPUT[0], path,
                       "org.kde.KWin.InputDevice", "name", check=False)
            if "ydotoold" in name:
                for prop, val in (("pointerAccelerationProfileFlat", "true"), ("pointerAcceleration", "0")):
                    sig = "b" if val == "true" else "d"
                    run("busctl", "--user", "set-property", KWIN_INPUT[0], path,
                        "org.kde.KWin.InputDevice", prop, sig, val)
                return
        sys.exit("ydotoold virtual device not found in KWin")

    def move(self, x, y):
        subprocess.run(["ydotool", "mousemove", "-x", str(x), "-y", str(y)],
                       env=self.env, check=True, capture_output=True)

    def to_bottom_left(self):
        self.move(-10000, -10000)
        self.move(0, 10000)  # moves stop at the screen edges

    def sweep(self, seconds, sample, y_from_bottom, x_from, x_to, step=12):
        """Back-and-forth along the bottom panel, ~60 moves/s; `sample` every ~5 s."""
        self.to_bottom_left()
        self.move(x_from, 0)
        for _ in range(30):  # keep pushing past KWin's edge barrier to reveal an auto-hidden panel
            self.move(0, 10)
            time.sleep(1 / 30)
        time.sleep(0.5)
        self.move(0, -y_from_bottom)
        x, direction, t0, last = x_from, 1, time.monotonic(), 0.0
        while (now := time.monotonic()) - t0 < seconds:
            if now - last >= 5:
                sample()
                last = now
            if not x_from <= x + direction * step <= x_to:
                direction = -direction
            self.move(direction * step, 0)
            x += direction * step
            time.sleep(1 / 60)
        if last == 0.0:
            sample()

    def close(self):
        self.daemon.send_signal(signal.SIGTERM)
        try:
            self.daemon.wait(5)
        except subprocess.TimeoutExpired:
            self.daemon.kill()


def frame_times(pointer, args):
    """Restart plasmashell with Qt render timing on, sweep, read the journal, restore."""
    previous = next((line.split("=", 1)[1] for line in run("systemctl", "--user", "show-environment").splitlines()
                     if line.startswith("QT_LOGGING_RULES=")), None)
    run("systemctl", "--user", "set-environment", f"QT_LOGGING_RULES={FRAME_RULE}")
    try:
        restart_shell(args.assentar)
        since = f"@{time.time():.0f}"
        pointer.sweep(args.quadros, lambda: None, args.altura_painel, args.x_inicio, args.x_fim)
        log = run("journalctl", "--user", "-u", SHELL_UNIT, "--since", since, "-o", "cat", "--no-pager")
    finally:
        if previous is None:
            run("systemctl", "--user", "unset-environment", "QT_LOGGING_RULES")
        else:
            run("systemctl", "--user", "set-environment", f"QT_LOGGING_RULES={previous}")
        restart_shell(5)
    work = sorted(int(s) + int(r) for s, r in FRAME_RE.findall(log))
    if not work:
        return {"quadros": 0, "aviso": "no render timing lines found in the journal"}
    return {
        "quadros": len(work),
        "trabalho_ms_p50": statistics.median(work),
        "trabalho_ms_p95": work[int(0.95 * (len(work) - 1))],
        "trabalho_ms_max": work[-1],
        "acima_de_16ms": sum(w > 16 for w in work),
    }


def kde_setting(key):
    return run("kreadconfig6", "--file", "kdeglobals", "--group", "KDE" if key == "LookAndFeelPackage" else "General",
               "--key", key, check=False)


def save(kind, label, data):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
    path = OUT_DIR / f"{stamp}-{kind}-{label}.json"
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print(path.relative_to(REPO))
    print(json.dumps(data, indent=2, ensure_ascii=False))


def cmd_sessao(args):
    info = {
        "rotulo": args.rotulo,
        "data": datetime.now().isoformat(timespec="seconds"),
        "look_and_feel": kde_setting("LookAndFeelPackage"),
        "esquema_de_cores": kde_setting("ColorScheme"),
        "plasma": run("plasmashell", "--version"),
        "parametros": {k: v for k, v in vars(args).items() if k != "func"},
    }
    was_showing = showing_desktop()
    show_desktop(True)
    pointer = None
    try:
        restart_shell(args.assentar)
        procs = {"plasmashell": pid("plasmashell"), "kwin": pid("kwin_wayland")}
        pointer = Pointer()
        pointer.to_bottom_left()
        pointer.move(960, -700)  # park the pointer away from the panel
        info["repouso"] = window(procs, args.repouso)
        sweep = lambda s, sample: pointer.sweep(s, sample, args.altura_painel, args.x_inicio, args.x_fim)
        info["hover"] = window(procs, args.hover, during=sweep)
        if args.quadros:
            info["quadros_plasmashell"] = frame_times(pointer, args)
    finally:
        try:
            if pointer:
                pointer.close()
        finally:
            show_desktop(was_showing)
    save("sessao", args.rotulo, info)


def unit_ts(unit, prop):
    return int(run("systemctl", "--user", "show", unit, "-p", prop, "--value") or 0)


def cmd_login(args):
    start = unit_ts("plasma-kwin_wayland.service", "ExecMainStartTimestampMonotonic")
    ready = unit_ts("plasma-workspace.target", "ActiveEnterTimestampMonotonic")
    if not (start and ready > start):
        sys.exit("startup timestamps not available; run this in a fresh Plasma login")
    save("login", args.rotulo, {
        "rotulo": args.rotulo,
        "data": datetime.now().isoformat(timespec="seconds"),
        "look_and_feel": kde_setting("LookAndFeelPackage"),
        "login_s": round((ready - start) / 1e6, 2),
    })


def cmd_comparar(args):
    """Budget: memory and login +5%, no idle CPU increase, no slow frames."""
    base, theme = (json.loads(Path(p).read_text()) for p in (args.base, args.tema))
    checks = []
    if "repouso" in base:
        for proc in ("plasmashell", "kwin"):
            b, t = base["repouso"][proc], theme["repouso"][proc]
            if proc == "plasmashell":
                checks.append((f"{proc} memory", t["mem_mib_mediana"], b["mem_mib_mediana"] * 1.05))
            checks.append((f"{proc} idle CPU %", t["cpu_pct"], b["cpu_pct"] + args.tolerancia_cpu))
        fb, ft = base.get("quadros_plasmashell", {}), theme.get("quadros_plasmashell", {})
        if fb.get("quadros") and ft.get("quadros"):
            checks.append(("frames over 16 ms", ft["acima_de_16ms"], fb["acima_de_16ms"]))
        else:  # a missing measurement must not pass, nor count as zero slow frames
            where = "base" if not fb.get("quadros") else "theme"
            checks.append((f"frame data present in {where}", 0, -1))
    else:
        checks.append(("login s", theme["login_s"], base["login_s"] * 1.05))
    failed = 0
    for name, value, limit in checks:
        ok = value <= limit
        failed += not ok
        print(f"{'OK  ' if ok else 'FAIL'} {name}: {value} (limit {round(limit, 2)})")
    sys.exit(1 if failed else 0)


def label(text):
    """Labels become part of the result file name; checked before a 9-minute run, not after."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", text):
        raise argparse.ArgumentTypeError("use lowercase letters, digits and hyphens")
    return text


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(required=True)
    s = sub.add_parser("sessao", help="idle, hover and frame measurement")
    s.add_argument("rotulo", type=label, help="label for the run, e.g. breeze or flexoki-rams")
    s.add_argument("--repouso", type=int, default=300, help="idle seconds (default 300)")
    s.add_argument("--hover", type=int, default=60, help="hover seconds (default 60)")
    s.add_argument("--quadros", type=int, default=30, help="frame-timing hover seconds; 0 skips (default 30)")
    s.add_argument("--assentar", type=int, default=60, help="seconds to wait after restarting plasmashell")
    s.add_argument("--altura-painel", type=int, default=25, help="pointer distance from the bottom edge, px")
    s.add_argument("--x-inicio", type=int, default=80)
    s.add_argument("--x-fim", type=int, default=1100)
    s.set_defaults(func=cmd_sessao)
    l = sub.add_parser("login", help="startup time of the current login")
    l.add_argument("rotulo", type=label)
    l.set_defaults(func=cmd_login)
    c = sub.add_parser("comparar", help="check a theme run against a Breeze run")
    c.add_argument("base")
    c.add_argument("tema")
    c.add_argument("--tolerancia-cpu", type=float, default=0.1,
                   help="idle CPU noise allowed, percentage points (default 0.1)")
    c.set_defaults(func=cmd_comparar)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

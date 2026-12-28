# Performance measurement

How to check the performance budget in `DESIGN.md` with `scripts/medir-desempenho.py`.

## Requirements

- A Plasma Wayland session on the `flexoki-test` account (Fedora 44, Plasma 6.8.2 when written).
- `ydotool` (provides `ydotool` and `ydotoold`) and `/dev/uinput` writable by the account. On Fedora the logged-in user gets this through a `uaccess` ACL; check with `getfacl /dev/uinput`.
- Python 3, `busctl`, `systemctl`, `journalctl`, `pgrep`, `kreadconfig6`, and `lookandfeeltool` to switch themes.
- Labels use lowercase letters, digits and hyphens.

## What the script does

`sessao <rotulo>`:

1. Turns on KWin's *Show Desktop*, so no window covers the panel or keeps the compositor busy, and restores its previous state at the end, also after an error.
2. Restarts `plasmashell` and waits 60 s, so every run starts from the same state.
3. **Idle**, 300 s: memory every 5 s (median) and average CPU of `plasmashell` and `kwin_wayland`.
4. **Hover**, 60 s: the pointer sweeps the bottom panel back and forth, about 60 moves per second, while the same numbers are taken.
5. **Frames**, 30 s: restarts `plasmashell` with Qt's render-loop timing on, repeats the sweep, reads the frame times from the journal, then restarts `plasmashell` without it.

`login <rotulo>`: time from the start of `kwin_wayland` to `plasma-workspace.target`, read from systemd. Run it right after a fresh login.

`comparar <breeze.json> <tema.json>`: prints `OK` or `FAIL` for each budget line and exits with 1 on any failure. A session file without frame data fails the frames line instead of being skipped.

Results are saved as JSON in `tests/medicoes/AAAA-MM-DD-HHMMSS-<tipo>-<rotulo>.json`, which Git ignores: they belong to the machine that measured.

## Running a comparison

1. Apply Breeze Dark: `lookandfeeltool -a org.kde.breezedark.desktop`. Close every application except the terminal that will run the script.
2. Run three times: `scripts/medir-desempenho.py sessao breeze`. Keep the run with the median `plasmashell` idle memory.
3. Log out and in three times, running `scripts/medir-desempenho.py login breeze` after each login. Keep the median.
4. Apply Flexoki-Rams and repeat steps 2 and 3 with the label `flexoki-rams`.
5. Compare: `scripts/medir-desempenho.py comparar tests/medicoes/<breeze>.json tests/medicoes/<flexoki-rams>.json`.

Don't touch the mouse or keyboard during a run. A `sessao` run takes about 9 minutes.

## Readings so far

One short run on the author's daily desktop, with other applications open (2026-12-28, Fedora 45, Plasma 6.8.4, dark; `--assentar 25 --repouso 60 --hover 20 --quadros 12`). It is not a comparison: Breeze has not been measured, so nothing here says the theme is lighter or heavier than it.

| | `plasmashell` | `kwin_wayland` |
|---|---|---|
| Memory at rest | 263 MiB (PSS) | 287 MiB (RSS) |
| CPU at rest | 0.12% of a core | 0.52% |
| CPU while sweeping the dock | 10.4% | 8.2% |

Dock frames: 1735, none over 16 ms, the slowest 8 ms. Login: 2.6 s.

## How to read the numbers

- **Memory.** `plasmashell` is measured as PSS, which splits shared libraries fairly. `kwin_wayland` runs with extra capabilities, so the kernel hides its `smaps`; RSS is used for it instead (`mem_tipo` says which). The budget checks only `plasmashell` memory.
- **CPU.** Percent of one core, averaged over the window. Idle `kwin` CPU depends on anything that animates on screen, so close applications first. `comparar` allows 0.1 percentage points of noise (`--tolerancia-cpu`).
- **Frames.** `trabalho_ms` is the time Qt spent syncing and rendering each `plasmashell` frame, excluding the wait for the screen's refresh. Above 16 ms, a 60 Hz frame is missed. Only frames that actually changed are drawn, so the count depends on the dock design; compare `acima_de_16ms`, not the count.
- The KWin on-screen FPS counter is not readable by a script; it is not used.

## Side effects

- `plasmashell` restarts three times per run. Open widgets and popups close.
- `QT_LOGGING_RULES` in the systemd user environment is set during the frames phase and then restored to what it was.
- The pointer ends the run over the panel.
- KWin saves a flat pointer-acceleration profile for `ydotoold virtual device` in `~/.config/kcminputrc`. It applies only to that virtual device, not to the real mouse or touchpad.
- The panel in this account auto-hides; the script pushes the pointer against the bottom edge to reveal it before sweeping.

# Compatibility and updates

## Target

The project targets KDE Plasma 6. Research currently uses the Plasma 6.7 and Qt 6.11 documentation as a development reference. No release compatibility matrix is certified yet.

## Maintenance strategy

- Reuse public KDE/Qt APIs and Breeze resources where possible.
- Keep a small set of explicit overrides rather than a full copy of the desktop.
- Record the upstream revision and license for reused resources.
- Review overridden files when their upstream component changes.
- Test new inherited elements for visual consistency.
- Adapt or rebuild native modules when their API or compatibility requires it.

A Breeze fallback can supply missing Plasma Style assets; it does not merge upstream fixes into files this theme overrides. QML changes, new states and native module compatibility need their own checks.

## Plasma updates

What each part is built from, and what an update can change:

| Part | Built from | After a Plasma update |
|---|---|---|
| Window decoration and application style (`src/breeze-modificado/`) | Breeze 6.8.2, forked | Diff the folder against the new Breeze tarball and reapply the list in its README. The login check (`scripts/verificar-dock-no-login.sh`) warns when Plasma, Qt or KDecoration changed. |
| Plasma Style frames (`src/plasma/desktoptheme/flexoki-rams/**/*.svgz`) | the installed Breeze, read by `scripts/gerar-molduras.py` | `python3 scripts/ver-mudancas-do-upstream.py`, then regenerate what it lists. |
| Plasma Style rows, open-icon mark and tasks (`.../widgets/viewitem.svgz`, `.../widgets/tabbar.svgz`, `.../widgets/tasks.svgz`) | Breeze's element IDs and margins, copied into `scripts/gerar-itens.py` | `python3 tests/verificar-molduras.py` lists a missing ID; compare the margins in `TAB_MARGINS` with the new `tabbar.svgz`. |
| Plasma Style tray icons (`.../icons/*.svgz`) | the installed Breeze, read by `scripts/gerar-icones.py` | The same script. |
| Dock task manager backend (`.../org.pvca.flexokidock/native/`) | built against the installed `plasma-workspace` libraries | Rebuilt by `install.sh`; the login check warns when it is stale. |

`python3 scripts/ver-mudancas-do-upstream.py` regenerates the frames and tray icons into a temporary folder from the Breeze that is installed now and lists the files whose content differs from the committed ones. It prints the Plasma version now beside the Breeze version the fork was made from. Exit 0 means nothing generated would change.

## Release checks

Record supported Plasma/Qt versions, dependencies and architecture for compiled modules. Verify appearance, keyboard interaction, dock sizing, notifications, scaling and resource use. Keep package versions, migration notes and a recoverable previous release.

Updating appearance must preserve layout and preferences. Layout installation, if offered, must be a separate explicit operation.

# Official development references

- [KDE Plasma themes and plugins](https://develop.kde.org/docs/plasma/): component overview.
- [Creating a Plasma Style](https://develop.kde.org/docs/plasma/theme/quickstart/): structure and starting point.
- [Understanding Plasma Styles](https://develop.kde.org/docs/plasma/theme/theme-details/): metadata and Breeze fallback.
- [Theme elements reference](https://develop.kde.org/docs/plasma/theme/theme-elements/): SVG integration contracts.
- [Porting themes to Plasma 6](https://develop.kde.org/docs/plasma/theme/theme-porting-to-plasma6/): migration reference; compare examples with the actual target version.
- [Testing widgets](https://develop.kde.org/docs/plasma/widget/testing/): widget development tools.
- [Widget configuration](https://develop.kde.org/docs/plasma/widget/configuration/): configuration model and controls.
- [Icon Theme Specification](https://specifications.freedesktop.org/icon-theme/latest/): naming, directories, inheritance and scaling.
- [Qt Quick performance guidance](https://doc.qt.io/qt-6.11/qtquick-performance.html): measurement and optimization.
- [Qt QML profiling](https://doc.qt.io/qt-6.11/qtquick-profiling.html): profiling infrastructure.

### Top bar (macOS menu bar), read 2026-11-20

- [Bjango, Designing macOS menu bar extras](https://bjango.com/articles/designingmenubarextras/) (2022): the menu bar is 24 pt on Big Sur, extras get a 22 pt working area and about 16 pt circular glyphs, with no padding around the glyph; extras are monochrome template images tinted by the system, and Reduce Transparency turns the bar into a flat gray. It gives no inter-item spacing, clock type size or bold app name.
- [Apple HIG, The menu bar](https://developer.apple.com/design/human-interface-guidelines/the-menu-bar): the page body could not be fetched (client-rendered), so only the search summary was read: the Apple menu on the leading side, menu bar extras on the trailing side.
- [WhiteSur KDE](https://github.com/vinceliuice/WhiteSur-kde) and the Plasma forum thread [How can I set the global top bar like macbook](https://discuss.kde.org/t/how-can-i-set-the-global-top-bar-like-macbook/19040): the usual Plasma recipe is a flush translucent top panel with launcher, global menu, spacer and tray. Not read in depth.

Documentation URLs and maintenance branches can change. Record immutable upstream revisions when importing resources and verify their target API. Research references do not establish that a tool is installed or a feature has been tested.

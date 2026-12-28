# Icon themes

- `flexoki-rams`: line symbols (Lucide), blue glass folders and the application icons for a light desktop.
- `flexoki-rams-dark`: only the application icons that change on a dark desktop, on graphite plates instead of paper; the rest comes from `flexoki-rams`. The dark Global Theme selects it.

The application icons in `apps/SIZE` cover the KDE applications. They are finished pictures (2026-12-28). From 40 px up they were rendered with an image model (Google Gemini) from the drawings in `scripts/icones_padrao.py`, then cut to the standard plate and pulled to the Flexoki hues; at 32 px and under most are those drawings themselves, simplified, because the detail turns to noise. No script here can redraw the larger ones. The links beside them are the other names applications ask for.

Kate's icon is the exception: the model redrew the bird of Breeze's `kate.svg`, every size comes from that picture, and it keeps Breeze's icon license (`docs/LICENSING.md`). Its plate is blue, so both themes share it.

Applications outside KDE keep the icon theme you already use: third-party logos are not shipped here.

`tests/verificar-icones-de-app.py` checks sizes, plates, names and the match between the two themes.

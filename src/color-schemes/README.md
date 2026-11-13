# Color schemes

KDE color schemes for both variants, with the same sections and keys as Breeze's `BreezeDark.colors`:

- `FlexokiRamsDark.colors`: Flexoki Coeso with the changes listed in `docs/DESIGN.md`.
- `FlexokiRamsLight.colors`: the same roles filled with the official Flexoki light scale.

Check contrast after any change:

```bash
tests/verificar-contraste.py src/color-schemes/*.colors
```

To try one on the current desktop, copy it to `~/.local/share/color-schemes/` and run `plasma-apply-colorscheme FlexokiRamsDark`. Go back with `plasma-apply-colorscheme BreezeDark`.

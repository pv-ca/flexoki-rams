#!/usr/bin/env python3
"""Write the color themes of KDE's text editors (KWrite, Kate, KDevelop) from the color schemes and the Flexoki scale.

  scripts/gerar-tema-do-editor.py           write src/editor/FlexokiRams{Dark,Light}.theme
  scripts/gerar-tema-do-editor.py --check   write nothing; fail if the committed files differ from this output

The editors pick, on their own, the installed theme whose background is the color scheme's View background, so the two
must stay equal. Syntax colors follow Flexoki's published roles (https://stephango.com/flexoki), each at the first step
from 400 (dark) or 600 (light) that reads at 4.5:1 on the page and on the current line.
"""
import configparser
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCALE = json.loads((ROOT / "scripts/dados/flexoki-estendido.json").read_text())["cores"]
BASE = {200: "CECDC3", 300: "B7B5AC", 500: "878580", 700: "575653", 800: "403E3C"}  # the extended file has the hues only
SCALE |= {f"base-{n}": value for n, value in BASE.items()}
MIN_TEXT = 4.5
STYLES = {  # Flexoki role -> the editor's text styles
    "green": ["Keyword", "ControlFlow", "Import"],
    "orange": ["Function", "BuiltIn", "SpecialChar"],
    "blue": ["Variable", "Attribute", "Others"],
    "cyan": ["String", "VerbatimString", "SpecialString", "Char"],
    "purple": ["DecVal", "BaseN", "Float"],
    "yellow": ["Constant", "DataType", "Information"],
    "magenta": ["Preprocessor", "Extension", "Annotation", "RegionMarker"],
    "red": ["Warning", "Alert", "Error"],
}
BOLD = {"ControlFlow", "Alert"}


def luminance(color):
    c = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def theme(variant):
    dark = variant == "Dark"
    cfg = configparser.ConfigParser(interpolation=None, strict=False)
    cfg.optionxform = str
    cfg.read(ROOT / f"src/color-schemes/FlexokiRams{variant}.colors")

    def scheme(group, key):
        return "#%02x%02x%02x" % tuple(map(int, cfg[f"Colors:{group}"][key].split(",")))

    def step(hue, n):
        return "#" + SCALE[f"{hue}-{n}"].lower()

    page, line = scheme("View", "BackgroundNormal"), scheme("View", "BackgroundAlternate")
    text, quiet = scheme("View", "ForegroundNormal"), scheme("View", "ForegroundInactive")
    faint = step("base", 800 if dark else 200)
    selection = step("blue", 800 if dark else 100)

    def readable(hue):
        steps = (400, 300, 200, 150, 100) if dark else (600, 700, 800, 850, 900)
        return next(c for c in (step(hue, n) for n in steps) if min(ratio(c, page), ratio(c, line)) >= MIN_TEXT)

    colors = {"Normal": text, "Operator": quiet, "Comment": quiet, "Documentation": quiet, "CommentVar": quiet}
    colors |= {style: readable(hue) for hue, styles in STYLES.items() for style in styles}
    styles = {}
    for name, color in colors.items():
        assert ratio(color, page) >= MIN_TEXT and ratio(text, selection) >= MIN_TEXT, f"{variant} {name}: hard to read"
        styles[name] = {"text-color": color, "selected-text-color": text} | ({"bold": True} if name in BOLD else {})
    styles["Error"]["underline"] = True
    accent, soft = (400, 800) if dark else (600, 100)
    editor = {
        "BackgroundColor": page, "CurrentLine": line, "IconBorder": page, "Separator": page, "TextSelection": selection,
        "LineNumbers": quiet, "CurrentLineNumber": text, "IndentationLine": faint, "TabMarker": faint, "WordWrapMarker": faint,
        "CodeFolding": selection, "BracketMatching": step("base", 700 if dark else 300),
        "SearchHighlight": step("yellow", soft), "ReplaceHighlight": step("green", soft),
        "ModifiedLines": step("orange", accent), "SavedLines": step("green", accent), "SpellChecking": step("red", accent),
        "MarkBookmark": step("blue", accent), "MarkBreakpointActive": step("red", accent),
        "MarkBreakpointReached": step("yellow", accent), "MarkBreakpointDisabled": step("magenta", accent),
        "MarkExecution": step("base", 500), "MarkWarning": step("orange", accent), "MarkError": step("red", accent),
        "TemplateBackground": line, "TemplatePlaceholder": step("green", soft),
        "TemplateFocusedPlaceholder": step("cyan", soft), "TemplateReadOnlyPlaceholder": step("red", soft),
    }
    for name in ("SearchHighlight", "ReplaceHighlight", "BracketMatching"):
        assert ratio(text, editor[name]) >= MIN_TEXT, f"{variant} {name}: text hard to read on it"
    meta = {"name": f"Flexoki-Rams {variant}", "revision": 1, "copyright": ["2026 Paulo V.", "Flexoki palette: Steph Ango"],
            "license": "LGPL-2.1-or-later AND MIT"}  # the SPDX tags are in REUSE.toml
    return json.dumps({"metadata": meta, "text-styles": styles, "editor-colors": editor}, indent=4) + "\n"


if __name__ == "__main__":
    for variant in ("Dark", "Light"):
        out = ROOT / f"src/editor/FlexokiRams{variant}.theme"
        if "--check" in sys.argv:
            assert out.read_text() == theme(variant), f"{out.name}: differs from the generator's output"
        else:
            out.write_text(theme(variant))
        print(out.relative_to(ROOT))

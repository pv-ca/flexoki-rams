#!/usr/bin/env python3
"""Check that what the README points at exists: images, files, folders, anchors and the commands it tells people to run.

  tests/verificar-readme.py

A README that cites a script or an image that is gone is the most common way a project's front page rots.
Checks README.md and every Markdown file under docs/: relative links and image paths resolve, `#anchors` match a
heading, and every `./script`, `scripts/...` and `tests/...` path in a code block exists. Also that each Global
Theme id the README tells people to apply is a package in src/plasma/look-and-feel/.
"""
import re
import sys
from pathlib import Path
from urllib.parse import unquote

REPO = Path(__file__).resolve().parent.parent
errors = []


def anchors(md):
    out = set()
    for line in md.read_text().splitlines():
        m = re.match(r"#{1,6}\s+(.*)", line)
        if m:
            slug = re.sub(r"[^\w\s-]", "", m.group(1).strip().lower()).replace(" ", "-")
            out.add(slug)
    return out


def check_file(md):
    text = md.read_text()
    html_ids = set(re.findall(r'id="([^"]+)"', text))
    targets = re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r'(?:src|href)="([^"]+)"', text)
    for t in targets:
        if re.match(r"(https?:|mailto:)", t):
            continue
        path, _, frag = t.partition("#")
        dest = (md.parent / unquote(path)).resolve() if path else md
        if path and not dest.exists():
            errors.append(f"{md.relative_to(REPO)}: {t} does not exist")
        elif frag and dest.suffix == ".md" and frag not in anchors(dest) | html_ids:
            errors.append(f"{md.relative_to(REPO)}: {t} has no heading '{frag}'")


def check_commands():
    text = (REPO / "README.md").read_text()
    for block in re.findall(r"```bash\n(.*?)```", text, re.S):
        for word in re.findall(r"(?:\./|\b)((?:scripts|tests)/[\w./-]+|install\.sh|uninstall\.sh)", block):
            if not (REPO / word).exists():
                errors.append(f"README.md: a command uses {word}, which does not exist")
    for theme in re.findall(r"-a (org\.pvca\.flexoki-rams-\w+\.desktop)", text):
        if not (REPO / "src/plasma/look-and-feel" / theme).is_dir():
            errors.append(f"README.md: Global Theme {theme} is not in src/plasma/look-and-feel/")


for md in [REPO / "README.md", *sorted((REPO / "docs").glob("*.md"))]:
    check_file(md)
check_commands()
for e in errors:
    print("FAIL:", e)
print(f"{len(errors)} problem(s)" if errors else "ok: every link, image, anchor, command path and Global Theme id in the README and docs exists")
sys.exit(1 if errors else 0)

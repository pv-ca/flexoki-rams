#!/usr/bin/env python3
"""Draw the standard KDE applications of Fedora in the Flexoki-Rams glass style (own drawings, no third-party logo).

The shipped icons (src/icons/README.md) use these drawings up to 32 px; the larger ones were rendered by an image model
from them, so they look richer than what this script writes.

Each icon is a plate and a few large layers, bottom first, on a 512 px canvas. One idea per icon, few parts. Keylines, so
every icon weighs the same: circle 344, square 300, tall 270 x 340, wide 344 x 270, all centered on 256, 256. A scene
(calendar, photo, chart) fills the plate instead.

Usage: scripts/icones_padrao.py OUT_DIR [NAME...]
"""
import argparse
import io
import math
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

import receita_de_icones as recipe

P, P2, P3 = "FFFFFF", "E6E4D9", "CECDC3"  # white, near to far
INK, INK2 = "1C1B1A", "575653"


def glass(drawing, top=P, bottom=P2, opacity=1):
    return drawing, top, bottom, opacity


def flat(drawing, top, bottom=None):
    """A mark printed on the layer below: no edge light, no shadow."""
    return drawing, top, bottom or top, None


def box(x, y, w, h, r=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/>'


def dot(x, y, r):
    return f'<circle cx="{x}" cy="{y}" r="{r}"/>'


def line(d, width):
    return f'<path d="{d}" fill="none" stroke="#000" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'


def shape(d, soft=0):
    """Filled path; `soft` rounds its corners by that many pixels, growing the shape by the same amount."""
    return f'<path d="{d}" fill-rule="evenodd" stroke="#000" stroke-width="{soft * 2}" stroke-linejoin="round"/>'


def ring(outer, inner, x=256, y=256):
    return shape("".join(f"M{x - r} {y}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0z" for r in (outer, inner)))


def slice_(start, end, outer, inner, x=256, y=256, soft=0):
    outer, inner = outer - soft, inner + soft
    at = lambda r, a: f"{x + r * math.sin(math.radians(a)):.1f} {y - r * math.cos(math.radians(a)):.1f}"
    big = int(end - start > 180)
    return shape(f"M{at(outer, start)}A{outer} {outer} 0 {big} 1 {at(outer, end)}L{at(inner, end)}"
                 f"A{inner} {inner} 0 {big} 0 {at(inner, start)}z", soft)


def gear(teeth, outer, root, hole):
    points = []
    for i in range(teeth):
        for turn, r in ((-.30, root), (-.19, outer), (.19, outer), (.30, root)):
            a = 2 * math.pi * (i + turn) / teeth
            points.append(f"{256 + (r - 5) * math.sin(a):.1f} {256 - (r - 5) * math.cos(a):.1f}")
    return shape("M" + "L".join(points) + f"zM{256 - hole} 256a{hole} {hole} 0 1 0 {2 * hole} 0a{hole} {hole} 0 1 0 {-2 * hole} 0z", 5)


def turned(angle, drawing):
    return f'<g transform="rotate({angle} 256 256)">{drawing}</g>'


SHIELD = "M256 92C300 124 350 138 402 140V256C402 340 342 392 256 422C170 392 110 340 110 256V140C162 138 212 124 256 92z"
WAVE = "M-20 330C70 330 90 230 150 230S230 330 280 300S350 130 400 130S470 210 540 210"
DISPLAY = shape("M218 330H294V392H218z") + box(166, 376, 180, 28, 14)
# name -> (plate, layers)
ICONS = {
    "org.kde.systemsettings": ("stone", [glass(gear(14, 172, 148, 104)), glass(dot(256, 256, 92), P, P2, .38), glass(ring(62, 28))]),
    "org.kde.discover": ("blue", [
        glass(line("M194 190V170a62 62 0 0 1 124 0V190", 26), P, "blue-100", .9),
        glass(shape("M126 176H386L402 366a34 34 0 0 1-34 36H144a34 34 0 0 1-34-36z", 8), P, "blue-50", .94),
        flat(line("M256 232V340M206 294L256 344L306 294", 34), "blue-400", "blue-600")]),
    "org.kde.dolphin": ("paper", [
        glass(shape("M88 160a36 36 0 0 1 36-36h84a36 36 0 0 1 26 11l22 23h132a36 36 0 0 1 36 36v150H88z"), "blue-500", "blue-700"),
        glass(box(122, 176, 268, 150, 18)), glass(box(88, 214, 336, 180, 38), "blue-300", "blue-500", .94)]),
    "org.kde.konsole": ("ink", [glass(line("M124 164L224 256L124 348", 50), P, P3),
                                glass(line("M276 348H388", 50), "green-300", "green-500")]),
    "org.kde.plasma-systemmonitor": ("ink", [
        glass(shape(WAVE + "V540H-20z"), "cyan-300", "cyan-700", .42), glass(line(WAVE, 22), "cyan-200", "cyan-400")]),
    "org.kde.spectacle": ("paper", [
        glass(line("M106 188V150a44 44 0 0 1 44-44h38M324 106h38a44 44 0 0 1 44 44v38M406 324v38a44 44 0 0 1-44 44h-38"
                   "M188 406h-38a44 44 0 0 1-44-44v-38", 36), INK2, INK),
        glass(dot(256, 256, 84), "red-300", "red-600")]),
    "org.kde.kwrite": ("paper", [
        flat(line("M104 164H408M104 226H408M104 288H408M104 350H408", 14), "878580"),
        glass(turned(45, box(216, 72, 80, 70, 24)), "red-300", "red-500"), glass(turned(45, box(216, 124, 80, 222)), "yellow-400", "yellow-600"),
        glass(turned(45, shape("M216 346H296L256 440z")), "FFFCF0", "yellow-100"),
        flat(turned(45, shape("M241 405H271L256 440z")), INK)]),
    "org.kde.kcalc": ("ink", [
        glass("".join(box(x, y, 94, 94, 47) for y in (98, 209, 320) for x in (98, 209)), P, P3, .62),
        glass(box(320, 98, 94, 94, 47) + box(320, 209, 94, 205, 47), "orange-300", "orange-500")]),
    "org.kde.okular": ("red", [
        glass(shape("M126 124a40 40 0 0 1 40-40h136l84 84v220a40 40 0 0 1-40 40H166a40 40 0 0 1-40-40z")),
        glass(shape("M302 84l84 84h-54a30 30 0 0 1-30-30z"), "red-100", "red-200"),
        flat(line("M180 236H332M180 296H332M180 356H262", 24), "red-400", "red-500")]),
    "org.kde.gwenview": ("sky", [
        glass(dot(346, 168, 50), "yellow-100", "yellow-300"),
        glass(shape("M190 560L352 268a24 24 0 0 1 42 0L600 560z", 10), "green-300", "green-600", .86),
        glass(shape("M-120 560L158 224a32 32 0 0 1 50 0L440 560z", 10), "green-400", "green-700", .84)]),
    "org.kde.elisa": ("magenta", [glass(
        shape("M204 140L384 100V160L204 200z", 12) + line("M206 150V352M382 112V314", 30)
        + '<ellipse cx="164" cy="356" rx="60" ry="50"/><ellipse cx="340" cy="318" rx="60" ry="50"/>', P, "magenta-50")]),
    "org.kde.dragonplayer": ("purple", [
        glass(dot(256, 256, 172), P, "purple-50", .95), flat(shape("M218 182L342 256L218 330z", 20), "purple-400", "purple-600")]),
    "org.kde.kamoso": ("shell", [
        glass(dot(256, 256, 176), INK2, "100F0F"), glass(dot(256, 256, 128), "blue-700", "blue-950"),
        glass(dot(256, 256, 84), "purple-400", "blue-400", .6), flat(dot(212, 206, 26), P, "blue-100")]),
    "org.kde.kmail2": ("blue", [
        glass(box(84, 128, 344, 256, 46), "blue-50", "blue-150", .88),
        glass(shape("M118 138H394a24 24 0 0 1 16 40L288 292a48 48 0 0 1-64 0L102 178a24 24 0 0 1 16-40z"), P, P, .97)]),
    "org.kde.korganizer": ("paper", [
        flat(box(0, 0, 512, 158), "red-400", "red-500"),
        flat("".join(dot(x, y, 25) for y in (222, 304, 386) for x in (136, 216, 296, 376)
                     if (x, y) not in ((296, 304), (136, 222), (376, 386))), P3, "B7B5AC"),
        glass(dot(296, 304, 40), "red-400", "red-600")]),
    "org.kde.kaddressbook": ("cyan", [
        glass(shape("M96 410a160 136 0 0 1 320 0a18 18 0 0 1-18 18H114a18 18 0 0 1-18-18z"), P, "cyan-50", .9),
        glass(dot(256, 176, 90), P, "cyan-50", .94)]),
    "org.kde.ark": ("paper", [
        glass(shape("M112 190H400V364a42 42 0 0 1-42 42H154a42 42 0 0 1-42-42z"), "yellow-400", "yellow-600"),
        glass(box(84, 112, 344, 104, 34), "yellow-600", "yellow-700"), glass(box(202, 268, 108, 40, 20), P, P2)]),
    "org.kde.kfind": ("stone", [
        glass(line("M326 326L396 396", 58), P, P3), glass(dot(222, 222, 118), "blue-100", "blue-300", .62), glass(ring(138, 100, 222, 222))]),
    "org.kde.kinfocenter": ("green", [
        glass("".join(line(f"M{v} 98V414M98 {v}H414", 28) for v in (190, 256, 322)), P, "green-100", .7),
        glass(box(128, 128, 256, 256, 48), P, "green-50"), glass(box(188, 188, 136, 136, 28), "green-300", "green-600")]),
    "org.kde.partitionmanager": ("ink", [
        glass(slice_(131, 351, 172, 78, soft=8), P, P3), glass(slice_(6, 68, 172, 78, soft=8), "orange-300", "orange-500"),
        glass(slice_(83, 116, 172, 78, soft=8), "blue-300", "blue-500")]),
    "org.kde.kdeconnect.app": ("cyan", [
        glass(box(88, 116, 292, 212, 36) + box(84, 344, 230, 32, 16), P, "cyan-50", .95),
        glass(box(276, 166, 152, 246, 38), P, "cyan-50"), flat(box(300, 192, 104, 170, 16), "cyan-300", "cyan-600")]),
    "org.kde.khelpcenter": ("blue", [
        glass(ring(172, 78)), glass("".join(slice_(a - 22, a + 22, 172, 78) for a in (45, 135, 225, 315)), "red-300", "red-600")]),
    "org.kde.kwalletmanager": ("paper", [
        glass(box(120, 104, 272, 150, 30), "cyan-300", "cyan-500"), glass(box(108, 138, 296, 150, 30), "yellow-200", "yellow-400"),
        glass(box(84, 176, 344, 228, 48), "orange-400", "orange-600", .94),
        glass(shape("M428 240H338a50 50 0 0 0 0 100H428z"), "orange-200", "orange-400"), flat(dot(342, 290, 17), P)]),
    "org.kde.plasma-welcome": ("dawn", [
        glass(dot(256, 262, 104), "FFFCF0", "yellow-200"),
        glass(shape("M-20 300C80 236 190 250 270 296S430 340 540 280V540H-20z"), "blue-200", "blue-500", .8),
        glass(shape("M-20 380C90 340 180 400 280 390S440 340 540 370V540H-20z"), "blue-400", "blue-700", .8)]),
    "org.kde.filelight": ("paper", [
        glass(slice_(4, 86, 174, 128, soft=6), "cyan-400", "cyan-600"), glass(slice_(154, 226, 174, 128, soft=6), "orange-400", "orange-600"),
        glass(slice_(254, 336, 174, 128, soft=6), "red-300", "red-500"),
        glass(slice_(4, 146, 120, 66, soft=6), "cyan-300", "cyan-400"), glass(slice_(154, 246, 120, 66, soft=6), "orange-300", "orange-400"),
        glass(slice_(254, 356, 120, 66, soft=6), "yellow-300", "yellow-400"), glass(dot(256, 256, 54), "blue-300", "blue-600")]),
    "firewall-config": ("red", [
        glass(shape(SHIELD, 6)), flat(line("M130 204H382M118 284H394M204 124V204M308 124V204M256 204V284M176 284V360M336 284V360M160 360H352"
                                         "M256 360V414", 16), "red-300", "red-500")]),
    "org.kde.kcharselect": ("cyan", [glass(line("M108 396H196V350A130 130 0 1 1 316 350V396H404", 50), P, "cyan-50")]),
    "org.kde.kdebugsettings": ("paper", [
        glass(line("M108 196L160 226M404 196L352 226M100 290H160M412 290H352M116 388L168 350M396 388L344 350", 28)
              + dot(256, 140, 66), INK2, INK),
        glass(shape("M256 156a116 134 0 0 1 0 268a116 134 0 0 1 0-268z"), "red-300", "red-600"),
        flat(line("M256 170V410", 16) + dot(204, 248, 23) + dot(308, 248, 23) + dot(204, 332, 23) + dot(308, 332, 23), INK)]),
    "org.kde.kjournaldbrowser": ("ink", [
        glass(line("M216 152H400M216 256H352M216 360H384", 44), P, P3), glass(dot(124, 152, 32), "green-300", "green-500"),
        glass(dot(124, 256, 32), "yellow-300", "yellow-500"), glass(dot(124, 360, 32), "red-300", "red-500")]),
    "org.kde.kmenuedit": ("magenta", [
        glass(box(88, 98, 336, 88, 36), P, "magenta-50", .8), glass(box(88, 326, 336, 88, 36), P, "magenta-50", .8),
        glass(box(88, 212, 336, 88, 36), P, "magenta-50"),
        flat(box(112, 236, 40, 40, 13), "magenta-400", "magenta-500"), flat(line("M188 256H338", 24), "magenta-300"),
        flat(box(112, 122, 40, 40, 13) + box(112, 350, 40, 40, 13), "magenta-400", "magenta-500"),
        flat(line("M188 142H308M188 370H358", 24), "magenta-300")]),
    "org.kde.krfb": ("green", [
        glass(DISPLAY, P, "green-100", .8), glass(box(84, 100, 344, 248, 44)),
        flat(line("M190 236a92 92 0 0 1 132 0M150 192a150 150 0 0 1 212 0", 28) + dot(256, 288, 26), "green-400", "green-600")]),
    "org.kde.krdc": ("blue", [
        glass(DISPLAY, P, "blue-100", .8), glass(box(84, 100, 344, 248, 44)),
        flat(box(108, 124, 296, 200, 24), "blue-600", "blue-800"), glass(shape("M214 158L330 218L278 238L250 290z", 10))]),
    "org.kde.drkonqi.coredump.gui": ("orange", [
        glass(shape("M256 126L394 366H118z", 34), P, "orange-50"),
        flat(line("M256 204V284", 40) + dot(256, 342, 24), "orange-400", "orange-600")]),
    "org.kde.plasma.emojier": ("blue", [
        glass(dot(256, 256, 172), "yellow-50", "yellow-200"),
        flat(dot(196, 214, 25) + dot(316, 214, 25) + line("M170 298a100 100 0 0 0 172 0", 30), "yellow-900")]),
    "org.kde.kmahjongg": ("green", [
        glass(box(138, 100, 256, 328, 48), "green-100", "green-300"), glass(box(118, 84, 256, 328, 48)),
        flat(line("M178 190H314V292H178zM246 140V356", 30), "red-400", "red-500")]),
    "org.kde.kmines": ("shell", [
        glass(line("M256 98V414M98 256H414M146 146L366 366M366 146L146 366", 36), INK2, INK),
        glass(dot(256, 256, 126), INK2, "100F0F"), flat(dot(212, 206, 28), P, P3)]),
    "org.kde.kmouth": ("orange", [
        glass(shape("M138 96H374a54 54 0 0 1 54 54V292a54 54 0 0 1-54 54H250L166 418a10 10 0 0 1-16-8V346H138a54 54 0 0 1-54-54V150a54 54 0 0 1 54-54z"),
              P, "orange-50"), flat(line("M160 202V240M208 168V274M256 146V296M304 178V264M352 202V240", 28), "orange-400", "orange-600")]),
    "org.kde.kpat": ("green", [
        glass(turned(-14, box(112, 104, 214, 300, 38)), "red-300", "red-500"), glass(box(202, 106, 214, 300, 38)),
        flat(shape("M309 176C330 212 376 234 376 278a37 37 0 0 1-59 28L332 346H286L301 306a37 37 0 0 1-59-28C242 234 288 212 309 176z", 2),
             INK2, INK)]),
    "org.kde.neochat": ("paper", [
        glass(shape("M138 96H298a54 54 0 0 1 54 54V240a54 54 0 0 1-54 54H200L134 346a8 8 0 0 1-13-6V291a54 54 0 0 1-37-51V150a54 54 0 0 1 54-54z"),
              "blue-300", "blue-600"),
        glass(shape("M214 178H374a54 54 0 0 1 54 54V322a54 54 0 0 1-37 51V412a8 8 0 0 1-13 6L312 376H214a54 54 0 0 1-54-54V232a54 54 0 0 1 54-54z"),
              "cyan-300", "cyan-500", .84),
        flat(dot(232, 277, 19) + dot(294, 277, 19) + dot(356, 277, 19), P)]),
    "org.kde.qrca": ("paper", [
        glass("".join(shape(f"M{x + 34} {y}h76a34 34 0 0 1 34 34v76a34 34 0 0 1-34 34h-76a34 34 0 0 1-34-34v-76a34 34 0 0 1 34-34z"
                            f"M{x + 34} {y + 34}v76h76v-76z") for x, y in ((92, 92), (276, 92), (92, 276))), INK2, INK),
        glass(box(276, 276, 62, 62, 18) + box(358, 358, 62, 62, 18), "blue-300", "blue-500"),
        glass(box(358, 276, 62, 62, 18) + box(276, 358, 62, 62, 18), INK2, INK)]),
    "org.kde.skanpage": ("cyan", [
        glass(box(126, 86, 260, 340, 40), P, P2), flat(line("M176 154H336M176 206H336M176 330H286", 22), P3),
        glass(box(84, 244, 344, 46, 23), "cyan-200", "cyan-400", .88)]),
    "org.kde.kolourpaint": ("purple", [
        glass(shape("M256 88C356 88 428 158 428 246C428 314 378 344 326 338C292 334 274 354 286 382C296 408 278 424 256 424"
                    "C160 424 84 350 84 256S160 88 256 88z"), P, "purple-50"),
        glass(dot(162, 230, 33), "red-300", "red-500"), glass(dot(226, 162, 33), "yellow-200", "yellow-400"),
        glass(dot(314, 166, 33), "green-300", "green-500"), glass(dot(366, 236, 33), "blue-300", "blue-500")]),
    "org.kde.akregator": ("orange", [
        glass(dot(136, 376, 44), P, "orange-50"), glass(line("M118 238a156 156 0 0 1 156 156", 54), P, "orange-50"),
        glass(line("M118 112a282 282 0 0 1 282 282", 54), P, "orange-50")]),
    "org.kde.kleopatra": ("ink", [
        glass(line("M174 250V184a82 82 0 0 1 164 0V250", 44), P, P3), glass(box(110, 220, 292, 208, 52), "yellow-200", "yellow-500"),
        flat(dot(256, 306, 30) + line("M256 312V360", 26), "yellow-900")]),
    "org.kde.kontact": ("paper", [
        glass(box(340, 130, 82, 76, 22), "orange-300", "orange-500"), glass(box(340, 218, 82, 76, 22), "green-300", "green-500"),
        glass(box(340, 306, 82, 76, 22), "cyan-300", "cyan-500"), glass(box(90, 86, 290, 340, 52), "blue-300", "blue-600", .96),
        glass(shape("M140 346a95 80 0 0 1 190 0a12 12 0 0 1-12 12H152a12 12 0 0 1-12-12z") + dot(235, 206, 52), P, "blue-50")]),
    "ghostwriter": ("purple", [
        glass(shape("M140 410V232a116 130 0 0 1 232 0V410l-39-34-39 34-38-34-39 34-38-34z", 8), P, "purple-100"),
        flat(dot(214, 232, 24) + dot(298, 232, 24), "purple-600")]),
    "kontact-import-wizard": ("cyan", [
        glass(box(96, 266, 320, 160, 40), "cyan-50", "cyan-150", .88),
        glass(shape("M126 276H386a20 20 0 0 1 12 35L282 394a44 44 0 0 1-52 0L114 311a20 20 0 0 1 12-35z"), P, P, .97),
        glass(line("M256 90V230M190 170L256 236L322 170", 48), P, "cyan-100")]),
    "ktnef": ("orange", [
        glass(box(72, 184, 368, 232, 44), "orange-50", "orange-150", .9),
        glass(shape("M106 196H406a22 22 0 0 1 14 38L286 330a52 52 0 0 1-60 0L92 234a22 22 0 0 1 14-38z"), P, P, .97),
        glass(line("M300 190V298a24 24 0 0 0 48 0V140a48 48 0 0 0-96 0V314a72 72 0 0 0 144 0V180", 26), INK2, INK)]),
    "org.kde.iconexplorer": ("ink", [
        glass(dot(172, 172, 70), "red-300", "red-500"), glass(box(270, 102, 140, 140, 34), "yellow-400", "yellow-600"),
        glass(shape("M172 280L242 406H102z", 14), "green-300", "green-500"),
        glass(line("M382 382L424 424", 40), P, P3), glass(dot(330, 330, 72), "blue-300", "blue-500"), glass(ring(86, 60, 330, 330))]),
    "org.kde.kwatchgnupg": ("ink", [
        flat(line("M108 140H372M108 212H300M108 284H208M108 356H200", 26), "878580"),
        glass(line("M276 298V258a58 58 0 0 1 116 0V298", 30), P, P3),
        glass(box(240, 286, 188, 144, 36), "yellow-400", "yellow-600"),
        flat(dot(334, 346, 20) + line("M334 346V384", 18), "1C1B1A")]),
    "sieveeditor": ("green", [
        glass(dot(172, 112, 28) + dot(262, 90, 28) + dot(348, 114, 28), P, "green-100"),
        glass(shape("M100 174H412L298 310V420L214 372V310z", 14), P, "green-100", .96)]),
}

# Simpler drawings for 24 px and under, where the full one turns to noise.
SMALL_MAX = 24
SMALL = {
    "org.kde.systemsettings": [glass(gear(8, 180, 140, 70))],
    "org.kde.kcalc": [
        glass(box(104, 104, 136, 136, 44) + box(104, 272, 136, 136, 44), P, P3, .8),
        glass(box(272, 104, 136, 304, 44), "orange-300", "orange-500")],
    "org.kde.korganizer": [flat(box(0, 0, 512, 176), "red-400", "red-500"), glass(dot(256, 326, 84), "red-400", "red-600")],
    "org.kde.kwrite": [
        glass(turned(45, box(202, 60, 108, 254, 24)), "yellow-300", "yellow-500"),
        glass(turned(45, shape("M202 314H310L256 440z")), INK2, INK)],
    "org.kde.kinfocenter": [
        glass("".join(line(f"M{v} 98V414M98 {v}H414", 42) for v in (200, 312)), P, "green-100", .8),
        glass(box(128, 128, 256, 256, 48), P, "green-50"), glass(box(204, 204, 104, 104, 20), "green-400", "green-600")],
    "org.kde.kmenuedit": [glass(line("M124 152H388M124 256H388M124 360H388", 58), P, "magenta-50")],
    "org.kde.qrca": [
        glass(box(92, 92, 146, 146, 34) + box(274, 92, 146, 146, 34) + box(92, 274, 146, 146, 34), INK2, INK),
        glass(box(274, 274, 146, 146, 34), "blue-300", "blue-500")],
    "org.kde.kmahjongg": [glass(box(118, 84, 276, 344, 52)), flat(line("M178 190H334V304H178zM256 134V378", 44), "red-400", "red-500")],
    "firewall-config": [glass(shape(SHIELD, 10)), flat(line("M118 200H394M124 300H388M256 110V200M196 200V300M316 200V300M256 300V410", 28),
                                                       "red-300", "red-500")],
    "org.kde.filelight": [
        glass(slice_(0, 130, 182, 132), "orange-400", "orange-600"), glass(slice_(0, 270, 110, 60), "cyan-400", "cyan-600"),
        glass(dot(256, 256, 38), "blue-500", "blue-700")],
}

# Icon names the .desktop files ask for (Fedora 45, 2026-12-27). KIconLoader answers an unknown name with its prefix, so
# systemsettings, preferences-system, kontact, kmouth and kdeconnect would hide Breeze icons (kmouth-phrase and the like)
# and are left out, as is start-here-kde-plasma, also the menu's logo. A theme that ships these names needs -symbolic twins.
ALIASES = {
    "org.kde.discover": ["plasmadiscover"],
    "org.kde.dolphin": ["system-file-manager"], "org.kde.konsole": ["konsole", "utilities-terminal"],
    "org.kde.plasma-systemmonitor": ["utilities-system-monitor"], "org.kde.spectacle": ["spectacle"],
    "org.kde.kwrite": ["kwrite"], "org.kde.kcalc": ["accessories-calculator"], "org.kde.okular": ["okular"],
    "org.kde.gwenview": ["gwenview"], "org.kde.elisa": ["elisa"], "org.kde.dragonplayer": ["dragonplayer"],
    "org.kde.kamoso": ["kamoso"], "org.kde.kmail2": ["kmail"], "org.kde.korganizer": ["korganizer"],
    "org.kde.kaddressbook": ["kaddressbook"], "org.kde.ark": ["ark"], "org.kde.kfind": ["kfind"],
    "org.kde.kinfocenter": ["hwinfo"], "org.kde.partitionmanager": ["partitionmanager"],
    "org.kde.khelpcenter": ["help-browser"],
    "org.kde.kwalletmanager": ["kwalletmanager"], "org.kde.filelight": ["filelight"],
    "org.kde.kcharselect": ["accessories-character-map"], "org.kde.kdebugsettings": ["kdebugsettings"],
    "org.kde.kmenuedit": ["kmenuedit"], "org.kde.krfb": ["krfb"], "org.kde.krdc": ["krdc"],
    "org.kde.drkonqi.coredump.gui": ["tools-report-bug"], "org.kde.plasma.emojier": ["preferences-desktop-emoticons"],
    "org.kde.kmahjongg": ["kmahjongg"], "org.kde.kmines": ["kmines"],
    "org.kde.kpat": ["kpat"], "org.kde.skanpage": ["skanpage"], "org.kde.kolourpaint": ["kolourpaint"],
    "org.kde.akregator": ["akregator"], "org.kde.kleopatra": ["kleopatra"],
}


def mask(drawing):
    N = recipe.SIDE * recipe.SS
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{N}" height="{N}" viewBox="0 0 512 512">{drawing}</svg>'
    png = subprocess.run(["rsvg-convert"], input=svg.encode(), stdout=subprocess.PIPE, check=True).stdout
    return np.array(Image.open(io.BytesIO(png)))[..., 3] / 255


def draw(name, out):
    plate, layers = ICONS[name]
    ready = lambda layers: [(mask(drawing), *paint) for drawing, *paint in layers]
    recipe.save(name, plate, ready(layers), out)
    if name in SMALL:  # the simple drawing replaces the small sizes of the full one
        recipe.save(name, plate, ready(SMALL[name]), out, SMALL_MAX)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("out"), p.add_argument("names", nargs="*")
    o = p.parse_args()
    names = o.names or list(ICONS)
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(draw, names, [o.out] * len(names)))
    for size in recipe.SIZES:
        for n in names:
            for alias in ALIASES.get(n, []):
                link = os.path.join(o.out, str(size), alias + ".png")
                if os.path.lexists(link):
                    os.remove(link)
                os.symlink(n + ".png", link)

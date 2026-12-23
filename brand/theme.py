#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Render the Sai-Liquid-Glass-Light and -Dark themes from brand/theme/*.in.

Both variants share one set of templates; they differ only in the tokens below,
so a rule is written once and the dark theme can never drift from the light one.
The output goes into the overlay (os/rootfs/usr/share/themes/) and is committed.

    python3 brand/theme.py           # write the themes
    python3 brand/theme.py --check   # exit 1 if a committed file is out of date

The thumbnails need Pillow; --check compares the text files only.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "brand/theme"
THEMES = ROOT / "os/rootfs/usr/share/themes"

LIGHT = {
    "name": "Sai-Liquid-Glass-Light",
    "base": "Mint-Y-Blue",
    "gtk3_base_file": "gtk.css",
    "ink": "#0F172A",
    "ink_muted": "#475569",
    "ink_faint": "rgba(15, 23, 42, 0.38)",
    "primary": "#0F4FD6",
    "primary_text": "#0F4FD6",
    "focus": "#2563EB",
    "panel_start": "rgba(246, 251, 255, 0.88)",
    "panel_end": "rgba(230, 243, 255, 0.84)",
    "panel_line": "rgba(255, 255, 255, 0.92)",
    "glass_top": "rgba(248, 252, 255, 0.93)",
    "glass_bottom": "rgba(235, 246, 255, 0.90)",
    "glass_border": "rgba(255, 255, 255, 0.85)",
    "surface_raised": "rgba(255, 255, 255, 0.72)",
    "shadow": "rgba(15, 23, 42, 0.18)",
    "hairline": "rgba(15, 23, 42, 0.08)",
    "hover": "rgba(37, 99, 235, 0.08)",
    "hover_strong": "rgba(37, 99, 235, 0.14)",
    "hover_border": "rgba(37, 99, 235, 0.18)",
    "selected": "rgba(37, 99, 235, 0.14)",
    "field": "#FFFFFF",
    "field_border": "rgba(15, 23, 42, 0.14)",
    "tile_bg": "rgba(255, 255, 255, 0.78)",
    "tile_bg_hover": "rgba(255, 255, 255, 0.96)",
    "tile_border": "rgba(15, 23, 42, 0.06)",
    "tooltip_bg": "rgba(15, 23, 42, 0.92)",
    "tooltip_ink": "#F8FAFC",
    "window_bg": "#F5F9FF",
    "sidebar_bg": "#EFF5FD",
    "title_top": "#F8FBFF",
    "title_bottom": "#EDF5FF",
    "title_highlight": "rgba(255, 255, 255, 0.95)",
    "button_bg": "rgba(255, 255, 255, 0.80)",
    "button_hover": "#FFFFFF",
    "close_bg": "#FDE2E2",
    "close_bg_hover": "#FECACA",
    "close_ink": "#B91C1C",
    "close_ink_hover": "#DC2626",
}

DARK = {
    "name": "Sai-Liquid-Glass-Dark",
    "base": "Mint-Y-Dark-Blue",
    "gtk3_base_file": "gtk.css",
    "ink": "#E2E8F0",
    "ink_muted": "#A7B4C6",
    "ink_faint": "rgba(226, 232, 240, 0.40)",
    "primary": "#2563EB",
    "primary_text": "#93C5FD",
    "focus": "#3B82F6",
    "panel_start": "rgba(15, 23, 42, 0.88)",
    "panel_end": "rgba(15, 23, 42, 0.84)",
    "panel_line": "rgba(255, 255, 255, 0.08)",
    "glass_top": "rgba(30, 41, 59, 0.92)",
    "glass_bottom": "rgba(15, 23, 42, 0.90)",
    "glass_border": "rgba(255, 255, 255, 0.10)",
    "surface_raised": "rgba(30, 41, 59, 0.80)",
    "shadow": "rgba(0, 0, 0, 0.40)",
    "hairline": "rgba(255, 255, 255, 0.08)",
    "hover": "rgba(96, 165, 250, 0.12)",
    "hover_strong": "rgba(96, 165, 250, 0.20)",
    "hover_border": "rgba(96, 165, 250, 0.28)",
    "selected": "rgba(96, 165, 250, 0.18)",
    "field": "#0F172A",
    "field_border": "rgba(255, 255, 255, 0.16)",
    "tile_bg": "rgba(255, 255, 255, 0.05)",
    "tile_bg_hover": "rgba(96, 165, 250, 0.16)",
    "tile_border": "rgba(255, 255, 255, 0.08)",
    "tooltip_bg": "rgba(2, 6, 23, 0.94)",
    "tooltip_ink": "#F8FAFC",
    "window_bg": "#111A2C",
    "sidebar_bg": "#0F1727",
    "title_top": "#1E293B",
    "title_bottom": "#172033",
    "title_highlight": "rgba(255, 255, 255, 0.06)",
    "button_bg": "rgba(255, 255, 255, 0.08)",
    "button_hover": "rgba(255, 255, 255, 0.16)",
    "close_bg": "rgba(248, 113, 113, 0.20)",
    "close_bg_hover": "rgba(248, 113, 113, 0.34)",
    "close_ink": "#FCA5A5",
    "close_ink_hover": "#FECACA",
}

# The light theme also answers apps that ask for a dark variant (gnome-terminal's
# navy window): GTK loads gtk-dark.css from the same theme for them.
LIGHT_PREFERS_DARK = dict(DARK, name=LIGHT["name"], base=LIGHT["base"],
                          gtk3_base_file="gtk-dark.css")

VARIANTS = (LIGHT, DARK)

# Text/surface pairs that must reach WCAG 4.5:1. Each entry is
# (text token, [surface tokens from the bottom layer up], worst backdrop behind them):
# translucent surfaces are composited over the backdrop before measuring.
LIGHT_BACKDROP = "#3B6FD8"   # the most saturated blue in the wallpaper's waves
DARK_BACKDROP = "#FFFFFF"    # dark glass is weakest over the bright wallpaper
CONTRAST_PAIRS = [
    ("ink", ["panel_end"]),
    ("ink", ["glass_bottom"]),
    ("ink_muted", ["glass_bottom"]),
    ("primary_text", ["glass_bottom", "selected"]),
    ("ink", ["glass_bottom", "hover_strong"]),
    ("ink", ["title_bottom"]),
    ("ink", ["window_bg"]),
    ("ink", ["field"]),
    ("ink", ["glass_bottom", "tile_bg"]),
    ("tooltip_ink", ["tooltip_bg"]),
    ("close_ink", ["title_bottom", "close_bg"]),
]


def render(template: str, tokens: dict) -> str:
    out = template
    for key, value in tokens.items():
        out = out.replace(f"@@{key}@@", value)
    if "@@" in out:
        raise SystemExit(f"unreplaced token in {tokens['name']}: "
                         f"{out[out.index('@@'):out.index('@@') + 40]}")
    return out


def index_theme(tokens: dict) -> str:
    return (
        "[Desktop Entry]\n"
        "Type=X-GNOME-Metatheme\n"
        f"Name={tokens['name']}\n"
        "Comment=Sai liquid glass: frosted surfaces over the light-blue wallpaper\n"
        "Encoding=UTF-8\n\n"
        "[X-GNOME-Metatheme]\n"
        f"GtkTheme={tokens['name']}\n"
        "IconTheme=Win11\n"
        "CursorTheme=Bibata-Modern-Classic\n"
        "ButtonLayout=:minimize,maximize,close\n"
    )


def text_files() -> dict[Path, str]:
    """Every generated text file and its expected content."""
    tpl = {n: (TEMPLATES / f"{n}.css.in").read_text()
           for n in ("gtk-3.0", "gtk-4.0", "cinnamon")}
    files: dict[Path, str] = {}
    for tokens in VARIANTS:
        d = THEMES / tokens["name"]
        files[d / "index.theme"] = index_theme(tokens)
        files[d / "gtk-3.0/gtk.css"] = render(tpl["gtk-3.0"], tokens)
        files[d / "gtk-4.0/gtk.css"] = render(tpl["gtk-4.0"], tokens)
        files[d / "cinnamon/cinnamon.css"] = render(tpl["cinnamon"], tokens)
    files[THEMES / LIGHT["name"] / "gtk-3.0/gtk-dark.css"] = render(tpl["gtk-3.0"],
                                                                     LIGHT_PREFERS_DARK)
    return files


def parse_color(value: str) -> tuple[float, float, float, float]:
    """'#RRGGBB' or 'rgba(r, g, b, a)' -> (r, g, b, a) with r, g, b in 0..255."""
    value = value.strip()
    if value.startswith("#"):
        return (int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16), 1.0)
    r, g, b, a = (float(x) for x in value[value.index("(") + 1:-1].split(","))
    return (r, g, b, a)


def composite(layers: list[str], backdrop: str) -> tuple[float, float, float]:
    r, g, b, _ = parse_color(backdrop)
    for layer in layers:
        lr, lg, lb, la = parse_color(layer)
        r, g, b = (lr * la + r * (1 - la), lg * la + g * (1 - la), lb * la + b * (1 - la))
    return (r, g, b)


def contrast(fg: tuple, bg: tuple) -> float:
    def lum(c):
        def ch(v):
            v /= 255
            return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])
    hi, lo = sorted((lum(fg), lum(bg)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def contrast_report() -> list[tuple[str, str, list[str], float]]:
    rows = []
    for tokens, backdrop in ((LIGHT, LIGHT_BACKDROP), (DARK, DARK_BACKDROP)):
        for text, layers in CONTRAST_PAIRS:
            bg = composite([tokens[l] for l in layers], backdrop)
            fg = composite([tokens[text]], "#000000")
            rows.append((tokens["name"], text, layers, contrast(fg, bg)))
    return rows


def thumbnails(tokens: dict) -> None:
    """Small previews for Settings > Themes: a glass panel strip over the wallpaper tint."""
    from PIL import Image, ImageDraw
    d = THEMES / tokens["name"]
    for rel, (w, h) in (("cinnamon/thumbnail.png", (247, 60)), ("gtk-3.0/thumbnail.png", (120, 35))):
        bg = composite([tokens["window_bg"]], "#FFFFFF")
        img = Image.new("RGB", (w, h), tuple(round(c) for c in bg))
        draw = ImageDraw.Draw(img)
        bar = composite([tokens["panel_end"]], "#DCEEFF")
        draw.rectangle((0, h - h // 3, w, h), fill=tuple(round(c) for c in bar))
        draw.rounded_rectangle((6, 6, w // 2, h - h // 3 - 6), radius=6,
                               fill=tuple(round(c) for c in composite([tokens["glass_bottom"]], "#FFFFFF")),
                               outline=tuple(round(c) for c in composite([tokens["hairline"]], "#FFFFFF")))
        r = h // 6
        cy = h - h // 6
        draw.ellipse((8, cy - r, 8 + 2 * r, cy + r), fill=parse_color(tokens["focus"])[:3])
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        img.save(d / rel)


def main(argv: list[str]) -> int:
    files = text_files()
    if "--check" in argv:
        stale = [p for p, text in files.items()
                 if not p.is_file() or p.read_text() != text]
        for p in stale:
            print(f"out of date: {p.relative_to(ROOT)}")
        return 1 if stale else 0
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    for tokens in VARIANTS:
        thumbnails(tokens)
    for name, text, layers, ratio in contrast_report():
        print(f"{name:24} {text:13} on {'+'.join(layers):28} {ratio:5.2f}:1")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

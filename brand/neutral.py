#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate the logo-free system artwork: icons and boot-menu backgrounds.

Sai ships no logo anywhere in the OS; the only brand display is the text "SaiOS"
in the installer's final dialog (os/provision.d/85-installer-brand.sh). Every
icon slot that used to hold the S mark (start menu, sai-logo*, the Mint names we
override so the Mint logo never shows) gets a neutral 2x2 app-grid glyph, and the
GRUB/isolinux backgrounds are a plain navy gradient.

Requires Pillow. Run from anywhere:
    python3 brand/neutral.py
"""
import glob, os, re
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

COLOR = "#0F4FD6"     # brand blue: full-colour glyph (start button, app icons)
SYM = "#bebebe"       # GTK recolours symbolic icons; grey is the convention
NAVY, BLACK = (10, 18, 38), (0, 0, 0)

# 2x2 grid on a 16-unit canvas: (x, y) of each square, side and corner radius
CELLS = [(1.5, 1.5), (9, 1.5), (1.5, 9), (9, 9)]
SIDE, RADIUS = 5.5, 1.5


def svg(fill):
    rects = "".join(
        f'<rect x="{x}" y="{y}" width="{SIDE}" height="{SIDE}" rx="{RADIUS}"/>'
        for x, y in CELLS)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" '
            f'width="16" height="16"><g fill="{fill}">{rects}</g></svg>\n')


def png(size, fill, mode):
    k = 8  # supersample, then downscale for clean edges at 16-24 px
    big = Image.new("RGBA", (size * k, size * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    u = size * k / 16
    for x, y in CELLS:
        d.rounded_rectangle([x * u, y * u, (x + SIDE) * u, (y + SIDE) * u],
                            radius=RADIUS * u, fill=fill)
    img = big.resize((size, size), Image.LANCZOS)
    return img.convert(mode) if mode != "RGBA" else img


def is_symbolic(name):
    return "symbolic" in name


# ------------------------------------------------------------------ icons
ICON_NAMES = ("sai-logo", "sai-logo-symbolic", "linuxmint-logo-ring-symbolic",
              "start-here", "sai", "mintubiquity")
n = 0
for p in glob.glob("os/rootfs/usr/share/**/*", recursive=True):
    stem, ext = os.path.splitext(os.path.basename(p))
    if stem not in ICON_NAMES or ext not in (".svg", ".png"):
        continue
    fill = SYM if is_symbolic(stem) else COLOR
    if ext == ".svg":
        open(p, "w").write(svg(fill))
    else:
        m = re.search(r"/(\d+)x\1/", p)
        size = int(m.group(1)) if m else Image.open(p).size[0]
        png(size, fill, "LA" if is_symbolic(stem) else "RGBA").save(p, optimize=True)
    n += 1
print(f"icons OK ({n} files)")


# ------------------------------------------------------ boot backgrounds
def gradient(w, h):
    """Navy at the top-centre fading to black, the same colours as Plymouth."""
    img = Image.new("RGB", (w, h))
    px = img.load()
    cx, cy, r = w / 2, h * 0.35, max(w, h) * 0.9
    for y in range(h):
        for x in range(w):
            t = min(1.0, ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 / r)
            px[x, y] = tuple(round(a + (b - a) * t) for a, b in zip(NAVY, BLACK))
    return img


gradient(640, 640).save("brand/boot-splash.png", optimize=True)   # GRUB + isolinux
for out in ("brand/splash.png", "os/rootfs/usr/share/backgrounds/sai/splash.png"):
    gradient(640, 480).save(out, optimize=True)
print("boot backgrounds OK")

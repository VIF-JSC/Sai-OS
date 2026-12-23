#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Apply the designer's wallpapers (brand/tmp/) and render the boot spinner.

Sai ships NO logo: icons and boot-menu backgrounds are neutral artwork generated
by brand/neutral.py, and the only brand display is the text "SaiOS" in the
installer's final dialog. The designer's wallpapers have the S logo baked into the
bottom-right corner, so wall() crops it out (keeps the left 78%, 16:9) and scales
back up.

Source files (not committed; supplied by the designer):
  - Wallpaper*.png    : 2 dark + 2 light, 3840x2160, logo bottom-right

Requires ImageMagick (magick) and rsvg-convert. Run from the repo root:
    python3 brand/apply.py

Glass-only mode regenerates just the default liquid-glass wallpaper and the login
screen variant from the committed source (brand/source/, see SOURCES.md). It needs
only Pillow and leaves the spinner frames and the other wallpapers untouched:
    python3 brand/apply.py --glass-only [SOURCE.png]
"""
import os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "brand", "tmp")
GLASS_SRC = os.path.join(ROOT, "brand", "source", "wallpaper-light-blue-glass-4k.png")
BG = "os/rootfs/usr/share/backgrounds/sai"
os.chdir(ROOT)


def cover(img, w, h):
    """Scale to cover w x h, then centre-crop (no logo crop: the glass art has none)."""
    from PIL import Image
    scale = max(w / img.width, h / img.height)
    rw, rh = round(img.width * scale), round(img.height * scale)
    img = img.resize((rw, rh), Image.LANCZOS)
    left, top = (rw - w) // 2, (rh - h) // 2
    return img.crop((left, top, left + w, top + h))


def greeter_variant(img, strength=0.35, extent=0.60, bar_strength=0.30, bar=0.06, bar_fade=0.05):
    """Darken a soft centred ellipse (extent x the screen) so the greeter's
    fixed dark card and its light labels stay readable on the bright art.

    Also darken a band along the top (full for `bar` of the height, fading out over
    `bar_fade`): the greeter paints its top bar itself as the blurred wallpaper under
    rgb(.1,.1,.1) at 55 %, ignoring CSS, so over white art its labels top out near 3.9:1."""
    from PIL import Image
    w, h = img.size
    # radial_gradient: 0 at the centre, 255 at radius 128 of a 256 px square
    g = Image.radial_gradient("L").resize((round(w * extent * 2), round(h * extent * 2)),
                                          Image.BILINEAR)
    g = g.crop(((g.width - w) // 2, (g.height - h) // 2,
                (g.width - w) // 2 + w, (g.height - h) // 2 + h))

    def falloff(v):  # smoothstep from the centre (1.0) to the rim (0.0)
        t = min(v / 128.0, 1.0)
        return round(255 * (1 - t * t * (3 - 2 * t)))

    mask = g.point(falloff)
    dark = Image.new("RGB", (w, h), (6, 14, 34))   # deep navy, keeps the hue
    shade = mask.point(lambda v: round(v * strength))

    band = Image.new("L", (1, h))
    full, fade = round(h * bar), max(1, round(h * bar_fade))
    for y in range(h):
        t = 0.0 if y < full else min((y - full) / fade, 1.0)
        band.putpixel((0, y), round(255 * bar_strength * (1 - t * t * (3 - 2 * t))))
    band = band.resize((w, h))
    from PIL import ImageChops
    shade = ImageChops.lighter(shade, band)
    return Image.composite(dark, img, shade)


def glass_only(src):
    from PIL import Image
    if not os.path.isfile(src):
        sys.exit(f"Missing glass source: {src} (see brand/source/SOURCES.md)")
    art = Image.open(src).convert("RGB")
    full = cover(art, 3840, 2160)
    full.save(f"{BG}/default.png", optimize=True)
    small = cover(art, 1920, 1080)
    for j in (f"{BG}/default.jpg", f"{BG}/wallpaper.jpg", "brand/wallpaper.jpg"):
        small.save(j, quality=90, optimize=True, progressive=True)
    greeter_variant(full).save(f"{BG}/greeter.png", optimize=True)
    print("glass walls OK")


if "--glass-only" in sys.argv[1:]:
    extra = [a for a in sys.argv[1:] if a != "--glass-only"]
    glass_only(extra[0] if extra else GLASS_SRC)
    sys.exit(0)

TMP = tempfile.mkdtemp(prefix="sai-brand-")

# Official palette
PRIMARY, ACCENT = "#2D8CFF", "#00D4FF"

W_DARK = f"{SRC}/Wallpaper tối 3840x2160.png"
W_DARK2 = f"{SRC}/Wallpaper3840x2160_bản tối.png"
W_LIGHT = f"{SRC}/Wallpaper3840x2160 bản sáng.png"
W_LIGHT2 = f"{SRC}/Wallpaper3840x2160 bản sáng biến thể 1.png"

for f in (W_DARK, W_DARK2, W_LIGHT, W_LIGHT2):
    if not os.path.isfile(f):
        sys.exit(f"Missing source file: {f}")
for tool in ("magick", "rsvg-convert"):
    if not shutil.which(tool):
        sys.exit(f"{tool} is required (brew install imagemagick librsvg)")

def run(*args):
    subprocess.run(list(args), capture_output=True, check=True)

def magick(*args):
    run("magick", *args)

_n = [0]
def render_svg(svg_text, out, width):
    _n[0] += 1
    src = os.path.join(TMP, f"b{_n[0]}.svg")
    open(src, "w").write(svg_text)
    run("rsvg-convert", "-w", str(width), "--keep-aspect-ratio", "-o", src + ".png", src)
    shutil.move(src + ".png", out)
    _n[0] += 1

# ------------------------------------------------------------------ boot/splash
# Boot spinner: brand-blue ring + rotating accent arc
def svg_spinner(angle):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 240" width="240" height="240">'
            f'<g transform="rotate({angle} 120 120)">'
            f'<circle cx="120" cy="120" r="80" fill="none" stroke="{PRIMARY}" stroke-opacity="0.25" stroke-width="14"/>'
            f'<path d="M 120 40 A 80 80 0 0 1 200 120" fill="none" stroke="{ACCENT}" stroke-width="14" stroke-linecap="round"/>'
            f'</g></svg>')

for i in range(1, 37):
    render_svg(svg_spinner((i - 1) * 10), f"{BG}/animation-{i:04d}.png", 240)
for i in range(1, 31):
    render_svg(svg_spinner((i - 1) * 12), f"{BG}/throbber-{i:04d}.png", 240)
print("plymouth OK")

# ------------------------------------------------------------------ wallpaper
KEEP = 78  # percent of width/height kept: the logo sits right of x=80%

def wall(src, out, w, h):
    # Crop the left 78% (vertically centred, still 16:9) to drop the baked-in logo
    magick(src, "-gravity", "West", "-crop", f"{KEEP}%x{KEEP}%+0+0", "+repage",
           "-filter", "Lanczos", "-resize", f"{w}x{h}^",
           "-gravity", "center", "-extent", f"{w}x{h}", out)

wall(W_DARK,   "brand/Wallpaper 4K/sai_202020.png", 3840, 2160)
wall(W_DARK2,  "brand/Wallpaper 4K/sai_303030.png", 3840, 2160)
wall(W_LIGHT,  "brand/Wallpaper 4K/sai_e0e0e0.png", 3840, 2160)
wall(W_LIGHT2, "brand/Wallpaper 4K/sai_f0f0f0.png", 3840, 2160)
wall(W_DARK,  f"{BG}/sai-dark.png", 3840, 2160)
wall(W_LIGHT, f"{BG}/sai-light.png", 3840, 2160)
wall(W_DARK,  f"{BG}/sai-wallpaper.png", 2000, 1121)
wall(W_DARK2, f"{BG}/wallpaper2.png", 1672, 941)
print("walls OK")

shutil.rmtree(TMP, ignore_errors=True)
# default.png / *.jpg / greeter.png are the liquid-glass art, not the designer set
glass_only(GLASS_SRC)
print("Brand assets applied. Run brand/neutral.py for icons and boot backgrounds.")

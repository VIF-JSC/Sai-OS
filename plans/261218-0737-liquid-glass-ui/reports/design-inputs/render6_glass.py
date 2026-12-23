"""Render 6 (installer complete), rebuilt as a liquid-glass scene.

Glass elements (window, badge orb, buttons) are signed-distance shapes: inside them the
backdrop is blurred, refracted toward the rim (with slight chromatic split), tinted, and lit
by a specular rim from the top-left. "SaiOS" is drawn with sai-hello's glass text.

Run with system python3, PYTHONPATH=<scratch>/pylib FONTCONFIG_FILE=<scratch>/fonts.conf.
argv: wallpaper  out.png  sai-hello-path
"""
import importlib.machinery
import importlib.util
import math
import sys

import cairo
import numpy as np
from PIL import Image, ImageFilter

WALL, OUT, HELLO = sys.argv[1:4]
W, H = 1920, 1080

loader = importlib.machinery.SourceFileLoader("hello", HELLO)
spec = importlib.util.spec_from_loader("hello", loader)
hello = importlib.util.module_from_spec(spec)
loader.exec_module(hello)
from gi.repository import Pango, PangoCairo  # noqa: E402  (loaded by sai-hello)


# ------------------------------------------------------------------ numpy helpers
def to_arr(im):
    return np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0


def to_img(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def blur(a, r):
    return to_arr(to_img(a).filter(ImageFilter.GaussianBlur(r)))


def sample(a, x, y):
    """Bilinear sample of a (H, W, C) at float coordinates."""
    h, w = a.shape[:2]
    x = np.clip(x, 0, w - 1.001)
    y = np.clip(y, 0, h - 1.001)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    p = a[y0, x0] * (1 - fx) + a[y0, x0 + 1] * fx
    q = a[y0 + 1, x0] * (1 - fx) + a[y0 + 1, x0 + 1] * fx
    return p * (1 - fy) + q * fy


def sdf_rrect(X, Y, x0, y0, x1, y1, r):
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hx, hy = (x1 - x0) / 2 - r, (y1 - y0) / 2 - r
    qx, qy = np.abs(X - cx) - hx, np.abs(Y - cy) - hy
    out = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0))
    return out + np.minimum(np.maximum(qx, qy), 0) - r


def sdf_circle(X, Y, cx, cy, r):
    return np.hypot(X - cx, Y - cy) - r


def glass(canvas, shape, box, *, frost=18, band=34, refract=26, tint=(1, 1, 1), tint_a=0.18,
          lift=0.22, shadow=(0, 18, 34, 0.22), rim=1.0, chroma=0.10, bulge=0.0, gloss=0.0,
          falloff=0.7):
    """Composite one glass element onto canvas (in place). shape(X, Y) → signed distance."""
    x0, y0, x1, y1 = box
    m = 170
    bx0, by0 = max(0, x0 - m), max(0, y0 - m)
    bx1, by1 = min(W, x1 + m), min(H, y1 + m)
    Y, X = np.mgrid[by0:by1, bx0:bx1].astype(np.float32)
    d = shape(X, Y)
    gy, gx = np.gradient(d)
    gl = np.hypot(gx, gy) + 1e-6
    nx, ny = gx / gl, gy / gl                                     # outward normal
    inside = np.clip(0.5 - d, 0, 1)[..., None]

    # drop shadow: blurred silhouette, offset down
    if shadow:
        ox, oy, r, a = shadow
        sil = to_img(np.repeat(np.clip(0.5 - shape(X - ox, Y - oy), 0, 1)[..., None], 3, 2))
        s = to_arr(sil.filter(ImageFilter.GaussianBlur(r)))[..., :1] * a
        reg = canvas[by0:by1, bx0:bx1]
        canvas[by0:by1, bx0:bx1] = reg * (1 - s) + np.array([0.06, 0.16, 0.38]) * s

    # body: frosted backdrop, refracted at the rim (content pulled in from outside),
    # optionally magnified overall (bulge, for lenses)
    back = blur(canvas, frost)
    depth = np.clip(-d / band, 0, 1)
    f = (1 - depth) ** 2.2
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    chans = []
    for c, k in enumerate((1 - chroma, 1.0, 1 + chroma)):
        sx = X + nx * refract * f * k - (X - cx) * bulge
        sy = Y + ny * refract * f * k - (Y - cy) * bulge
        chans.append(sample(back[..., c:c + 1], sx, sy))
    body = np.concatenate(chans, 2)
    body = body * (1 - tint_a) + np.array(tint) * tint_a
    vert = ((Y - y0) / max(1, y1 - y0))[..., None]
    body = body + (1 - body) * lift * (1 - falloff * vert)        # brighter at the top

    # light: specular rim from the top-left, a softer one bottom-right, inner glow band
    L = (-0.55, -0.83)
    facing = nx * L[0] + ny * L[1]
    ring = np.exp(-((-d - 1.2) / 1.6) ** 2) * (d < 0.5)
    glow = np.exp(-((-d) / (band * 0.45)) ** 2) * (d < 0.5)
    spec = ring * (0.25 + 0.75 * np.clip(facing, 0, 1) + 0.35 * np.clip(-facing, 0, 1)) * rim
    body = body + (1 - body) * (spec[..., None] * 0.95 + glow[..., None] * 0.18 * rim)
    # faint dark line just inside the rim on the lower edge, for depth
    lower = np.exp(-((-d - 3.5) / 2.0) ** 2) * np.clip(-facing, 0, 1) * (d < 0)
    body = body * (1 - lower[..., None] * 0.10)

    # gloss: a soft specular cap over the upper part, inset from the rim
    if gloss:
        cap = np.clip(1 - (Y - y0) / (0.5 * (y1 - y0)), 0, 1) ** 1.6
        inset = np.clip((-d - band * 0.12) / (band * 0.25), 0, 1)
        g = (cap * inset * gloss)[..., None]
        body = body + (1 - body) * g

    reg = canvas[by0:by1, bx0:bx1]
    out = reg * (1 - inside) + body * inside
    # outer hairline: a thin cool edge that separates glass from a light backdrop
    edge = np.exp(-((d - 0.6) / 0.8) ** 2)[..., None] * (d > -0.5)[..., None]
    out = out * (1 - edge * 0.16) + np.array([0.30, 0.45, 0.75]) * edge * 0.16
    canvas[by0:by1, bx0:bx1] = out


# ------------------------------------------------------------------ scene
wall = Image.open(WALL).convert("RGB")
s = max(W / wall.width, H / wall.height) * 1.32      # zoom in so the ribbons run behind the window
wall = wall.resize((round(wall.width * s), round(wall.height * s)), Image.LANCZOS)
ox, oy = wall.width - W - 40, (wall.height - H) // 2 + 60
wall = wall.crop((ox, oy, ox + W, oy + H))
canvas = to_arr(wall)
canvas = canvas * 0.94 + 0.06 * blur(canvas, 6)                   # a touch of depth of field

# window
WX0, WY0, WX1, WY1, WR = 430, 170, 1490, 900, 34
glass(canvas, lambda X, Y: sdf_rrect(X, Y, WX0, WY0, WX1, WY1, WR), (WX0, WY0, WX1, WY1),
      frost=14, band=56, refract=70, tint=(0.97, 0.98, 1.0), tint_a=0.20, lift=0.50,
      shadow=(0, 30, 50, 0.22), chroma=0.16, falloff=0.35)

# title-bar controls: two small glass beads
for cx in (WX1 - 66, WX1 - 34):
    glass(canvas, lambda X, Y, cx=cx: sdf_circle(X, Y, cx, WY0 + 28, 9),
          (cx - 9, WY0 + 19, cx + 9, WY0 + 37), frost=6, band=6, refract=4, tint_a=0.10,
          lift=0.25, shadow=(0, 2, 4, 0.18), chroma=0.0)

# badge: a green-tinted glass lens
BX, BY, BR = 960, 352, 70
glass(canvas, lambda X, Y: sdf_circle(X, Y, BX, BY, BR), (BX - BR, BY - BR, BX + BR, BY + BR),
      frost=10, band=40, refract=30, tint=(0.25, 0.80, 0.50), tint_a=0.42, lift=0.20,
      shadow=(0, 14, 22, 0.24), chroma=0.18, bulge=0.12, gloss=0.55)

# buttons: clear glass "Later", blue glass "Restart now"
BTN_Y0, BTN_Y1 = 806, 858
LATER = (490, BTN_Y0, 640, BTN_Y1)
RESTART = (1218, BTN_Y0, 1430, BTN_Y1)
glass(canvas, lambda X, Y: sdf_rrect(X, Y, *LATER, 26), LATER, frost=10, band=18, refract=12,
      tint_a=0.12, lift=0.30, shadow=(0, 8, 12, 0.14), chroma=0.08, gloss=0.45)
glass(canvas, lambda X, Y: sdf_rrect(X, Y, *RESTART, 26), RESTART, frost=10, band=20,
      refract=14, tint=(0.10, 0.36, 0.92), tint_a=0.78, lift=0.10, shadow=(0, 10, 16, 0.28),
      chroma=0.08, gloss=0.40)

# ------------------------------------------------------------------ text (cairo)
img = to_img(canvas)
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
rgb = np.asarray(img)
buf[..., 0], buf[..., 1], buf[..., 2], buf[..., 3] = rgb[..., 2], rgb[..., 1], rgb[..., 0], 255
surf.mark_dirty()
cr = cairo.Context(surf)

blurred = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
bb = np.ndarray((H, W, 4), np.uint8, blurred.get_data())
brgb = np.asarray(img.filter(ImageFilter.GaussianBlur(16)))
bb[..., 0], bb[..., 1], bb[..., 2], bb[..., 3] = brgb[..., 2], brgb[..., 1], brgb[..., 0], 255
blurred.mark_dirty()


def label(text, x, y, size, weight="Medium", rgba=(0.09, 0.13, 0.24, 1), anchor="m",
          family="Be Vietnam Pro"):
    lay = PangoCairo.create_layout(cr)
    desc = Pango.FontDescription.from_string(f"{family} {weight}")
    desc.set_absolute_size(size * Pango.SCALE)
    lay.set_font_description(desc)
    lay.set_text(text, -1)
    _, lg = lay.get_pixel_extents()
    dx = {"m": lg.width / 2, "l": 0, "r": lg.width}[anchor]
    cr.move_to(x - dx, y - lg.height / 2)
    cr.set_source_rgba(*rgba)
    PangoCairo.show_layout(cr, lay)


# check mark: white with a soft green glow, on the lens
for wdt, a in ((14, 0.10), (10, 0.18), (7.5, 1.0)):
    cr.new_path()
    cr.move_to(BX - 26, BY + 2)
    cr.line_to(BX - 7, BY + 21)
    cr.line_to(BX + 28, BY - 18)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.set_line_width(wdt)
    cr.set_source_rgba(1, 1, 1, a) if a == 1.0 else cr.set_source_rgba(0.05, 0.45, 0.20, a)
    cr.stroke()

label("Installer", WX0 + 34, WY0 + 28, 15, "Medium", (0.12, 0.17, 0.30, 0.85), "l")
cr.set_source_rgba(0.15, 0.22, 0.38, 0.75)          # window controls: minimise, close
cr.set_line_width(1.6)
cr.set_line_cap(cairo.LINE_CAP_ROUND)
mx, cy0, k = WX1 - 66, WY0 + 28, 3.5
cr.move_to(mx - k, cy0); cr.line_to(mx + k, cy0); cr.stroke()
xx = WX1 - 34
cr.move_to(xx - k, cy0 - k); cr.line_to(xx + k, cy0 + k); cr.stroke()
cr.move_to(xx + k, cy0 - k); cr.line_to(xx - k, cy0 + k); cr.stroke()

hello.FONT = "Be Vietnam Pro"
hello.glass_text(cr, "SaiOS", 132, "ExtraBold", W / 2, 540, 1.0, 0.62, blurred, W, H)

label("Installation complete. Restart to start using your computer.", W / 2, 668, 20, "Medium",
      (0.10, 0.15, 0.28, 0.92))
label("Remove the installation media when the screen goes dark.", W / 2, 702, 16, "Regular",
      (0.20, 0.27, 0.42, 0.85))
label("Later", (LATER[0] + LATER[2]) / 2, (BTN_Y0 + BTN_Y1) / 2, 16, "SemiBold",
      (0.10, 0.16, 0.32, 1))
label("Restart now", (RESTART[0] + RESTART[2]) / 2, (BTN_Y0 + BTN_Y1) / 2, 16, "SemiBold",
      (1, 1, 1, 1))

surf.write_to_png(OUT)
print("ok", OUT)

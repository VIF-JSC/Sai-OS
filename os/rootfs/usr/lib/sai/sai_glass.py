# SPDX-License-Identifier: GPL-3.0-or-later
"""Liquid-glass drawing helpers shared by sai-hello and sai-install-done (cairo only).

Glass is the blurred backdrop seen through a shape, slightly magnified (refraction),
frosted, lit by a specular rim from the top-left and edged with a thin hairline."""
import math

import gi
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GdkPixbuf, Pango, PangoCairo  # noqa: E402
import cairo  # noqa: E402


# ------------------------------------------------------------------ backdrop
def load_backdrops(path, w, h):
    """(sharp, blurred) wallpaper surfaces covering w×h. Blur = downscale then upscale."""
    try:
        pb = GdkPixbuf.Pixbuf.new_from_file(path)
    except Exception:
        pb = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 16, 9)
        pb.fill(0xDCE8F7FF)
    s = max(w / pb.get_width(), h / pb.get_height())
    cover = pb.scale_simple(max(1, round(pb.get_width() * s)),
                            max(1, round(pb.get_height() * s)), GdkPixbuf.InterpType.BILINEAR)
    cover = cover.new_subpixbuf((cover.get_width() - w) // 2, (cover.get_height() - h) // 2, w, h)
    # progressive down/up-scaling: a cheap, smooth large-radius blur
    blurred, f = cover, 1
    while f < 32:
        f *= 2
        blurred = blurred.scale_simple(max(1, w // f), max(1, h // f), GdkPixbuf.InterpType.BILINEAR)
    while f > 1:
        f //= 2
        blurred = blurred.scale_simple(max(1, w // f), max(1, h // f), GdkPixbuf.InterpType.BILINEAR)
    return to_surface(cover), to_surface(blurred)


def to_surface(pb):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, pb.get_width(), pb.get_height())
    cr = cairo.Context(surf)
    Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0)
    cr.paint()
    return surf


# --------------------------------------------------------------------- glass
def text_path(cr, text, px, weight, cx, cy, font):
    layout = PangoCairo.create_layout(cr)
    desc = Pango.FontDescription.from_string(f"{font} {weight}")
    desc.set_absolute_size(px * Pango.SCALE)
    layout.set_font_description(desc)
    layout.set_text(text, -1)
    _, logical = layout.get_pixel_extents()
    x, y = cx - logical.width / 2, cy - logical.height / 2
    cr.new_path()
    cr.move_to(x, y)
    PangoCairo.layout_path(cr, layout)
    return x, y, logical.width, logical.height


_WORDS = {}


def word_layers(text, px, weight, cx, font):
    """Build, once per word, everything about its glass that does not animate.

    The words become ONE alpha mask, so overlapping script letters merge and there is no
    seam where they join: every edge effect is derived from the merged shape. Returns
    (mask, shadow, overlay, ox, oy0, (x, y0, tw, th)) laid out for a word centred on y=0."""
    key = (text, round(px), weight, round(cx), font)
    if key in _WORDS:
        return _WORDS[key]
    probe = cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8, 1, 1))
    x, y, tw, th = text_path(probe, text, px, weight, cx, 0, font)
    m = int(px * 0.25)
    ox, oy = int(x) - m, int(y) - m
    size = (int(tw) + 2 * m, int(th) + 2 * m)

    mask = cairo.ImageSurface(cairo.FORMAT_A8, *size)
    cr = cairo.Context(mask)
    cr.translate(-ox, -oy)
    text_path(cr, text, px, weight, cx, 0, font)
    cr.set_fill_rule(cairo.FILL_RULE_WINDING)
    cr.fill()

    # soft drop shadow: many faint offset copies of the shape
    shadow = cairo.ImageSurface(cairo.FORMAT_ARGB32, *size)
    cr = cairo.Context(shadow)
    cr.set_source_rgba(0.04, 0.16, 0.42, 0.022)
    for i in range(10):
        cr.mask_surface(mask, 0, round(px * (0.012 + 0.009 * i)))

    overlay = cairo.ImageSurface(cairo.FORMAT_ARGB32, *size)
    cr = cairo.Context(overlay)
    # inner edges: light caught along the tops, depth along the bottoms (two soft steps)
    d = px * 0.028
    for k in (1.0, 0.5):
        band(cr, mask, (1, 1, 1, 0.45), [(0, 0)], [(0, d * k)])
        band(cr, mask, (0.06, 0.25, 0.65, 0.16), [(0, 0)], [(0, -d * k)])
    # rim: a faint blue halo, then a crisp white outline just outside the shape
    ring = [(math.cos(i * math.pi / 4), math.sin(i * math.pi / 4)) for i in range(8)]
    r1, r2 = max(1.5, px * 0.006), max(2.5, px * 0.016)
    band(cr, mask, (0.10, 0.32, 0.75, 0.28), [(dx * r2, dy * r2) for dx, dy in ring], [(0, 0)])
    band(cr, mask, (1, 1, 1, 0.95), [(dx * r1, dy * r1) for dx, dy in ring], [(0, 0)])

    _WORDS[key] = (mask, shadow, overlay, ox, oy, (x, y, tw, th))
    return _WORDS[key]


def band(cr, mask, rgba, keep, cut):
    """Paint rgba where the mask, shifted by each offset in `keep`, covers, minus where it
    shifted by each `cut` covers. E.g. keep=[(0,0)], cut=[(0,d)] = a band along the tops."""
    cr.push_group()
    cr.set_source_rgba(*rgba)
    for dx, dy in keep:
        cr.mask_surface(mask, dx, dy)
    cr.set_operator(cairo.OPERATOR_DEST_OUT)
    cr.set_source_rgba(0, 0, 0, 1)
    for dx, dy in cut:
        cr.mask_surface(mask, dx, dy)
    cr.pop_group_to_source()
    cr.paint()


def glass_text(cr, text, px, weight, cx, cy, alpha, sweep, blurred, w, h, font):
    if alpha <= 0:
        return
    mask, shadow, overlay, ox, oy, (x, y, tw, th) = word_layers(text, px, weight, cx, font)
    cy = round(cy)              # whole pixels: cached layers composite on the fast path
    oy, y = oy + cy, y + cy
    cr.save()                   # every group and paint below stays inside the word's box
    cr.rectangle(ox, oy, mask.get_width(), mask.get_height())
    cr.clip()

    cr.set_source_surface(shadow, ox, oy)
    cr.paint_with_alpha(alpha)

    # body: the blurred backdrop seen through the glass, magnified 12% (refraction),
    # frosted white at the top fading to blue, with a light band sweeping across
    cr.push_group()
    cr.save()
    cr.translate(cx, cy)
    cr.scale(1.12, 1.12)
    cr.translate(-cx, -cy)
    cr.set_source_surface(blurred, 0, 0)
    cr.paint()
    cr.restore()
    g = cairo.LinearGradient(0, y, 0, y + th)
    g.add_color_stop_rgba(0.00, 1, 1, 1, 0.62)
    g.add_color_stop_rgba(0.40, 0.80, 0.89, 1.0, 0.22)
    g.add_color_stop_rgba(1.00, 0.20, 0.45, 0.92, 0.62)
    cr.set_source(g)
    cr.paint()
    if 0 <= sweep <= 1:
        bx = x - tw * 0.3 + sweep * tw * 1.6
        sb = cairo.LinearGradient(bx - th * 0.6, y, bx + th * 0.6, y + th)
        sb.add_color_stop_rgba(0.0, 1, 1, 1, 0)
        sb.add_color_stop_rgba(0.5, 1, 1, 1, 0.65)
        sb.add_color_stop_rgba(1.0, 1, 1, 1, 0)
        cr.set_source(sb)
        cr.paint()
    cr.pop_group_to_source()
    cr.push_group()
    cr.mask_surface(mask, ox, oy)
    cr.pop_group_to_source()
    cr.paint_with_alpha(alpha)

    cr.set_source_surface(overlay, ox, oy)
    cr.paint_with_alpha(alpha)
    cr.restore()


# ------------------------------------------------------------- glass shapes
def frosted(surface, factor=8):
    """A blurred copy of a cairo surface: progressive downscale, then upscale."""
    w, h = surface.get_width(), surface.get_height()
    src, f = surface, 1
    while f < factor:
        f *= 2
        small = cairo.ImageSurface(cairo.FORMAT_ARGB32, max(1, w // f), max(1, h // f))
        cr = cairo.Context(small)
        cr.scale(small.get_width() / src.get_width(), small.get_height() / src.get_height())
        cr.set_source_surface(src, 0, 0)
        cr.get_source().set_filter(cairo.FILTER_GOOD)
        cr.paint()
        src = small
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    cr = cairo.Context(out)
    cr.scale(w / src.get_width(), h / src.get_height())
    cr.set_source_surface(src, 0, 0)
    cr.get_source().set_filter(cairo.FILTER_BILINEAR)
    cr.get_source().set_extend(cairo.EXTEND_PAD)
    cr.paint()
    return out


def rrect_path(x, y, w, h, r):
    """A path builder for a rounded rectangle; grow > 0 enlarges it, < 0 insets it."""
    def path(cr, grow=0.0):
        gx, gy, gw, gh = x - grow, y - grow, w + 2 * grow, h + 2 * grow
        rr = max(0.0, min(r + grow, gw / 2, gh / 2))
        cr.new_sub_path()
        cr.arc(gx + gw - rr, gy + rr, rr, -math.pi / 2, 0)
        cr.arc(gx + gw - rr, gy + gh - rr, rr, 0, math.pi / 2)
        cr.arc(gx + rr, gy + gh - rr, rr, math.pi / 2, math.pi)
        cr.arc(gx + rr, gy + rr, rr, math.pi, 1.5 * math.pi)
        cr.close_path()
    return path


def circle_path(cx, cy, r):
    def path(cr, grow=0.0):
        cr.new_sub_path()
        cr.arc(cx, cy, max(0.0, r + grow), 0, 2 * math.pi)
    return path


def glass_shape(cr, path, box, blurred, *, tint=(1, 1, 1), tint_a=0.18, lift=0.22,
                falloff=0.7, band=34, refract=0.06, bulge=0.0, shadow=(0, 18, 34, 0.22),
                rim=1.0, gloss=0.0):
    """Draw one glass element. `path(cr, grow)` adds its outline; `box` = (x0, y0, x1, y1);
    `blurred` is the frosted backdrop behind it, in the same coordinates.

    The body shows the backdrop magnified by `bulge` overall and by up to `refract` more
    in the `band` along the rim (light bends at the edge), tinted, brighter towards the
    top; a specular rim from the top-left, an inner glow, an optional gloss cap, and a
    thin cool hairline outside separate it from a light backdrop."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if shadow:
        ox, oy, radius, alpha = shadow
        # stacked, ever smaller copies of the outline: dense in the middle, fading out
        # over `radius`, like a blurred silhouette
        steps = 24
        cr.save()
        cr.translate(ox, oy)
        for i in range(steps, 0, -1):
            path(cr, radius * (i / steps) ** 1.5 - radius * 0.45)
            cr.set_source_rgba(0.06, 0.16, 0.38, alpha * 1.3 / steps)
            cr.fill()
        cr.restore()

    def magnified(k):
        cr.save()
        cr.translate(cx, cy)
        cr.scale(k, k)
        cr.translate(-cx, -cy)
        cr.set_source_surface(blurred, 0, 0)
        cr.get_source().set_extend(cairo.EXTEND_PAD)
        cr.paint()
        cr.restore()

    cr.save()
    path(cr)
    cr.clip()
    magnified(1 + bulge)
    rings = 5                      # rim refraction: stronger towards the edge
    for i in range(rings):
        t = (i + 1) / rings
        cr.save()
        path(cr)
        path(cr, -band * (1 - t) ** 1.6)
        cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        cr.clip()
        magnified(1 + bulge + refract * t * t)
        cr.restore()
    cr.set_source_rgba(*tint, tint_a)
    cr.paint()
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgba(0, 1, 1, 1, lift)
    g.add_color_stop_rgba(1, 1, 1, 1, lift * (1 - falloff))
    cr.set_source(g)
    cr.paint()
    for i in range(6):            # inner glow band
        path(cr, -(i + 0.5) * band * 0.45 / 6)
        cr.set_line_width(band * 0.45 / 6 + 0.5)
        cr.set_source_rgba(1, 1, 1, 0.18 * rim * (1 - i / 6) / 2.2)
        cr.stroke()
    if gloss:
        path(cr, -band * 0.18)
        cr.clip()
        g = cairo.LinearGradient(0, y0, 0, y0 + 0.55 * (y1 - y0))
        g.add_color_stop_rgba(0, 1, 1, 1, gloss * 0.85)
        g.add_color_stop_rgba(1, 1, 1, 1, 0)
        cr.set_source(g)
        cr.paint()
    cr.restore()

    lower = cairo.LinearGradient(0, cy, 0, y1)    # a faint dark line inside the lower rim
    lower.add_color_stop_rgba(0, 0.06, 0.16, 0.38, 0)
    lower.add_color_stop_rgba(1, 0.06, 0.16, 0.38, 0.10)
    path(cr, -3.5)
    cr.set_line_width(2.2)
    cr.set_source(lower)
    cr.stroke()
    spec = cairo.LinearGradient(x0, y0, x1, y1)   # specular rim, lit from the top-left
    spec.add_color_stop_rgba(0.0, 1, 1, 1, 0.95 * rim)
    spec.add_color_stop_rgba(0.5, 1, 1, 1, 0.45 * rim)
    spec.add_color_stop_rgba(1.0, 1, 1, 1, 0.60 * rim)
    path(cr, -1.2)
    cr.set_line_width(1.8)
    cr.set_source(spec)
    cr.stroke()
    path(cr, 0.6)                                 # outer hairline
    cr.set_line_width(1.0)
    cr.set_source_rgba(0.30, 0.45, 0.75, 0.16)
    cr.stroke()


def glass_panel(cr, x, y, w, h, r, blurred, **style):
    """A glass window or card: a rounded rectangle (see glass_shape for the style keys)."""
    opts = dict(tint=(0.97, 0.98, 1.0), tint_a=0.20, lift=0.50, falloff=0.35, band=56,
                refract=0.05, shadow=(0, 30, 50, 0.22))
    opts.update(style)
    glass_shape(cr, rrect_path(x, y, w, h, r), (x, y, x + w, y + h), blurred, **opts)


def glass_lens(cr, cx, cy, r, blurred, **style):
    """A round glass lens that magnifies what is behind it (see glass_shape)."""
    opts = dict(tint=(0.25, 0.80, 0.50), tint_a=0.42, lift=0.20, falloff=0.7, band=r * 0.57,
                refract=0.08, bulge=0.12, shadow=(0, 14, 22, 0.24), gloss=0.55)
    opts.update(style)
    glass_shape(cr, circle_path(cx, cy, r), (cx - r, cy - r, cx + r, cy + r), blurred, **opts)

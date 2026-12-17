#!/usr/bin/env python3
"""Renders the Night Cosmos app icon from the pastel planet artwork.

Source: ``store-assets/icon-source-white-pastel-planet.png`` (1024x1024 PNG,
pure white background, pale-blue ringed planet with a small yellow sparkle).

Everything is rendered on white, so the background is keyed out only well enough
to stay exact when it is composited back onto white — which is exactly what the
adaptive icon background, the legacy launcher icons and the store icon do.

Outputs (written by ``render_all``):
  app/src/main/res/mipmap-{mdpi..xxxhdpi}/ic_launcher.png          (legacy square)
  app/src/main/res/mipmap-{mdpi..xxxhdpi}/ic_launcher_round.png    (white circle)
  app/src/main/res/drawable-{mdpi..xxxhdpi}/ic_launcher_foreground.png
  store-assets/icon-512.png

Requires Pillow and numpy (dev-time only; the app itself has no dependencies).
"""
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "app", "src", "main", "res")
STORE = os.path.join(ROOT, "store-assets")
SOURCE = os.path.join(STORE, "icon-source-white-pastel-planet.png")

WHITE = (255, 255, 255, 255)

# Fraction of the canvas the artwork's width occupies.
STORE_FRAC = 0.78      # Play Store 512x512 – a little breathing room around the ring
LEGACY_FRAC = 0.80     # pre-Android 8 square launcher icon
ROUND_FRAC = 0.74      # round launcher icon – planet well inside the white disc
ADAPTIVE_FRAC = 0.54   # 108dp adaptive canvas: keeps the glyph inside the 66dp safe circle

LEGACY_SIZES = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
ADAPTIVE_SIZES = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}


def load_keyed(path=SOURCE):
    """Key the white field out and return (rgba float array, content bbox)."""
    rgb = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    mn = rgb.min(axis=2)
    # the palest art colour (the ring) has min channel 198, so everything at or
    # above 249 is background grain and can be flattened to pure white
    clean = rgb.copy()
    clean[mn >= 249] = 255.0
    mn = clean.min(axis=2)
    # linear ramp in the min channel; exactly invertible over white
    alpha = np.clip((252.0 - mn) / 52.0, 0.0, 1.0)
    out = np.zeros(clean.shape[:2] + (4,), np.float32)
    safe = alpha > 1e-4
    denom = np.maximum(alpha, 1e-4)
    for c in range(3):
        out[:, :, c] = np.where(safe, (clean[:, :, c] - (1.0 - alpha) * 255.0) / denom, 255.0)
    out[:, :, :3] = np.clip(out[:, :, :3], 0.0, 255.0)
    out[:, :, 3] = alpha * 255.0
    ys, xs = np.where(alpha > 0.02)
    return out, (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


def resize_premul(rgba, w, h):
    """Lanczos resize of a float RGBA array, premultiplied so edges get no dark fringe."""
    a = (rgba[:, :, 3:4] / 255.0)
    planes = []
    for c in range(3):
        src = (rgba[:, :, c] * a[:, :, 0]).astype(np.float32)
        plane = Image.fromarray(src, mode="F").resize((w, h), Image.LANCZOS)
        planes.append(np.asarray(plane))
    plane = Image.fromarray(rgba[:, :, 3].astype(np.float32), mode="F").resize((w, h), Image.LANCZOS)
    alpha = np.clip(np.asarray(plane), 0.0, 255.0)
    out = np.zeros((h, w, 4), np.float32)
    an = np.maximum(alpha / 255.0, 1e-6)
    for c in range(3):
        out[:, :, c] = np.clip(planes[c] / an, 0.0, 255.0)
    out[:, :, 3] = alpha
    return out


def to_pil(rgba):
    return Image.fromarray(np.clip(rgba + 0.5, 0, 255).astype(np.uint8), "RGBA")


def _disc_mask(size):
    big = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(big).ellipse([0, 0, size * 4 - 1, size * 4 - 1], fill=255)
    return big.resize((size, size), Image.LANCZOS)


def compose(canvas, frac, glyph, circle=False, bg=WHITE):
    """Composite the glyph centred on a canvas, scaled so its width is ``frac`` of the canvas."""
    base = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0) if circle else bg)
    if circle:
        base.paste(Image.new("RGBA", (canvas, canvas), bg), (0, 0), _disc_mask(canvas))
    gw = max(1, int(round(canvas * frac)))
    gh = max(1, int(round(gw * glyph.shape[0] / glyph.shape[1])))
    base.alpha_composite(to_pil(resize_premul(glyph, gw, gh)),
                         (int(round((canvas - gw) / 2)), int(round((canvas - gh) / 2))))
    return base


def glyph():
    """The artwork cropped to its content, ready to be scaled."""
    rgba, bbox = load_keyed()
    return rgba[bbox[1]:bbox[3], bbox[0]:bbox[2]].copy()


def max_radius_ratio(g):
    """Distance of the furthest visible pixel from the centre, as a fraction of the width."""
    h, w = g.shape[:2]
    ys, xs = np.where(g[:, :, 3] > 8)
    d = np.sqrt((xs - (w - 1) / 2.0) ** 2 + (ys - (h - 1) / 2.0) ** 2)
    return float(d.max()) / w


def save(img, path, rgb=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    (img.convert("RGB") if rgb else img).save(path, "PNG", optimize=True)
    print("wrote", os.path.relpath(path, ROOT), img.size)


def render_all():
    g = glyph()
    ratio = max_radius_ratio(g)

    for density, px in LEGACY_SIZES.items():
        square = compose(px, LEGACY_FRAC, g)
        save(square, os.path.join(RES, f"mipmap-{density}", "ic_launcher.png"))
        save(compose(px, ROUND_FRAC, g, circle=True),
             os.path.join(RES, f"mipmap-{density}", "ic_launcher_round.png"))

    for density, px in ADAPTIVE_SIZES.items():
        fg = compose(px, ADAPTIVE_FRAC, g, bg=(0, 0, 0, 0))
        save(fg, os.path.join(RES, f"drawable-{density}", "ic_launcher_foreground.png"))

    # 108dp canvas, 66dp safe circle: keep the whole glyph inside it on every density
    edge = ADAPTIVE_FRAC * ratio
    assert edge <= 0.3055, f"adaptive foreground reaches {edge:.3f} of the canvas (safe zone 0.3055)"
    print(f"adaptive safe zone: glyph reaches {edge:.3f} of the 108dp canvas (limit 0.3055)")

    # Play Console asks for a 32-bit PNG, so keep the RGBA container with an opaque white field
    store = compose(512, STORE_FRAC, g, bg=(255, 255, 255, 255))
    save(store, os.path.join(STORE, "icon-512.png"))
    return g


if __name__ == "__main__":
    render_all()

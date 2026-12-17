#!/usr/bin/env python3
"""Generates the Night Cosmos launcher icons, store graphics and the in-app
fallback artwork with Pillow. Re-run after changing the visual design:

    python3 tools/generate_icons.py

Outputs:
  app/src/main/res/mipmap-{mdpi..xxxhdpi}/ic_launcher(.png|_round.png)
  app/src/main/res/drawable-{mdpi..xxxhdpi}/ic_launcher_foreground.png
  store-assets/icon-512.png, feature-graphic-1024x500.png
  app/src/main/assets/www/images/default-cosmos.jpg
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "app", "src", "main", "res")
WWW_IMAGES = os.path.join(ROOT, "app", "src", "main", "assets", "www", "images")
STORE = os.path.join(ROOT, "store-assets")


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(len(a)))


def vertical_gradient(size, top, bottom):
    img = Image.new("RGB", (size, size), top)
    d = ImageDraw.Draw(img)
    for y in range(size):
        t = y / max(1, size - 1)
        d.line([(0, y), (size, y)], fill=lerp(top, bottom, t))
    return img


def radial_glow(size, cx, cy, radius, color, max_alpha=90):
    """Soft radial glow layer used for atmosphere behind the planet."""
    small = 256
    glow = Image.new("L", (small, small), 0)
    px = glow.load()
    for y in range(small):
        for x in range(small):
            dx = (x - small / 2) / (small / 2)
            dy = (y - small / 2) / (small / 2)
            d = min(1.0, math.sqrt(dx * dx + dy * dy))
            v = (1 - d) ** 2
            px[x, y] = int(max_alpha * v)
    glow = glow.resize((int(radius * 2), int(radius * 2)), Image.LANCZOS)
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    tint = Image.new("RGBA", glow.size, color + (255,))
    tint.putalpha(glow)
    layer.paste(tint, (int(cx - radius), int(cy - radius)), tint)
    return layer


def star_layer(size, seed, count, max_radius=None, area=None):
    rng = random.Random(seed)
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    max_r = max_radius if max_radius is not None else size * 0.0045
    x0, y0, x1, y1 = area if area else (0, 0, size, size)
    palette = [(255, 255, 255), (199, 210, 254), (147, 197, 253), (253, 230, 138)]
    for _ in range(count):
        x = rng.uniform(x0, x1)
        y = rng.uniform(y0, y1)
        r = rng.uniform(max_r * 0.25, max_r) * (1.6 if rng.random() < 0.08 else 1.0)
        c = rng.choice(palette)
        a = rng.randint(70, 235)
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (a,))
    return layer


def sparkle_layer(size, cx, cy, r, color=(253, 224, 71, 255)):
    """Four-point star sparkle."""
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    pts = []
    for i in range(8):
        ang = math.radians(i * 45 - 90)
        rr = r if i % 2 == 0 else r * 0.28
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=color)
    return layer


def make_ring(size, cx, cy, rx, ry, width, angle, color=(253, 230, 138, 255)):
    full = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(full)
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=color, width=max(1, int(width)))
    upper = Image.new("L", (size, size), 0)
    ImageDraw.Draw(upper).rectangle([0, 0, size, cy], fill=255)
    lower = Image.new("L", (size, size), 0)
    ImageDraw.Draw(lower).rectangle([0, cy, size, size], fill=255)
    empty = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    back = Image.composite(full, empty, upper).rotate(angle, resample=Image.BICUBIC, center=(cx, cy))
    front = Image.composite(full, empty, lower).rotate(angle, resample=Image.BICUBIC, center=(cx, cy))
    return back, front


def make_planet(size, cx, cy, r):
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    bbox = (int(cx - r), int(cy - r), int(cx + r), int(cy + r))
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([bbox[0], bbox[1], bbox[2], bbox[3]], fill=255)

    grad = Image.new("RGBA", (w, h))
    px = grad.load()
    c1, c2, c3 = (236, 240, 255), (129, 140, 248), (55, 48, 163)
    for y in range(h):
        fy = y / max(1, h - 1)
        for x in range(w):
            t = x / max(1, w - 1) * 0.45 + fy * 0.55
            if t < 0.5:
                c = lerp(c1, c2, t / 0.5)
            else:
                c = lerp(c2, c3, (t - 0.5) / 0.5)
            px[x, y] = c + (255,)
    layer.paste(grad, bbox, mask.crop(bbox))

    highlight = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(highlight).ellipse(
        [cx - r * 0.62, cy - r * 0.74, cx - r * 0.02, cy - r * 0.20],
        fill=(255, 255, 255, 80),
    )
    highlight = highlight.filter(ImageFilter.GaussianBlur(max(1, r * 0.10)))
    highlight = Image.composite(highlight, Image.new("RGBA", (size, size), (0, 0, 0, 0)), mask)
    layer = Image.alpha_composite(layer, highlight)
    return layer


def render_art(size, with_background=True, scale=1.0, center=None):
    """Renders the Night Cosmos emblem at the given canvas size."""
    if with_background:
        img = vertical_gradient(size, (13, 18, 44), (6, 9, 22)).convert("RGBA")
        img = Image.alpha_composite(img, radial_glow(size, size * 0.50, size * 0.52, size * 0.62, (99, 102, 241), 75))
        img = Image.alpha_composite(img, radial_glow(size, size * 0.82, size * 0.20, size * 0.35, (56, 189, 248), 42))
        img = Image.alpha_composite(img, star_layer(size, seed=17, count=85))
    else:
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        img = Image.alpha_composite(img, star_layer(size, seed=17, count=14, max_radius=size * 0.0032))

    cx, cy = center if center else (size * 0.50, size * 0.52)
    planet_r = size * 0.185 * scale
    ring_rx = size * 0.335 * scale
    ring_ry = size * 0.088 * scale
    ring_w = size * 0.030 * scale

    if with_background:
        img = Image.alpha_composite(img, radial_glow(size, cx, cy, planet_r * 2.4, (129, 140, 248), 85))

    back, front = make_ring(size, cx, cy, ring_rx, ring_ry, ring_w, -18)
    img = Image.alpha_composite(img, back)
    img = Image.alpha_composite(img, make_planet(size, cx, cy, planet_r))
    img = Image.alpha_composite(img, front)

    img = Image.alpha_composite(img, sparkle_layer(
        size, cx + planet_r * 1.42, cy - planet_r * 1.30, size * 0.060 * scale, (253, 224, 71, 255)))
    img = Image.alpha_composite(img, sparkle_layer(
        size, cx - planet_r * 1.62, cy + planet_r * 0.95, size * 0.032 * scale, (199, 210, 254, 230)))
    return img


def downscale(img, target):
    return img.resize((target, target), Image.LANCZOS)


def circle_crop(img):
    w, h = img.size
    mask = Image.new("L", (w * 2, h * 2), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, w * 2 - 1, h * 2 - 1], fill=255)
    mask = mask.resize((w, h), Image.LANCZOS)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def save(img, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, "PNG", optimize=True)
    print("wrote", os.path.relpath(path, ROOT), img.size)


def main():
    # 1) Legacy launcher icons (API 24-25) + round variants
    legacy_sizes = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
    master_legacy = render_art(1024, with_background=True)
    for density, px in legacy_sizes.items():
        icon = downscale(master_legacy, px).convert("RGBA")
        save(icon, os.path.join(RES, f"mipmap-{density}", "ic_launcher.png"))
        save(circle_crop(icon), os.path.join(RES, f"mipmap-{density}", "ic_launcher_round.png"))

    # 2) Adaptive icon foreground (108dp canvas, artwork inside the 66dp safe zone)
    adaptive_sizes = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}
    fg_master = render_art(864, with_background=False, scale=0.80)
    for density, px in adaptive_sizes.items():
        fg = downscale(fg_master, px)
        save(fg, os.path.join(RES, f"drawable-{density}", "ic_launcher_foreground.png"))

    # 3) Store assets
    save(downscale(master_legacy, 512), os.path.join(STORE, "icon-512.png"))

    fw, fh = 1024, 500
    bg = Image.new("RGB", (fw, fh), (8, 12, 30))
    d = ImageDraw.Draw(bg)
    for y in range(fh):
        t = y / (fh - 1)
        d.line([(0, y), (fw, y)], fill=lerp((13, 18, 48), (5, 7, 18), t))
    bg = bg.convert("RGBA")
    bg = Image.alpha_composite(bg, radial_glow(1024, 820, 240, 420, (99, 102, 241), 95).crop((0, 0, 1024, 500)))
    star_canvas = star_layer(1024, seed=5, count=110)
    bg.alpha_composite(star_canvas.crop((0, 0, 1024, 500)))

    emblem = render_art(500, with_background=False, scale=0.72, center=(250, 255))
    bg.alpha_composite(emblem, (1024 - 520, 10))

    font_serif = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf"
    font_sans = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
    title_font = ImageFont.truetype(font_serif, 70)
    sub_font = ImageFont.truetype(font_sans, 28)
    small_font = ImageFont.truetype(font_sans, 22)
    d = ImageDraw.Draw(bg)
    d.text((72, 166), "Night Cosmos", font=title_font, fill=(241, 245, 249, 255))
    d.text((76, 268), "우주아저씨의 차분한 밤하늘 이야기", font=sub_font, fill=(199, 210, 254, 255))
    d.rounded_rectangle([76, 336, 430, 382], radius=23, fill=(129, 140, 248, 46), outline=(129, 140, 248, 150), width=2)
    d.text((100, 344), "매일 저녁 새로 올라오는 우주 이야기", font=small_font, fill=(226, 232, 240, 255))
    save(bg.convert("RGB"), os.path.join(STORE, "feature-graphic-1024x500.png"))

    # 4) In-app fallback card image (16:9)
    fallback = render_art(960, with_background=True).crop((0, 150, 960, 690)).resize((480, 270), Image.LANCZOS)
    os.makedirs(WWW_IMAGES, exist_ok=True)
    fallback.convert("RGB").save(os.path.join(WWW_IMAGES, "default-cosmos.jpg"), "JPEG", quality=86)
    print("wrote", os.path.relpath(os.path.join(WWW_IMAGES, "default-cosmos.jpg"), ROOT))


if __name__ == "__main__":
    main()

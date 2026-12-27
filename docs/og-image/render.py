#!/usr/bin/env python3
"""Render the TTNCRSH GitHub social preview (1280x640 PNG).

Editable source for docs/og-image.png. Re-run after changing copy or colours:
    python3 docs/og-image/render.py
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1280, 640
OUT = Path(__file__).resolve().parent.parent / "og-image.png"
ROOT = Path(__file__).resolve().parents[2]
MONO = "/System/Library/Fonts/SFNSMono.ttf"
SANS = "/System/Library/Fonts/SFNS.ttf"
SERIF = "/System/Library/Fonts/NewYork.ttf"
COND = "/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf"
DIN = "/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf"
EMOJI = "/System/Library/Fonts/Apple Color Emoji.ttc"


def font(size, weight="Regular", path=MONO):
    f = ImageFont.truetype(path, size)
    if weight:
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
    return f


def tint(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def tw(d, s, f):
    return d.textlength(s, font=f)


def rr(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if tw(d, trial, f) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def paste_rgba(img, path, box, mode="fit", radius=0):
    im = Image.open(path).convert("RGBA")
    bx1, by1, bx2, by2 = box
    bw, bh = bx2 - bx1, by2 - by1
    if mode == "stretch":
        im = im.resize((bw, bh), Image.LANCZOS)
    else:
        s = min(bw / im.width, bh / im.height)
        im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
        bx1 += (bw - im.width) // 2
        by1 += (bh - im.height) // 2
    if radius:
        mask = Image.new("L", im.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=radius, fill=255)
        im.putalpha(mask)
    img.paste(im, (int(bx1), int(by1)), im)
    return (int(bx1), int(by1), int(bx1 + im.width), int(by1 + im.height))


def save(img):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT, "PNG", optimize=True)
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes, {W}x{H})")


_TMP = ImageDraw.Draw(Image.new("RGB", (1, 1)))


def fit_font(text, maxw, size, weight="Heavy", path=MONO):
    while size > 12:
        f = font(size, weight, path)
        if _TMP.textlength(text, font=f) <= maxw:
            return f
        size -= 2
    return font(size, weight, path)


def shade(c, factor):
    r, g, b = tint(c)
    return tuple(max(0, min(255, round(v * factor))) for v in (r, g, b))


def tracked(d, xy, text, f, fill, spacing=2):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill)
        x += d.textlength(ch, font=f) + spacing
    return x


def bez(p0, p1, p2, n=28):
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((
            (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
            (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1],
        ))
    return pts


def dashed(d, pts, fill, width=2, dash=10, gap=7):
    dist = 0.0
    on = True
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        seg = math.hypot(x2 - x1, y2 - y1)
        if seg == 0:
            continue
        ux, uy = (x2 - x1) / seg, (y2 - y1) / seg
        pos = 0.0
        while pos < seg:
            step = min((dash if on else gap) - dist, seg - pos)
            if on:
                d.line((x1 + ux * pos, y1 + uy * pos, x1 + ux * (pos + step), y1 + uy * (pos + step)), fill=fill, width=width)
            pos += step
            dist += step
            if dist >= (dash if on else gap):
                dist = 0.0
                on = not on
import json


def main():
    INK, MUTED, TEAL, AMBER, CORAL = "#ecf7f8", "#8fb0b6", "#3fd0c9", "#ffb454", "#ff6b4a"
    img = Image.new("RGB", (W, H), "#07151b")
    d = ImageDraw.Draw(img)

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((620, 60, 1240, 620), fill=(47, 198, 190, 22))
    glow = glow.filter(ImageFilter.GaussianBlur(110))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    d = ImageDraw.Draw(img)

    # ---------------- map panel ----------------
    px1, py1, px2, py2 = 612, 44, 1220, 596
    rr(d, (px1, py1, px2, py2), 24, fill="#081b22", outline="#1c4750", width=2)

    data = json.loads((ROOT / "docs/og-image/trenton_streets.json").read_text())
    xs = [p[0] for seg in data["segments"] for p in seg[0]]
    ys = [p[1] for seg in data["segments"] for p in seg[0]]
    sx0, sx1, sy0, sy1 = min(xs), max(xs), min(ys), max(ys)
    # 0.858 = (lon span x cos 40.2N) / lat span of the export grid
    aspect = (sx1 - sx0) / (sy1 - sy0) * 0.858
    maph = 420
    mapw = round(maph * aspect)
    mx = px1 + (px2 - px1 - mapw) // 2
    my = 96

    def T(p):
        return (mx + (p[0] - sx0) / (sx1 - sx0) * mapw, my + (p[1] - sy0) / (sy1 - sy0) * maph)

    # faint survey grid behind the streets
    for gx in range(px1 + 20, px2 - 12, 40):
        d.line((gx, py1 + 56, gx, py2 - 84), fill="#0c242b", width=1)
    for gy in range(py1 + 64, py2 - 76, 40):
        d.line((px1 + 12, gy, px2 - 12, gy), fill="#0c242b", width=1)

    # hotspots glow
    hg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hg)
    for pts_n, risk, crashes in data["segments"]:
        if crashes >= 8:
            mid = pts_n[len(pts_n) // 2]
            gx, gy = T(mid)
            hd.ellipse((gx - 15, gy - 15, gx + 15, gy + 15), fill=(255, 140, 80, 115))
    hg = hg.filter(ImageFilter.GaussianBlur(8))
    img = Image.alpha_composite(img.convert("RGBA"), hg).convert("RGB")
    d = ImageDraw.Draw(img)

    # street segments colored by crash count
    for pts_n, risk, crashes in data["segments"]:
        pts = [T(p) for p in pts_n]
        if crashes >= 20:
            col, w = CORAL, 4
        elif crashes >= 8:
            col, w = AMBER, 3
        elif crashes >= 3:
            col, w = "#5ed0c7", 3
        elif crashes >= 1:
            col, w = "#3a9ea3", 2
        else:
            col, w = "#1d4a54", 2
        d.line(pts, fill=col, width=w, joint="curve")

    # compass hint
    d.text((px1 + 30, py2 - 106), "DELAWARE RIVER \u2192", font=font(13, "Semibold"), fill="#3f6b74")
    d.text((px2 - 30, py2 - 106), "N \u2191", font=font(13, "Semibold"), fill="#3f6b74", anchor="ra")

    # top HUD
    d.ellipse((px1 + 28, 68, px1 + 38, 78), fill=TEAL)
    tracked(d, (px1 + 48, 66), "TRENTON, NJ  \u00b7  CRASH RISK ENGINE", font(16, "Semibold"), "#9fd4d6", 1.4)
    d.text((px2 - 28, 67), "4,256 SEGMENTS", font=font(14, "Medium"), fill=MUTED, anchor="ra")

    # legend footer inside panel
    ly = 540
    items = [("#1d4a54", "0"), ("#3a9ea3", "1\u20132"), ("#5ed0c7", "3\u20137"), (AMBER, "8\u201319"), (CORAL, "20+")]
    lx = px1 + 42
    for col, label in items:
        rr(d, (lx, ly, lx + 20, ly + 12), 3, fill=col)
        d.text((lx + 27, ly - 3), label, font=font(16, "Medium"), fill="#9fb9be")
        lx += 27 + int(tw(d, label, font(16, "Medium"))) + 26
    d.text((px2 - 30, ly - 2), "crashes / segment", font=font(14), fill="#5f848a", anchor="ra")

    # ---------------- left column ----------------
    tracked(d, (66, 46), "TRENTON, NJ  \u00b7  CITY CRASH-RISK ENGINE", font(16, "Semibold"), TEAL, 1.4)
    wf = font(98, "Heavy", SANS)
    d.text((60, 74), "TTN", font=wf, fill=INK)
    tx = 60 + tw(d, "TTN", wf)
    d.text((tx, 74), "CRSH", font=wf, fill=TEAL)

    serif = font(32, "Medium", SERIF)
    d.text((66, 200), "Street-level crash risk for", font=serif, fill="#d9eef0")
    d.text((66, 240), "Trenton, New Jersey.", font=serif, fill="#d9eef0")

    sub = font(20, "Regular", SANS)
    y = 300
    for line in wrap(d, "An exploratory map of 4,256 street segments, crash history, speed limits, and block-group context \u2014 queried locally in your browser with DuckDB-WASM.", sub, 486):
        d.text((66, y), line, font=sub, fill="#a9c6ca")
        y += 29

    # stats
    for k, (num, label) in enumerate((("4,256", "ROAD SEGMENTS"), ("993", "CRASH RECORDS \u00b7 NJDOT 2018\u20132023"))):
        sx = 66 + k * 248
        d.text((sx, 430), num, font=font(44, "Heavy", SANS), fill=TEAL if k == 0 else INK)
        d.text((sx, 486), label, font=font(13, "Semibold"), fill=MUTED)

    rr(d, (66, 530, 442, 566), 18, fill="#0c242b", outline="#1c4750", width=1)
    d.text((84, 539), "EXPLORATORY VIEWER \u00b7 NOT A CAUSAL MODEL", font=font(15, "Semibold"), fill="#8fb0b6")

    d.text((66, 592), "github.com/toshon-jennings/TTNCRSH", font=font(18), fill="#5d838a")
    save(img)


if __name__ == "__main__":
    main()

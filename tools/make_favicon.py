# -*- coding: utf-8 -*-
"""生成 CoinDozer / 推币机 的 favicon（金币 + 星形，深蓝圆角底）。

产出：
  CoinDozer-build/favicon-64.png   64x64，写进 <link rel="icon"> 的 base64
  CoinDozer-build/favicon-180.png  180x180，apple-touch-icon 用
同时把 base64 打到标准输出，方便贴进 template.html。

用法：  python tools\\make_favicon.py
"""

import base64
import io
import math
import os
import struct
import sys

from PIL import Image, ImageDraw

SIZE = 64          # 最终尺寸
SS = 8             # 超采样倍数
W = SIZE * SS

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT_DIR = os.path.join(REPO, "CoinDozer-build")

NAVY_TOP = (26, 44, 66)
NAVY_BOT = (7, 13, 21)
GOLD_HI = (255, 236, 176)
GOLD_LO = (200, 140, 44)
RIM = (150, 100, 26)
STAR_HI = (255, 248, 214)
STAR_LO = (240, 192, 92)
STAR_EDGE = (122, 78, 14)


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def round_rect_mask(size, radius):
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return m


def bg_layer():
    """深蓝竖向渐变 + 中心微亮，圆角裁切。"""
    img = Image.new("RGB", (W, W))
    px = img.load()
    cx = cy = W / 2
    for y in range(W):
        for x in range(W):
            t = y / (W - 1)
            # 中间亮一点，制造聚光感
            dist = math.hypot(x - cx, y - cy) / (W * 0.72)
            glow = max(0.0, 1.0 - dist) * 0.22
            base = lerp(NAVY_TOP, NAVY_BOT, t)
            px[x, y] = tuple(min(255, int(c * (1 + glow))) for c in base)
    img = img.convert("RGBA")
    img.putalpha(round_rect_mask(W, int(W * 0.22)))
    return img


def star_points(cx, cy, r_out, r_in, rot=-math.pi / 2):
    pts = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        a = rot + i * math.pi / 5
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def coin_layer():
    """金币盘 + 内外圈 + 星形，全部超采样绘制。"""
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    cx, cy = W * 0.5, W * 0.5
    r = W * 0.335

    # 币身竖向渐变（用逐像素按圆裁切实现）
    body = Image.new("RGB", (W, W))
    bp = body.load()
    for y in range(W):
        t = (y - (cy - r)) / (2 * r)
        t = min(1.0, max(0.0, t))
        col = lerp(GOLD_HI, GOLD_LO, t ** 0.85)
        for x in range(W):
            bp[x, y] = col
    mask = Image.new("L", (W, W), 0)
    ImageDraw.Draw(mask).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    img.paste(body, (0, 0), mask)

    # 外圈压边
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=RIM, width=int(W * 0.028))
    # 内圈细线
    r2 = r * 0.80
    d.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], outline=RIM, width=int(W * 0.012))

    # 星形（描边 + 渐变填充）
    star = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    sd = ImageDraw.Draw(star)
    sd.polygon(star_points(cx, cy, r * 0.62, r * 0.27), fill=(255, 255, 255, 255))
    grad = Image.new("RGB", (W, W))
    gp = grad.load()
    for y in range(W):
        t = min(1.0, max(0.0, (y - (cy - r * 0.6)) / (1.2 * r)))
        col = lerp(STAR_HI, STAR_LO, t)
        for x in range(W):
            gp[x, y] = col
    img.paste(grad, (0, 0), star)
    d.polygon(star_points(cx, cy, r * 0.62, r * 0.27), outline=STAR_EDGE, width=int(W * 0.014))

    return img


def build(size):
    base = bg_layer()
    base.alpha_composite(coin_layer())
    return base.resize((size, size), Image.LANCZOS)


def write_ico(png_path, ico_path, sizes=(16, 24, 32, 48)):
    """把多尺寸塞进一个 .ico（PNG 压缩条目），部分浏览器/旧设备更认它。"""
    frames = [build(s) for s in sizes]
    blobs = []
    for f in frames:
        b = io.BytesIO()
        f.save(b, format="PNG")
        blobs.append(b.getvalue())

    out = bytearray(struct.pack("<HHH", 0, 1, len(blobs)))
    offset = 6 + 16 * len(blobs)
    for f, blob in zip(frames, blobs):
        w = 0 if f.width >= 256 else f.width
        h = 0 if f.height >= 256 else f.height
        out += struct.pack("<BBBBHHII", w, h, 0, 0, 1, 32, len(blob), offset)
        offset += len(blob)
    for blob in blobs:
        out += blob
    with open(ico_path, "wb") as fp:
        fp.write(out)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    png64 = os.path.join(OUT_DIR, "favicon-64.png")
    build(64).save(png64, format="PNG", optimize=True)
    png180 = os.path.join(OUT_DIR, "favicon-180.png")
    build(180).save(png180, format="PNG", optimize=True)
    ico = os.path.join(OUT_DIR, "favicon.ico")
    write_ico(png64, ico)

    b64 = base64.b64encode(open(png64, "rb").read()).decode("ascii")
    open(os.path.join(OUT_DIR, "favicon-64.b64.txt"), "w", encoding="ascii").write(b64)

    print("png64", os.path.getsize(png64), "B")
    print("png180", os.path.getsize(png180), "B")
    print("ico", os.path.getsize(ico), "B")
    print("b64 len", len(b64))


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""生成站点 OG 分享图 website/og-image.png（1200x630）。

配色对齐落地页：深色底 #05080d，品牌蓝渐变，暖阳点 #ffd08a。
重跑即可再生成，不改游戏与页面逻辑。
"""
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "website" / "og-image.png"

W, H = 1200, 630
INK = "#05080d"
CARD = "#10151c"
SNOW = "#f4f7fb"
DIM = (244, 247, 251, 168)
SUN = "#ffd08a"

FONT_CN = os.environ.get("COLD_FONT_CN", r"C:\Windows\Fonts\msyh.ttc")


def font(size, bold=False):
    # msyh.ttc 第 0 常规；bold 取同字体加大字号，PIL 无独立粗体索引时用描边加强
    return ImageFont.truetype(FONT_CN, size)


def letter_spaced(draw, xy, text, fnt, fill, spacing=8):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += draw.textlength(ch, font=fnt) + spacing


def main():
    img = Image.new("RGB", (W, H), INK)
    dr = ImageDraw.Draw(img)

    # 背景竖向渐变
    top = (5, 8, 13)
    bot = (13, 20, 29)
    for y in range(H):
        t = y / H
        dr.line([(0, y), (W, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))

    # 远山 / 近山剪影
    dr.polygon([(0, 430), (260, 250), (520, 420), (760, 235), (1000, 410),
                (1200, 290), (1200, H), (0, H)], fill=(16, 26, 38))
    dr.polygon([(0, 530), (300, 375), (600, 530), (900, 360), (1200, 520),
                (1200, H), (0, H)], fill=(10, 15, 23))

    # 暖阳
    dr.ellipse([(906, 126), (1014, 234)], fill=SUN)

    # 标题与文案
    dr.text((96, 196), "雪迹", font=font(104), fill=SNOW)
    letter_spaced(dr, (100, 330), "COLD SMOKE", font(34), DIM, spacing=10)
    dr.text((100, 408), "WebGL 雪山滑行小游戏 · 浏览器打开即玩", font=font(28), fill=DIM)

    # 底部细品牌线
    dr.rectangle([(96, 500), (360, 504)], fill=(126, 166, 255))

    img.save(OUT, "PNG", optimize=True)
    print("[og-image]", OUT, OUT.stat().st_size, "B")


if __name__ == "__main__":
    main()

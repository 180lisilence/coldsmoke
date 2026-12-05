# -*- coding: utf-8 -*-
"""P1-2：把游戏用到的三套 Google Fonts 子集拉取为站点自托管资产。

输出到 website/fonts/：
- <key>.css：@font-face 规则，woff2 地址改写为同目录相对路径；
- <key>-<idx>.woff2：实际字体切片。
仅保留 CSS 中返回的切片；无网/字体缺失时游戏仍回退系统字体。
"""
import re
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "website" / "fonts"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")

NOTO_TEXT = ("雪迹出发一个人，座山直往下开阔大坡陡树林起伏雪槽跳台深粉脊"
             "蘑菇日落继续滑天色与气视角路段偶遇换操作说明声音全屏回到顶版本对比设置")

FONTS = [
    ("jost", "https://fonts.googleapis.com/css2?family=Jost:wght@300;400;500&display=swap"),
    ("cormorant", "https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@300;500;700&display=swap"),
    ("noto-serif-sc", "https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@300;500;700&display=swap&text="
     + urllib.parse.quote(NOTO_TEXT)),
]

URL_RE = re.compile(r"url\((https://fonts\.gstatic\.com/[^)]+)\)")


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    total = 0
    for key, css_url in FONTS:
        css = fetch(css_url).decode("utf-8")
        urls = URL_RE.findall(css)
        if not urls:
            raise SystemExit("%s: CSS 中未找到字体切片" % key)
        seen = {}
        for gurl in urls:
            if gurl not in seen:
                data = fetch(gurl)
                if data[:4] != b"wOF2":
                    raise SystemExit("%s: 切片不是 woff2：%s" % (key, gurl))
                fname = "%s-%d.woff2" % (key, len(seen))
                (OUT / fname).write_bytes(data)
                total += len(data)
                seen[gurl] = fname
                print("  %s <- %s (%d B)" % (fname, gurl, len(data)))
            css = css.replace(gurl, "./" + seen[gurl])
        (OUT / (key + ".css")).write_text(css, encoding="utf-8")
        print("[css] %s.css (%d 去重切片)" % (key, len(seen)))
    print("总计 woff2 体积：%d B (%.1f KB)" % (total, total / 1024))


if __name__ == "__main__":
    main()

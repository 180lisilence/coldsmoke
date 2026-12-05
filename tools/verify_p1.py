# -*- coding: utf-8 -*-
"""P1/P2 部署后远端复核：字体 MIME、页面元信息、SW 注册、游戏本地字体引用。"""
import urllib.request
import urllib.error

BASE = "http://59.110.105.227:8081/coldsmoke"

FONTS = [
    "fonts/jost.css", "fonts/cormorant.css", "fonts/noto-serif-sc.css",
    "fonts/jost-0.woff2", "fonts/jost-1.woff2", "fonts/jost-2.woff2",
    "fonts/cormorant-0.woff2", "fonts/cormorant-1.woff2", "fonts/cormorant-2.woff2",
    "fonts/cormorant-3.woff2", "fonts/cormorant-4.woff2",
    "fonts/noto-serif-sc-0.woff2",
]

PAGES = {
    "落地页": "/official/",
    "选择页": "/play/",
    "版本一": "/play/first.html",
    "版本二": "/play/second.html",
    "隐私页": "/official/privacy.html",
}


def head(path):
    req = urllib.request.Request(BASE + path, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, r.headers.get("Content-Type"), r.headers.get("Content-Length")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type"), None


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=20) as r:
        return r.read().decode("utf-8", "replace")


def main():
    print("== 字体资源 ==")
    for f in FONTS:
        st, ct, cl = head("/" + f)
        expect = "font/woff2" if f.endswith(".woff2") else "text/css"
        ok = st == 200 and (ct or "").startswith(expect)
        print("  %-32s %s %s %s %s" % (f, st, ct, cl, "PASS" if ok else "FAIL"))

    print("== 页面内容 ==")
    bodies = {k: get(v) for k, v in PAGES.items()}
    landing, sel = bodies["落地页"], bodies["选择页"]
    g1, g2 = bodies["版本一"], bodies["版本二"]

    checks = [
        ("落地页 canonical", 'rel="canonical" href="https://lizyi.asia/coldsmoke/official/"' in landing),
        ("落地页 OG title", 'og:title" content="雪迹 Cold Smoke' in landing),
        ("落地页 SW 注册", "navigator.serviceWorker.register('../sw.js')" in landing),
        ("选择页 canonical", 'rel="canonical" href="https://lizyi.asia/coldsmoke/play/"' in sel),
        ("选择页 OG url", 'og:url" content="https://lizyi.asia/coldsmoke/play/"' in sel),
        ("选择页 SW 注册", "navigator.serviceWorker.register('../sw.js')" in sel),
        ("选择页本机留存说明", "保存在当前浏览器本机，不上传服务器" in sel),
        ("隐私页 canonical", "official/privacy.html" in bodies["隐私页"]),
        ("版本一本地字体", "../fonts/jost.css" in g1 and "../fonts/noto-serif-sc.css" in g1),
        ("版本二本地字体", "../fonts/jost.css" in g2 and "../fonts/noto-serif-sc.css" in g2),
        ("版本一无外链字体", "fonts.googleapis.com" not in g1 and "fonts.gstatic.com" not in g1),
        ("版本二无外链字体", "fonts.googleapis.com" not in g2 and "fonts.gstatic.com" not in g2),
    ]
    for name, ok in checks:
        print("  %-24s %s" % (name, "PASS" if ok else "FAIL"))

    sm = get("/sitemap.xml")
    print("  sitemap 5 条 URL:", "PASS" if sm.count("<loc>") == 5 else "FAIL", sm.count("<loc>"))

    st, ct, cl = head("/og-image.png")
    ok = st == 200 and (ct or "").startswith("image/png")
    print("  og-image.png", st, ct, cl, "PASS" if ok else "FAIL")
    for name, body in (("落地页", landing), ("选择页", sel), ("隐私页", bodies["隐私页"])):
        has = 'og:image" content="https://lizyi.asia/coldsmoke/og-image.png"' in body
        print("  %s og:image 引用 %s" % (name, "PASS" if has else "FAIL"))


if __name__ == "__main__":
    main()

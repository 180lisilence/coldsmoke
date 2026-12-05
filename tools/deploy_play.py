# -*- coding: utf-8 -*-
"""P0 部署：把选择页与两版游戏挂到 /coldsmoke/play/ 可玩路径。

- 选择页由 assets/index.html 生成 web 版（改写站内链接、替换壳层隐私表述），
  本地留存 website/play/index.html；
- 两版游戏 HTML 为自包含单文件，原样上传，不改脚本与物理逻辑；
- 同步落地页与隐私页到 official/；
- HTTP 复核 play/ 目录、两版游戏、落地页可达性与 MIME。
"""
import datetime
import json
import os
import urllib.request
import urllib.error
from pathlib import Path

import paramiko

HOST = os.environ.get("COLD_SSH_HOST", "59.110.105.227")
USER = "root"
KEY = os.environ.get("MARKET_KEY", os.environ.get("COLD_SSH_KEY", r"C:\Users\Administrator\.ssh\yun.pem"))
SITE_DIR = "/www/wwwroot/coldsmoke"
PLAY_DIR = SITE_DIR + "/play"
SITE_URL = "http://59.110.105.227:8081/coldsmoke"

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "android-app" / "app" / "src" / "main" / "assets"
WEB_PLAY = ROOT / "website" / "play"
WEB = ROOT / "website"

# 选择页 web 化替换：旧串 -> 新串；旧串缺失则中止，避免静默改错。
REPLACEMENTS = [
    ('href="games/first.html"', 'href="first.html"'),
    ('href="games/second.html"', 'href="second.html"'),
    ('href="privacy.html"', 'href="../official/privacy.html"'),
    (
        '<div class="tip">按系统返回键可回到本菜单；在本页再按一次会询问是否结束</div>',
        '<div class="tip">浏览器返回键可回到本菜单</div>',
    ),
    (
        '<div class="ctrl">操作：倾斜手机或按住屏幕左右拖动转弯；屏幕按钮换视角、加速、跳跃；M 静音，F 全屏。首次触摸屏幕后声音解锁。</div>',
        '<div class="ctrl">操作：按住屏幕或鼠标左右拖动，或方向键 / A D 转弯；屏幕按钮换视角、加速、跳跃；空格/回车出发，M 静音，F 全屏。首次交互后声音解锁。</div>',
    ),
    (
        """        <p>本应用为本地小游戏，画面与声音由代码实时生成，游玩资源打包在应用内；仅在检查更新时访问官方更新地址，字体在无网时回退系统字体。</p>
        <p>应用不注册账号，不收集、不上传个人信息，不接入统计、广告、支付或第三方账号 SDK。</p>
        <p>安装权限用途：检查到新版本时，需要安装应用内下载的更新包。更新包来自官方更新地址，安装前会校验文件大小与 SHA-256 校验值，校验不一致不会安装。</p>
        <p>若更新下载或安装失败，可选择重试；不更新也可继续使用当前版本。</p>
        <p>网络状态权限：仅用于判断当前是否联网，以决定是否检查更新或加载在线字体；不读取网络身份或通信内容。</p>""",
        """        <p>本作为网页小游戏，画面与声音由代码实时生成；成绩、徽章与变体开关保存在当前浏览器本机，不上传服务器。</p>
        <p>不注册账号，不收集个人信息，不接入统计、广告、支付或第三方账号 SDK。</p>
        <p>网络仅用于加载网页资源（字体随站点自托管）；无网络时自动回退系统字体。</p>""",
    ),
    # P2-2/P2-4：选择页 SEO/OG 元信息
    (
        '<title>雪迹 Cold Smoke</title>',
        """  <title>选择版本 · 雪迹 Cold Smoke</title>
  <meta name="description" content="选择雪迹 Cold Smoke 的版本一开始游玩：版本一雪山滑行场景，版本二同一座山的另一版表现；成绩保存在本机浏览器。">
  <meta name="keywords" content="雪迹,Cold Smoke,雪山滑行,WebGL,小游戏,版本选择">
  <meta name="theme-color" content="#05080d">
  <link rel="canonical" href="https://lizyi.asia/coldsmoke/play/">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="雪迹 Cold Smoke">
  <meta property="og:title" content="选择版本 · 雪迹 Cold Smoke">
  <meta property="og:description" content="WebGL 雪山滑行小游戏，浏览器打开即玩；成绩、徽章与变体开关保存在本机浏览器。">
  <meta property="og:url" content="https://lizyi.asia/coldsmoke/play/">
  <meta property="og:image" content="https://lizyi.asia/coldsmoke/og-image.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">""",
    ),
    # P1-6：版本卡片下方补本机留存说明
    (
        """      <div class="d">2026snowsecond · 同一座山的另一版表现，可换山 seed 与视角。</div>
    </a>
  </div>""",
        """      <div class="d">2026snowsecond · 同一座山的另一版表现，可换山 seed 与视角。</div>
    </a>
    <div class="ctrl" style="margin-top:2px">成绩、徽章与变体开关保存在当前浏览器本机，不上传服务器。</div>
  </div>""",
    ),
    # P1-1：选择页注册 Service Worker（仅安全上下文：https 或 localhost 回环调试）
    (
        '</body>',
        """  <script>
  /* P1-1 Service Worker：仅安全上下文注册；http 内网直连自动跳过 */
  (function () {
    var secure = location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1';
    if (!('serviceWorker' in navigator) || !secure) return;
    navigator.serviceWorker.register('../sw.js').catch(function () {});
  })();
  </script>
</body>""",
    ),
]


def build_selection():
    src = (ASSETS / "index.html").read_text(encoding="utf-8")
    for old, new in REPLACEMENTS:
        if old not in src:
            raise SystemExit("选择页未找到待替换片段：%s" % old[:60])
        src = src.replace(old, new)
    WEB_PLAY.mkdir(parents=True, exist_ok=True)
    out = WEB_PLAY / "index.html"
    out.write_text(src, encoding="utf-8")
    return out, len(src.encode("utf-8"))


def ssh(c, cmd, timeout=120):
    i, o, e = c.exec_command(cmd, timeout=timeout)
    return o.read().decode("utf-8", "replace"), e.read().decode("utf-8", "replace")


def http_head(url):
    req = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.headers.get("Content-Type"), r.headers.get("Content-Length")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type"), None


def main():
    sel_local, sel_size = build_selection()
    print("[local] %s (%d B)" % (sel_local, sel_size))

    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, 22, USER, key_filename=KEY, timeout=20)
    sftp = c.open_sftp()
    ssh(c, "mkdir -p %s %s/fonts" % (PLAY_DIR, SITE_DIR))

    uploads = [
        (str(sel_local), PLAY_DIR + "/index.html"),
        (str(ASSETS / "games" / "first.html"), PLAY_DIR + "/first.html"),
        (str(ASSETS / "games" / "second.html"), PLAY_DIR + "/second.html"),
        (str(WEB / "index.html"), SITE_DIR + "/official/index.html"),
        (str(WEB / "privacy.html"), SITE_DIR + "/official/privacy.html"),
        (str(WEB / "sw.js"), SITE_DIR + "/sw.js"),
        (str(WEB / "sitemap.xml"), SITE_DIR + "/sitemap.xml"),
        (str(WEB / "og-image.png"), SITE_DIR + "/og-image.png"),
    ]
    for f in sorted((WEB / "fonts").iterdir()):
        uploads.append((str(f), SITE_DIR + "/fonts/" + f.name))
    for local, remote in uploads:
        sftp.put(local, remote)
        print("[upload] %s" % remote)

    sftp.close()

    checks = [
        ("选择页", SITE_URL + "/play/", 200),
        ("版本一", SITE_URL + "/play/first.html", 200),
        ("版本二", SITE_URL + "/play/second.html", 200),
        ("落地页", SITE_URL + "/official/index.html", 200),
        ("隐私页", SITE_URL + "/official/privacy.html", 200),
        ("SW", SITE_URL + "/sw.js", 200),
        ("sitemap", SITE_URL + "/sitemap.xml", 200),
        ("字体CSS", SITE_URL + "/fonts/jost.css", 200),
        ("字体切片", SITE_URL + "/fonts/jost-0.woff2", 200),
    ]
    for label, url, expect in checks:
        st, ct, cl = http_head(url)
        ok = st == expect
        print("  %s: HTTP %s %s %s %s" % (label, st, ct, cl, "PASS" if ok else "FAIL"))

    # 选择页内不应残留壳层链接与隐私表述
    body = urllib.request.urlopen(SITE_URL + "/play/index.html", timeout=20).read().decode("utf-8")
    for bad in ("games/first.html", "games/second.html", "安装权限", "检查更新时访问"):
        print("  残留 %s: %s" % (bad, "有(FAIL)" if bad in body else "无(PASS)"))

    listing, _ = ssh(c, "ls -1 %s" % PLAY_DIR)
    snap = ROOT / "docs" / "server-archive" / datetime.date.today().isoformat()
    snap.mkdir(parents=True, exist_ok=True)
    (snap / "play-listing.txt").write_text(listing, encoding="utf-8")
    print("[snapshot] %s" % snap)

    c.close()
    print("DONE")


if __name__ == "__main__":
    main()

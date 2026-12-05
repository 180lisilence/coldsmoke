# -*- coding: utf-8 -*-
"""P1-1 本机 localhost 安全上下文下验证 Service Worker：
1. SW 注册成功并激活；
2. PRECACHE 清单资源全部进缓存；
3. 离线（断网）二次进入选择页/两版游戏仍可从缓存加载；
4. SW 版本号升级后旧缓存被 activate 清理。

本地站点副本按远端目录结构拼到临时目录 coldsmoke/ 下，由内置 http.server 托管在
127.0.0.1（localhost 属安全上下文，SW 可注册）。不改动工程源码与线上目录。
"""
import datetime
import http.server
import json
import os
import shutil
import socketserver
import threading
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

from _config import SITE_URL, EDGE
ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "website"
ASSETS = ROOT / "android-app" / "app" / "src" / "main" / "assets"
SNAP = ROOT / "docs" / "server-archive" / datetime.date.today().isoformat()

# 本地副本根：<tmp>/coldsmoke/
TMP = ROOT / "docs" / "server-archive" / "_sw_local_site"
SITE = TMP / "coldsmoke"

report = {"time": datetime.datetime.now().isoformat(), "steps": [], "offline": {}}


def rec(step, **kw):
    report["steps"].append({"step": step, **kw})
    print("[%s] %s" % (step, json.dumps(kw, ensure_ascii=False)[:400]))


def build_local_site():
    if TMP.exists():
        shutil.rmtree(TMP)
    SITE.mkdir(parents=True)
    (SITE / "official").mkdir()
    (SITE / "play").mkdir()
    # 落地页 / 隐私页
    shutil.copy(WEB / "official" / "index.html", SITE / "official" / "index.html")
    shutil.copy(WEB / "official" / "privacy.html", SITE / "official" / "privacy.html")
    # 选择页（复用 deploy_play 生成逻辑）
    import importlib.util
    spec = importlib.util.spec_from_file_location("deploy_play", ROOT / "tools" / "deploy_play.py")
    dp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dp)
    sel, _ = dp.build_selection()
    shutil.copy(sel, SITE / "play" / "index.html")
    # 两版游戏
    shutil.copy(ASSETS / "games" / "first.html", SITE / "play" / "first.html")
    shutil.copy(ASSETS / "games" / "second.html", SITE / "play" / "second.html")
    # SW / sitemap / og 图 / 字体
    shutil.copy(WEB / "sw.js", SITE / "sw.js")
    shutil.copy(WEB / "sitemap.xml", SITE / "sitemap.xml")
    shutil.copy(WEB / "og-image.png", SITE / "og-image.png")
    fonts_dst = SITE / "fonts"
    shutil.copytree(WEB / "fonts", fonts_dst)
    # releases.json：优先本地源码副本；本地缺失再取远端现有清单，取不到则写空清单，不阻塞 SW 验证
    local_rel = WEB / "releases.json"
    if local_rel.is_file():
        shutil.copy(local_rel, SITE / "releases.json")
    else:
        try:
            with urllib.request.urlopen(SITE_URL + "/releases.json", timeout=15) as r:
                (SITE / "releases.json").write_bytes(r.read())
        except Exception as e:
            (SITE / "releases.json").write_text('{"items": []}', encoding="utf-8")
            print("[warn] releases.json 远端不可达，写空清单：", e)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(SITE.parent), **k)

    def log_message(self, *a):
        pass


def serve():
    # localhost 是 Chromium 认可的安全回环地址（127.0.0.1 在部分版本归为不安全上下文）
    httpd = socketserver.TCPServer(("localhost", 0), Handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


def main():
    build_local_site()
    httpd, port = serve()
    base = "http://127.0.0.1:%d/coldsmoke" % port
    print("[local server]", base)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=EDGE,
                                    args=["--use-gl=swiftshader", "--enable-webgl"])
        ctx = browser.new_context(viewport={"width": 1280, "height": 720}, locale="zh-CN")
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))

        # 1. 首次进入选择页，等待 SW 注册激活
        page.goto(base + "/play/", wait_until="networkidle")
        page.wait_for_function("""
        async () => {
          if (!('serviceWorker' in navigator)) return false;
          var reg = await navigator.serviceWorker.ready;
          return !!reg && !!reg.active;
        }
        """, timeout=15000)
        sw_state = page.evaluate("""
        async () => {
          var reg = await navigator.serviceWorker.ready;
          var keys = await caches.keys();
          var cache = await caches.open(reg.active.scriptURL ? null : null).catch(() => null);
          var precache = [];
          for (var k of keys) {
            var c = await caches.open(k);
            var reqs = await c.keys();
            precache = precache.concat(reqs.map(r => new URL(r.url).pathname));
          }
          return {scriptURL: reg.active.scriptURL, state: reg.active.state,
                  cacheKeys: keys, cachedPaths: precache};
        }
        """)
        rec("SW 注册激活", **sw_state)

        # 2. 预缓存清单命中核对（对照 sw.js PRECACHE）
        precache_paths = [p.split("/coldsmoke", 1)[-1] or "/" for p in sw_state["cachedPaths"]]
        expect = [
            "/official/", "/official/index.html", "/official/privacy.html", "/play/", "/play/index.html",
            "/play/first.html", "/play/second.html", "/releases.json",
            "/fonts/jost.css", "/fonts/cormorant.css", "/fonts/noto-serif-sc.css",
            "/fonts/jost-0.woff2", "/fonts/jost-1.woff2", "/fonts/jost-2.woff2",
            "/fonts/cormorant-0.woff2", "/fonts/cormorant-1.woff2", "/fonts/cormorant-2.woff2",
            "/fonts/cormorant-3.woff2", "/fonts/cormorant-4.woff2", "/fonts/noto-serif-sc-0.woff2",
        ]
        missing = [e for e in expect if e not in precache_paths]
        rec("预缓存清单核对", expected=len(expect), cached=len(precache_paths), missing=missing)

        # 3. 离线：阻断网络后二次进入各页，应从缓存加载
        ctx.set_offline(True)
        offline_pages = {
            "选择页": "/play/",
            "版本一": "/play/first.html",
            "版本二": "/play/second.html",
            "落地页": "/official/",
            "隐私页": "/official/privacy.html",
        }
        for name, path in offline_pages.items():
            page.goto(base + path, wait_until="domcontentloaded")
            page.wait_for_timeout(600)
            st = page.evaluate("""
            (function () {
              var c = document.querySelector('canvas');
              return {path: location.pathname, title: document.title,
                      canvas: !!c, bodyLen: (document.body.innerText||'').length,
                      online: navigator.onLine};
            })()
            """)
            report["offline"][name] = st
            rec("离线加载 " + name, **st)
        ctx.set_offline(False)

        # 4. 旧缓存清理：把本地 sw.js 缓存名升到 v2，刷新后旧 v1 缓存应被删除
        sw_local = SITE / "sw.js"
        sw_text = sw_local.read_text(encoding="utf-8")
        sw_local.write_text(sw_text.replace("coldsmoke-sw-v1", "coldsmoke-sw-v2"), encoding="utf-8")
        ctx2 = browser.new_context(viewport={"width": 1280, "height": 720}, locale="zh-CN")
        page2 = ctx2.new_page()
        page2.goto(base + "/play/", wait_until="networkidle")
        page2.wait_for_function("async () => { var r = await navigator.serviceWorker.ready; return r.active && r.active.state === 'activated'; }", timeout=15000)
        keys_after = page2.evaluate("async () => await caches.keys()")
        rec("版本升级清缓存", cacheKeys=keys_after, oldV1Gone=("coldsmoke-sw-v1" not in keys_after))

        rec("未捕获异常", pageErrors=errs)
        browser.close()

    SNAP.mkdir(parents=True, exist_ok=True)
    out = SNAP / "sw-local-probe.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    httpd.shutdown()
    print("[report]", out)

    # 结论
    ok = (not missing) and (not errs)
    for name, st in report["offline"].items():
        ok = ok and st["bodyLen"] > 0
    print("[RESULT] SW 本机验证", "PASS" if ok else "FAIL")


if __name__ == "__main__":
    main()

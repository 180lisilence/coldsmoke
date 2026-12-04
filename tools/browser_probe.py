# -*- coding: utf-8 -*-
"""P0-6 浏览器侧无头取证（Chromium headless）。

逐页加载落地页 / 选择页 / 两版游戏 / 隐私页，采集：
- 控制台 error/warn、未捕获异常、失败请求；
- 最终 URL、标题、画布数量、WebGL2 可用性、站内链接；
- 游戏页截图与首屏文本片段。
结果落 docs/server-archive/<date>/browser-probe.json 与 screenshots/，不入库。
"""
import datetime
import json
import pathlib
import time

import os
from playwright.sync_api import sync_playwright

BASE = "http://59.110.105.227:8081/coldsmoke"
CHROMIUM = os.path.expanduser(r"~\AppData\Local\ms-playwright\chromium-1255\chrome-win64\chrome.exe")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PAGES = [
    ("落地页", "/official/index.html"),
    ("选择页", "/play/"),
    ("版本一", "/play/first.html"),
    ("版本二", "/play/second.html"),
    ("隐私页", "/official/privacy.html"),
]

ROOT = pathlib.Path(__file__).resolve().parent.parent
SNAP = ROOT / "docs" / "server-archive" / datetime.date.today().isoformat()
SHOT = SNAP / "screenshots"
SHOT.mkdir(parents=True, exist_ok=True)

EVAL_JS = """
(function () {
  return {
    title: document.title,
    canvases: document.querySelectorAll('canvas').length,
    webgl2: (function () {
      var c = document.createElement('canvas');
      return !!(c.getContext('webgl2'));
    })(),
    links: Array.from(document.querySelectorAll('a')).map(function (a) {
      return {text: (a.textContent || '').trim(), href: a.getAttribute('href')};
    }),
    bodyText: (document.body && document.body.innerText || '').slice(0, 400)
  };
})()
"""


def probe_page(context, label, path):
    url = BASE + path
    page = context.new_page()
    logs, errors, failed = [], [], []
    page.on("console", lambda m: logs.append({"type": m.type, "text": m.text}) if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("requestfailed", lambda r: failed.append({"url": r.url, "err": r.failure}))

    started = time.time()
    resp = page.goto(url, wait_until="networkidle", timeout=60000)
    load_ms = int((time.time() - started) * 1000)
    info = page.evaluate(EVAL_JS)
    shot_path = None
    shot_err = None
    if path in ("/play/", "/play/first.html", "/play/second.html"):
        page.wait_for_timeout(1500)
        info["bodyText"] = (page.evaluate("document.body.innerText") or "")[:400]
        if path == "/play/":
            shot_path = str(SHOT / (label + ".png"))
            try:
                page.screenshot(path=shot_path, full_page=False, timeout=8000)
            except Exception as e:  # 游戏画布在软渲染下截图可能超时，不阻塞取证
                shot_err = str(e)
                shot_path = None

    result = {
        "label": label,
        "requested": url,
        "finalUrl": page.url,
        "status": resp.status if resp else None,
        "loadMs": load_ms,
        "info": info,
        "console": logs,
        "pageErrors": errors,
        "requestFailed": failed,
        "screenshot": shot_path,
        "screenshotError": shot_err,
    }
    page.close()
    return result


def main():
    report = {"base": BASE, "time": datetime.datetime.now().isoformat(), "pages": []}
    exe = CHROMIUM if os.path.isfile(CHROMIUM) else EDGE
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True, executable_path=exe,
            args=["--use-gl=swiftshader", "--enable-webgl"])
        for label, path in PAGES:
            ctx = browser.new_context(viewport={"width": 1280, "height": 720}, locale="zh-CN")
            r = probe_page(ctx, label, path)
            report["pages"].append(r)
            ctx.close()
            print("[%s] HTTP %s 画布=%d webgl2=%s 错误=%d 警告=%d 失败请求=%d" % (
                label, r["status"], r["info"]["canvases"], r["info"]["webgl2"],
                len(r["pageErrors"]),
                sum(1 for l in r["console"] if l["type"] == "error"),
                len(r["requestFailed"])))
        browser.close()

    out = SNAP / "browser-probe.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[report] %s" % out)


if __name__ == "__main__":
    main()

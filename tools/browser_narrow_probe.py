# -*- coding: utf-8 -*-
"""P1-4：窄屏/竖屏布局无头复核。

对选择页、两版游戏、落地页、隐私页在三档窄视口下测量：
- 横向是否溢出（scrollWidth > innerWidth + 1）；
- 选择页 body 主轴方向（窄屏应为 column 堆叠）；
- 游戏画布客户尺寸与内部分辨率；
- 未捕获异常与失败请求。
游戏截图在 SwiftShader 软渲染下易超时，本脚本只取指标，不截游戏图。
"""
import datetime
import json
import os
import pathlib

from playwright.sync_api import sync_playwright

BASE = "http://59.110.105.227:8081/coldsmoke"
ROOT = pathlib.Path(__file__).resolve().parent.parent
SNAP = ROOT / "docs" / "server-archive" / datetime.date.today().isoformat()
CHROMIUM = os.path.expanduser(r"~\AppData\Local\ms-playwright\chromium-1255\chrome-win64\chrome.exe")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

PAGES = [
    ("落地页", "/official/"),
    ("选择页", "/play/"),
    ("版本一", "/play/first.html"),
    ("版本二", "/play/second.html"),
    ("隐私页", "/official/privacy.html"),
]
VIEWPORTS = [
    ("手机竖屏 390x844", 390, 844),
    ("小屏手机 360x640", 360, 640),
    ("平板竖屏 768x1024", 768, 1024),
]

METRICS = """
(function () {
  var de = document.documentElement;
  var c = document.querySelector('canvas');
  var body = getComputedStyle(document.body);
  return {
    innerW: window.innerWidth, innerH: window.innerHeight,
    scrollW: de.scrollWidth, scrollH: de.scrollHeight,
    overflowX: de.scrollWidth > window.innerWidth + 1,
    bodyFlexDir: body.flexDirection,
    cards: document.querySelectorAll('a.card').length,
    canvas: c ? {cw: c.clientWidth, ch: c.clientHeight, w: c.width, h: c.height} : null,
    title: document.title
  };
})()
"""


def main():
    report = {"base": BASE, "time": datetime.datetime.now().isoformat(), "viewports": [], "steps": []}
    with sync_playwright() as p:
        exe = CHROMIUM if os.path.isfile(CHROMIUM) else EDGE
        browser = p.chromium.launch(headless=True, executable_path=exe,
                                    args=["--use-gl=swiftshader", "--enable-webgl"])
        for vname, w, h in VIEWPORTS:
            ctx = browser.new_context(viewport={"width": w, "height": h}, locale="zh-CN")
            for label, path in PAGES:
                page = ctx.new_page()
                errs, failed = [], []
                page.on("pageerror", lambda e: errs.append(str(e)))
                page.on("requestfailed", lambda r: failed.append(r.url))
                try:
                    page.goto(BASE + path, wait_until="networkidle", timeout=30000)
                    page.wait_for_timeout(700)
                    m = page.evaluate(METRICS)
                    rec = {"viewport": vname, "page": label, "path": path, **m,
                           "pageErrors": errs, "failedRequests": failed}
                except Exception as e:
                    rec = {"viewport": vname, "page": label, "path": path, "error": str(e),
                           "pageErrors": errs, "failedRequests": failed}
                report["steps"].append(rec)
                print("[%s/%s] %s" % (vname, label, json.dumps(
                    {k: rec.get(k) for k in ("overflowX", "bodyFlexDir", "canvas", "error")},
                    ensure_ascii=False)[:260]))
                if label == "选择页" and vname.startswith("手机竖屏"):
                    SNAP.mkdir(parents=True, exist_ok=True)
                    shot = SNAP / "选择页-窄屏390.png"
                    try:
                        page.screenshot(path=str(shot), timeout=8000)
                        report["selectionShot"] = str(shot)
                    except Exception as e:
                        report["selectionShotError"] = str(e)
                page.close()
            ctx.close()
        browser.close()

    SNAP.mkdir(parents=True, exist_ok=True)
    out = SNAP / "browser-narrow-probe.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[report]", out)


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""P0-6 补充：选择页点击链路与元素状态无头取证。

- 检查更新入口在无容器桥接时保持隐藏；WebGL2 预检提示不出现；
- 点版本一/版本二卡片跳转到对应游戏页，画布存在且尺寸非零；
- 隐私浮层可打开，完整隐私政策链接指向 official/privacy.html。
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

report = {"base": BASE, "time": datetime.datetime.now().isoformat(), "steps": []}


def rec(step, **kw):
    report["steps"].append({"step": step, **kw})
    print("[%s]" % step, json.dumps(kw, ensure_ascii=False)[:300])


def main():
    with sync_playwright() as p:
        exe = CHROMIUM if os.path.isfile(CHROMIUM) else EDGE
        browser = p.chromium.launch(headless=True, executable_path=exe,
                                    args=["--use-gl=swiftshader", "--enable-webgl"])
        ctx = browser.new_context(viewport={"width": 1280, "height": 720}, locale="zh-CN")
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))

        page.goto(BASE + "/play/", wait_until="networkidle")
        state = page.evaluate("""
(function () {
  var cv = document.getElementById('checkver');
  var gw = document.getElementById('glwarn');
  return {
    checkverDisplay: cv ? getComputedStyle(cv).display : 'missing',
    glwarnDisplay: gw ? getComputedStyle(gw).display : 'missing',
    cards: Array.from(document.querySelectorAll('a.card')).map(function (a) {
      return {text: a.textContent.trim().slice(0, 24), href: a.getAttribute('href')};
    }),
    title: document.title
  };
})()
""")
        rec("选择页状态", **state)

        def game_state():
            page.wait_for_timeout(800)
            return page.evaluate("""
(function () {
  var c = document.querySelector('canvas');
  window.dispatchEvent(new Event('resize'));
  return {url: location.pathname, canvas: !!c,
          w: c ? c.width : 0, h: c ? c.height : 0,
          cw: c ? c.clientWidth : 0, ch: c ? c.clientHeight : 0,
          gl2: c ? !!(c.getContext('webgl2')) : false,
          text: (document.body.innerText || '').slice(0, 200)};
})()
""")

        # 版本一点击链路
        page.click('a.card[href="first.html"]')
        page.wait_for_load_state("networkidle")
        g1 = game_state()
        rec("版本一跳转", **g1)

        # 返回选择页再进版本二
        page.go_back(wait_until="networkidle")
        page.click('a.card[href="second.html"]')
        page.wait_for_load_state("networkidle")
        g2 = game_state()
        rec("版本二跳转", **g2)

        # 隐私浮层链路
        page.go_back(wait_until="networkidle")
        page.click('#privacy')
        mask_on = page.evaluate("document.getElementById('mask').classList.contains('on')")
        priv_href = page.evaluate("""
(function () { var a = document.querySelector('.panel .close[href]'); return a ? a.getAttribute('href') : null; })()
""")
        rec("隐私浮层", maskOn=mask_on, privacyHref=priv_href)

        rec("未捕获异常", pageErrors=errs)
        browser.close()

    out = SNAP / "browser-nav-probe.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[report]", out)


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""P1 缓存头补充（幂等）：

- 自托管字体 CSS/woff2：长缓存 + immutable（子集内容固定，文件名不带哈希）；
- sw.js：no-cache, must-revalidate，保证 SW 定义及时更新；
- sitemap.xml：no-store。

流程：备份 -> 插入规则块（已有标记则跳过）-> nginx -t 通过后 reload；
校验失败自动回滚备份。复核回环与公网响应头，留存配置快照。
"""
import datetime
import os
import urllib.request
import urllib.error
from pathlib import Path

import paramiko

HOST = os.environ.get("COLD_SSH_HOST", "59.110.105.227")
USER = os.environ.get("COLD_SSH_USER", "root")
KEY = os.environ.get("MARKET_KEY", os.environ.get("COLD_SSH_KEY", r"C:\Users\Administrator\.ssh\yun.pem"))
CONF = "/etc/nginx/conf.d/yuzhou.conf"
SITE_URL = "http://59.110.105.227:8081/coldsmoke"
MARK = "# P1 font/sw/sitemap cache policy"

ROOT = Path(__file__).resolve().parent.parent

# 锚点：P0-5 游戏 HTML 规则块结束之后插入。
ANCHOR = (
    "        location ~ ^/coldsmoke/play/(first|second)\\.html$ {\n"
    "            add_header Cache-Control 'public, max-age=3600, must-revalidate' always;\n"
    "            add_header Content-Type 'text/html; charset=utf-8' always;\n"
    "        }\n"
)

NEW_BLOCK = (
    "\n"
    "        # P1 font/sw/sitemap cache policy: 字体长缓存；SW 与 sitemap 不缓存\n"
    "        location ~ ^/coldsmoke/fonts/.*\\.(css|woff2)$ {\n"
    "            add_header Cache-Control 'public, max-age=31536000, immutable' always;\n"
    "        }\n"
    "        location ~ ^/coldsmoke/sw\\.js$ {\n"
    "            add_header Cache-Control 'no-cache, must-revalidate' always;\n"
    "            add_header Content-Type 'application/javascript; charset=utf-8' always;\n"
    "        }\n"
    "        location ~ ^/coldsmoke/sitemap\\.xml$ {\n"
    "            add_header Cache-Control 'no-store' always;\n"
    "            add_header Content-Type 'text/xml; charset=utf-8' always;\n"
    "        }\n"
)

OG_MARK = "# P1 og-image cache"
OG_BLOCK = (
    "\n"
    "        # P1 og-image cache: 分享图内容固定，长缓存\n"
    "        location ~ ^/coldsmoke/og-image\\.png$ {\n"
    "            add_header Cache-Control 'public, max-age=31536000, immutable' always;\n"
    "        }\n"
)

CHECK_PATHS = [
    ("字体 CSS", "/fonts/jost.css", "max-age=31536000"),
    ("字体切片", "/fonts/jost-0.woff2", "immutable"),
    ("SW", "/sw.js", "no-cache"),
    ("sitemap", "/sitemap.xml", "no-store"),
    ("og-image", "/og-image.png", "immutable"),
]


def connect():
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, 22, USER, key_filename=KEY, timeout=20)
    return c


def ssh(c, cmd, timeout=120):
    i, o, e = c.exec_command(cmd, timeout=timeout)
    return o.read().decode("utf-8", "replace"), e.read().decode("utf-8", "replace")


def header(url, name):
    req = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.headers.get(name)
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get(name)


def remote_header(c, path, name):
    out, _ = ssh(c, "curl -sI http://127.0.0.1:8081/coldsmoke%s" % path)
    status = next((ln.split()[1] for ln in out.splitlines() if ln.startswith("HTTP/")), "?")
    val = next((ln.split(":", 1)[1].strip() for ln in out.splitlines()
                if ln.lower().startswith(name.lower() + ":")), None)
    return status, val


def main():
    c = connect()
    sftp = c.open_sftp()

    with sftp.open(CONF, "r") as f:
        conf = f.read().decode("utf-8")

    if MARK in conf:
        print("[skip] P1 缓存规则已存在，未重复写入")
    else:
        if ANCHOR not in conf:
            raise SystemExit("未找到 P0-5 游戏规则锚点，配置结构已变化，中止")
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = "%s.bak-fontcache-%s" % (CONF, stamp)
        with sftp.open(backup, "w") as f:
            f.write(conf.encode("utf-8"))
        print("[backup] %s" % backup)

        new_conf = conf.replace(ANCHOR, ANCHOR + NEW_BLOCK, 1)
        with sftp.open(CONF, "w") as f:
            f.write(new_conf.encode("utf-8"))

        out, err = ssh(c, "nginx -t 2>&1")
        test = out + err
        if "test is successful" not in test:
            print("[rollback] nginx -t 失败：%s" % test)
            sftp.put(backup, CONF)
            c.close()
            raise SystemExit(1)
        print("[nginx] 校验通过")
        ssh(c, "nginx -s reload")
        print("[nginx] 已 reload")

    # og-image 长缓存（幂等第二块）
    with sftp.open(CONF, "r") as f:
        conf = f.read().decode("utf-8")
    if OG_MARK not in conf:
        sitemap_anchor = (
            "        location ~ ^/coldsmoke/sitemap\\.xml$ {\n"
            "            add_header Cache-Control 'no-store' always;\n"
            "            add_header Content-Type 'text/xml; charset=utf-8' always;\n"
            "        }\n"
        )
        if sitemap_anchor not in conf:
            raise SystemExit("未找到 sitemap 规则锚点，配置结构已变化，中止")
        backup_bytes = conf.encode("utf-8")
        new_conf = conf.replace(sitemap_anchor, sitemap_anchor + OG_BLOCK, 1)
        with sftp.open(CONF, "w") as f:
            f.write(new_conf.encode("utf-8"))
        out, err = ssh(c, "nginx -t 2>&1")
        if "test is successful" not in (out + err):
            print("[rollback] og-image 规则 nginx -t 失败：%s" % (out + err))
            sftp.open(CONF, "w").write(backup_bytes)
            c.close()
            raise SystemExit(1)
        ssh(c, "nginx -s reload")
        print("[nginx] og-image 规则已 reload")

    for label, path, expect in CHECK_PATHS:
        st, cc = remote_header(c, path, "Cache-Control")
        ok = st == "200" and cc and expect in cc
        print("  %s [loop] HTTP %s Cache-Control=%s %s" % (label, st, cc, "PASS" if ok else "FAIL"))
        st, cc = header(SITE_URL + path, "Cache-Control")
        ok = st == 200 and cc and expect in cc
        print("  %s [pub ] HTTP %s Cache-Control=%s %s" % (label, st, cc, "PASS" if ok else "FAIL"))

    snap = ROOT / "docs" / "server-archive" / datetime.date.today().isoformat()
    snap.mkdir(parents=True, exist_ok=True)
    with sftp.open(CONF, "r") as f:
        (snap / "yuzhou-coldsmoke-cache.conf").write_bytes(f.read())
    print("[snapshot] %s" % (snap / "yuzhou-coldsmoke-cache.conf"))

    sftp.close()
    c.close()
    print("DONE")


if __name__ == "__main__":
    main()

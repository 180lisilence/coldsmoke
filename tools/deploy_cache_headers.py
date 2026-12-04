# -*- coding: utf-8 -*-
"""P0-5：为 /coldsmoke/ 静态站点配置缓存响应头（幂等）。

策略（对齐 docs/web-pivot-roadmap.md 第六节）：
- 落地页 / 隐私页 / 选择页 HTML、releases.json：no-store；
- 两版游戏 HTML：文件名暂未带内容哈希，中期缓存 + must-revalidate；
  P1 加版本指纹后再改长缓存。

流程：备份原配置 -> 插入规则块（已有标记则跳过）-> nginx -t 通过后 reload；
校验失败自动回滚备份。复核本地与公网响应头，并留存配置快照。
"""
import datetime
import os
import re
import urllib.request
import urllib.error
from pathlib import Path

import paramiko

HOST = os.environ.get("COLD_SSH_HOST", "59.110.105.227")
USER = os.environ.get("COLD_SSH_USER", "root")
KEY = os.environ.get("MARKET_KEY", os.environ.get("COLD_SSH_KEY", r"C:\Users\Administrator\.ssh\yun.pem"))
CONF = "/etc/nginx/conf.d/yuzhou.conf"
SITE_URL = "http://59.110.105.227:8081/coldsmoke"
MARK = "# P0-5 cache policy"

ROOT = Path(__file__).resolve().parent.parent

# 既有 APK 块作为锚点；新规则插在它之后，保持 version.json / apk 块原样。
APK_ANCHOR = (
    "        location ~ /coldsmoke/.*\\.apk$ {\n"
    "            add_header Cache-Control 'public, max-age=2592000, immutable';\n"
    "            add_header Content-Type 'application/vnd.android.package-archive';\n"
    "            add_header Accept-Ranges bytes;\n"
    "        }\n"
)

NEW_BLOCK = (
    "\n"
    "        # P0-5 cache policy: 页面与清单不缓存\n"
    "        location ~ ^/coldsmoke/(official/(index|privacy)|play/index)\\.html$ {\n"
    "            add_header Cache-Control 'no-store' always;\n"
    "            add_header Content-Type 'text/html; charset=utf-8' always;\n"
    "        }\n"
    "        location ~ ^/coldsmoke/releases\\.json$ {\n"
    "            add_header Cache-Control 'no-store' always;\n"
    "            add_header Content-Type 'application/json; charset=utf-8' always;\n"
    "        }\n"
    "        # 游戏单文件：文件名未带内容哈希，中期缓存 + 回源校验；P1 加指纹后改长缓存\n"
    "        location ~ ^/coldsmoke/play/(first|second)\\.html$ {\n"
    "            add_header Cache-Control 'public, max-age=3600, must-revalidate' always;\n"
    "            add_header Content-Type 'text/html; charset=utf-8' always;\n"
    "        }\n"
)

CHECK_PATHS = [
    ("落地页", "/official/index.html", "no-store"),
    ("隐私页", "/official/privacy.html", "no-store"),
    ("选择页", "/play/index.html", "no-store"),
    ("更新记录", "/releases.json", "no-store"),
    ("版本一", "/play/first.html", "max-age=3600"),
    ("版本二", "/play/second.html", "max-age=3600"),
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
        print("[skip] 缓存规则已存在，未重复写入")
    else:
        if APK_ANCHOR not in conf:
            raise SystemExit("未找到 APK 锚点块，配置结构已变化，中止")
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = "%s.bak-cache-%s" % (CONF, stamp)
        with sftp.open(backup, "w") as f:
            f.write(conf.encode("utf-8"))
        print("[backup] %s" % backup)

        new_conf = conf.replace(APK_ANCHOR, APK_ANCHOR + NEW_BLOCK, 1)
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

    # 复核：服务器回环（SSH curl）+ 公网各打一遍响应头
    for label, path, expect in CHECK_PATHS:
        st, cc = remote_header(c, path, "Cache-Control")
        ok = st == "200" and cc and expect in cc
        print("  %s [loop] HTTP %s Cache-Control=%s %s" % (label, st, cc, "PASS" if ok else "FAIL"))
        st, cc = header(SITE_URL + path, "Cache-Control")
        ok = st == 200 and cc and expect in cc
        print("  %s [pub ] HTTP %s Cache-Control=%s %s" % (label, st, cc, "PASS" if ok else "FAIL"))

    # 留存配置快照（不入库，gitignore 已排除 server-archive）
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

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

from _config import HOST, SSH_PORT, SSH_USER, SSH_KEY, SITE_DIR, SITE_URL, SITE_PORT
CONF = "/etc/nginx/conf.d/yuzhou.conf"
MARK = "# P0-5 cache policy"
SEC_MARK = "# sec-headers policy"

ROOT = Path(__file__).resolve().parent.parent

# 既有 APK 块作为锚点；新规则插在它之后，保持 version.json / apk 块原样。
APK_ANCHOR = (
    "        location ~ /coldsmoke/.*\\.apk$ {\n"
    "            add_header Cache-Control 'public, max-age=2592000, immutable';\n"
    "            add_header Content-Type 'application/vnd.android.package-archive';\n"
    "            add_header Accept-Ranges bytes;\n"
    "        }\n"
)

# 安全响应头基例行（外层块 8 空格缩进；正则子块需 12 空格缩进显式继承，
# 因为 nginx 子块一旦写了 add_header 就不继承父级，故两处都要挂）。
SEC_LINES = [
    "add_header X-Frame-Options 'DENY' always;",
    "add_header X-Content-Type-Options 'nosniff' always;",
    "add_header Referrer-Policy 'no-referrer' always;",
    'add_header Content-Security-Policy "default-src \'self\'; '
    "script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; font-src 'self'; connect-src 'self' https://api.github.com; "
    "frame-src 'none'; base-uri 'none'; object-src 'none'\" always;",
    'add_header Permissions-Policy "camera=(), microphone=(), geolocation=()" always;',
]


def sec_block(indent):
    return "\n".join("%s%s" % (indent, ln) for ln in SEC_LINES) + "\n"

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
    c.connect(HOST, SSH_PORT, SSH_USER, key_filename=SSH_KEY, timeout=20)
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


def apply_sec_headers(text):
    """在 /coldsmoke/ 外层块与每个正则子块上补安全头，返回新配置文本。"""
    m = re.search(r"location /coldsmoke/ \{", text)
    if not m:
        raise SystemExit("未找到外层 coldsmoke 块，中止")
    depth, i, end = 0, m.end() - 1, None
    while i < len(text):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                end = i
                break
        i += 1
    if end is None:
        raise SystemExit("coldsmoke 块括号未配平，中止")

    head, block, tail = text[:m.start()], text[m.start():end + 1], text[end + 1:]
    lines = block.splitlines(keepends=True)
    # 外层首行后挂 8 空格安全头
    lines[1:1] = [sec_block("        ")]

    out, idx = [], 0
    while idx < len(lines):
        line = lines[idx]
        if re.search(r"location\s+~", line) and "coldsmoke" in line:
            depth, sub, j = 0, [], idx
            while j < len(lines):
                sub.append(lines[j])
                depth += lines[j].count("{") - lines[j].count("}")
                j += 1
                if depth <= 0:
                    break
            if "X-Frame-Options" not in "".join(sub):
                sub.insert(1, sec_block("            "))
            out.extend(sub)
            idx = j
        else:
            out.append(line)
            idx += 1
    return head + "".join(out) + tail


def remote_header(c, path, name):
    out, _ = ssh(c, "curl -sI http://127.0.0.1:%s/coldsmoke%s" % (SITE_PORT, path))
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

    # 安全响应头（幂等：外层块首行后挂 8 空格安全头；每个正则子块显式继承 12 空格安全头。
    # nginx 子块一旦写 add_header 即不继承父级，故两处都要落，避免缓存/安全头互相覆盖）。
    if "X-Frame-Options" in conf:
        print("[skip] 安全响应头规则已存在")
    else:
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = "%s.bak-sec-%s" % (CONF, stamp)
        with sftp.open(backup, "w") as f:
            f.write(conf.encode("utf-8"))
        print("[backup] %s" % backup)

        new_conf = apply_sec_headers(conf)
        with sftp.open(CONF, "w") as f:
            f.write(new_conf.encode("utf-8"))

        out, err = ssh(c, "nginx -t 2>&1")
        test = out + err
        if "test is successful" not in test:
            print("[rollback] nginx -t 失败：%s" % test)
            sftp.put(backup, CONF)
            c.close()
            raise SystemExit(1)
        print("[nginx] 安全头校验通过")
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

    # 安全响应头复核（公网）
    SEC_HEADERS = ["X-Frame-Options", "X-Content-Type-Options", "Referrer-Policy",
                   "Content-Security-Policy", "Permissions-Policy"]
    for name in SEC_HEADERS:
        st, val = header(SITE_URL + "/official/", name)
        print("  安全头 %-26s HTTP %s = %s %s" % (name, st, val, "PASS" if st == 200 and val else "FAIL"))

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

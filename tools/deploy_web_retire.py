# -*- coding: utf-8 -*-
"""网页渠道部署 + 站点 APK 退役（2026-12-05）。

1. 备份站点 version.json / versions.json 与文件清单到 coldsmoke/backup/；
2. 上传新的网页口径落地页与隐私页到 official/；
3. 删除站点目录内全部 ColdSmoke-*.apk 与 APK 更新清单 version.json/versions.json；
   releases.json（更新记录数据源）保留；
4. HTTP 复核页面与清单可达性，旧 APK / version.json 应 404。

历史版本 size/sha256 已登记在 tools/seed_versions.json 与本地归档快照；
GitHub Releases 附件作为归档保留，本脚本不删除远端 Release。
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
SITE_URL = "http://59.110.105.227:8081/coldsmoke"

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "website"
SNAP = ROOT / "docs" / "server-archive" / datetime.date.today().isoformat()


def ssh(c, cmd, timeout=120):
    i, o, e = c.exec_command(cmd, timeout=timeout)
    return o.read().decode("utf-8", "replace"), e.read().decode("utf-8", "replace")


def http(url, method="GET"):
    req = urllib.request.Request(url, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, r.headers.get("Content-Type")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type")
    except Exception as e:
        return None, str(e)


def main():
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, 22, USER, key_filename=KEY, timeout=20)
    sftp = c.open_sftp()

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = "%s/backup/retire-%s" % (SITE_DIR, stamp)
    ssh(c, "mkdir -p %s" % backup)

    # 备份清单与目录清单（不复制 APK 二进制；哈希见 seed_versions.json）
    for f in ("version.json", "versions.json"):
        ssh(c, "cp -a %s/%s %s/ 2>/dev/null || true" % (SITE_DIR, f, backup))
    listing, _ = ssh(c, "ls -1 %s" % SITE_DIR)
    with open(os.path.join(os.environ.get("TEMP", "/tmp"), "cs-site-before.txt"), "w", encoding="utf-8") as f:
        f.write(listing)
    print("[backup] %s" % backup)

    # 上传网页页
    ssh(c, "mkdir -p %s/official" % SITE_DIR)
    sftp.put(str(WEB / "index.html"), "%s/official/index.html" % SITE_DIR)
    sftp.put(str(WEB / "privacy.html"), "%s/official/privacy.html" % SITE_DIR)
    print("[web] official/index.html + privacy.html uploaded")

    # 退役 APK 与 APK 清单
    removed, _ = ssh(c, "ls -1 %s/ColdSmoke-*.apk 2>/dev/null || true" % SITE_DIR)
    for name in removed.splitlines():
        name = name.strip()
        if name:
            ssh(c, "rm -f %s/%s" % (SITE_DIR, name))
            print("[retire] removed %s" % name)
    for f in ("version.json", "versions.json"):
        ssh(c, "rm -f %s/%s" % (SITE_DIR, f))
        print("[retire] removed %s" % f)

    # 复核
    after, _ = ssh(c, "ls -1 %s" % SITE_DIR)
    print("[site after]\n" + after.strip())

    checks = [
        ("落地页", SITE_URL + "/official/index.html", 200),
        ("隐私页", SITE_URL + "/official/privacy.html", 200),
        ("更新记录", SITE_URL + "/releases.json", 200),
        ("version.json 应 404", SITE_URL + "/version.json", 404),
        ("旧 APK 应 404", SITE_URL + "/ColdSmoke-1.3.1.apk", 404),
    ]
    for label, url, expect in checks:
        st, ct = http(url)
        print("  %s: HTTP %s (expect %s) %s" % (label, st, expect, ct or ""))

    # 本地快照：退役后清单
    SNAP.mkdir(parents=True, exist_ok=True)
    with open(SNAP / "site-listing-after-retire.txt", "w", encoding="utf-8") as f:
        f.write(after)

    sftp.close()
    c.close()
    print("DONE")


if __name__ == "__main__":
    main()

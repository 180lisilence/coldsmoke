# -*- coding: utf-8 -*-
"""一次性迁移：市场编号 6（雪迹 Cold Smoke）从 APK 条目转为纯网页友链。

背景：产品方向转为网站优先，APK 渠道不再保留。扫描器 scan_web_links 收录
inbox 下只有 side json、无主包文件、platform=web 且带 http 直链的条目。

本脚本在 ECS 上执行：
  1. 备份 apps.json / mirror.json / manifest.json 与 #6 inbox 文件清单；
  2. 删除 inbox 内 #6 全部 APK/HAP/旧 side json；
  3. 注册表 apps.json 更新 #6 元信息（category/summary/tags 等）；
  4. 从 mirror.json 移除 #6 旧 APK 镜像条目，防止扫描时补位复活；
  5. 写入新的网页友链 side json（platform=web, direct=落地页）；
  6. 触发 scan.py 重新生成 manifest，并核对 #6 条目为 web 平台。

幂等：重复执行会覆盖新 side json，旧 APK 已删则跳过。
"""
import datetime
import json
import os
import shutil
import sys
import urllib.request
from pathlib import Path

import paramiko

HOST = os.environ.get("COLD_SSH_HOST", "59.110.105.227")
USER = "root"
KEY = os.environ.get("MARKET_KEY", os.environ.get("COLD_SSH_KEY", r"C:\Users\Administrator\.ssh\yun.pem"))
BASE = "/www/wwwroot/updater"
INBOX = BASE + "/inbox"
CONF = BASE + "/apps.json"
MIRROR = BASE + "/mirror.json"
MANIFEST = BASE + "/manifest.json"

PKG = "com.snowychunk.coldsmoke"
NO = 6
DIRECT = "https://lizyi.asia/coldsmoke/official/"
SIDE_NAME = "%d_%s_1_1.0.0.json" % (NO, PKG)

META = {
    "no": NO,
    "name": "雪迹 Cold Smoke",
    "category": "游戏",
    "developer": "SnowChunk",
    "summary": "WebGL 雪山滑行小游戏网页落地页：双版本介绍、更新记录与历史校验值；游戏本体部署后可在浏览器直接游玩。",
    "tags": ["游戏", "WebGL", "滑行"],
}

SIDE = {
    "name": META["name"],
    "packageName": PKG,
    "platform": "web",
    "direct": DIRECT,
    "summary": META["summary"],
    "category": META["category"],
    "developer": META["developer"],
    "tags": META["tags"],
    "notes": "网页版直达落地页。画面与声音由代码实时生成，不注册账号、不接广告与统计；本地成绩保存在当前浏览器。",
    "force": False,
}

ROOT = Path(__file__).resolve().parent.parent
SNAP = ROOT / "docs" / "server-archive" / datetime.date.today().isoformat()


def ssh(c, cmd, timeout=120):
    i, o, e = c.exec_command(cmd, timeout=timeout)
    return o.read().decode("utf-8", "replace"), e.read().decode("utf-8", "replace")


def load_remote(sftp, path, default):
    try:
        with sftp.open(path, "r") as f:
            return json.loads(f.read().decode("utf-8"))
    except IOError:
        return default


def save_remote(sftp, path, data):
    tmp = path + ".tmp"
    with sftp.open(tmp, "w") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"))
    try:
        sftp.remove(path)
    except IOError:
        pass
    sftp.rename(tmp, path)


def main():
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, 22, USER, key_filename=KEY, timeout=20)
    sftp = c.open_sftp()

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = "%s/backup/weblink-%s" % (BASE, stamp)
    ssh(c, "mkdir -p %s" % backup)

    # 1. 备份
    for p in (CONF, MIRROR, MANIFEST):
        ssh(c, "cp -a %s %s/" % (p, backup))
    listing, _ = ssh(c, "ls -1 %s | grep '^%d_' || true" % (INBOX, NO))
    with open(os.path.join(os.environ.get("TEMP", "/tmp"), "cs-inbox-before.txt"), "w", encoding="utf-8") as f:
        f.write(listing)
    print("[backup] %s" % backup)
    print("[backup] #6 inbox before:\n" + listing.strip())

    # 2. 删除 inbox 内 #6 全部旧文件
    old, _ = ssh(c, "ls -1 %s | grep '^%d_%s_' || true" % (INBOX, NO, PKG))
    for name in old.splitlines():
        name = name.strip()
        if not name:
            continue
        ssh(c, "rm -f %s/%s" % (INBOX, name))
        print("[inbox] removed %s" % name)

    # 3. 注册表 apps.json
    conf = load_remote(sftp, CONF, {})
    conf[PKG] = dict(META)
    save_remote(sftp, CONF, conf)
    print("[apps.json] updated %s -> %s" % (PKG, META["name"]))

    # 4. mirror.json 移除 #6，避免旧 APK 镜像补位
    mirror = load_remote(sftp, MIRROR, {"apps": {}})
    apps = mirror.get("apps")
    if isinstance(apps, dict) and PKG in apps:
        apps.pop(PKG)
        save_remote(sftp, MIRROR, mirror)
        print("[mirror.json] removed %s" % PKG)
    else:
        print("[mirror.json] %s absent, skip" % PKG)

    # 5. 写入网页友链 side json
    with sftp.open("%s/%s" % (INBOX, SIDE_NAME), "w") as f:
        f.write(json.dumps(SIDE, ensure_ascii=False, indent=2).encode("utf-8"))
    print("[inbox] wrote %s" % SIDE_NAME)

    # 6. 触发扫描
    out, err = ssh(c, "cd %s && python3 scan.py 2>&1 | tail -20" % BASE, 180)
    print("[scan]\n" + out.strip())
    if err.strip():
        print("[scan stderr] " + err.strip()[-300:])

    # 7. 核对 manifest #6
    man = load_remote(sftp, MANIFEST, {"apps": []})
    entry = next((a for a in man.get("apps", []) if a.get("packageName") == PKG), None)
    if not entry:
        sftp.close()
        c.close()
        sys.exit("manifest 中未找到 %s" % PKG)

    print("[manifest entry]")
    print(json.dumps(entry, ensure_ascii=False, indent=2))
    checks = {
        "platform=web": entry.get("platform") == "web",
        "direct 一致": entry.get("direct") == DIRECT,
        "url 一致": entry.get("url") == DIRECT,
        "size=0": entry.get("size") == 0,
        "sha256 为空": entry.get("sha256") == "",
        "no=6": entry.get("no") == NO,
    }
    for k, ok in checks.items():
        print("  %s : %s" % (k, "PASS" if ok else "FAIL"))
    if not all(checks.values()):
        sftp.close()
        c.close()
        sys.exit("核对未通过，见上")

    # 8. 直链可达性
    try:
        req = urllib.request.Request(DIRECT, method="HEAD")
        with urllib.request.urlopen(req, timeout=15) as r:
            print("[direct] HTTP %s %s" % (r.status, r.headers.get("Content-Type")))
    except Exception as e:
        print("[direct] 可达性检查失败: %s" % e)

    # 本地快照归档
    SNAP.mkdir(parents=True, exist_ok=True)
    with open(SNAP / "apps.json", "w", encoding="utf-8") as f:
        json.dump(conf, f, ensure_ascii=False, indent=2)
    with open(SNAP / "mirror.json", "w", encoding="utf-8") as f:
        json.dump(mirror, f, ensure_ascii=False, indent=2)
    with open(SNAP / "manifest-coldsmoke.json", "w", encoding="utf-8") as f:
        json.dump(entry, f, ensure_ascii=False, indent=2)
    after, _ = ssh(c, "ls -1 %s | grep '^%d_' || true" % (INBOX, NO))
    with open(SNAP / "inbox-listing.txt", "w", encoding="utf-8") as f:
        f.write(after)
    print("[snapshot] %s" % SNAP)

    sftp.close()
    c.close()
    print("DONE")


if __name__ == "__main__":
    main()

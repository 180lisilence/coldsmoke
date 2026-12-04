# -*- coding: utf-8 -*-
"""雪迹 Cold Smoke 一条命令发版脚本。

⚠️ 2026-12-05 起 APK 渠道已停用，本脚本的 build/site/inbox/release/verify
   APK 步骤仅作历史归档，不再为新网页版本执行。网页版更新走静态站点目录，
   编号 6 在自建市场登记为网页友链（见 docs/web-pivot-roadmap.md）。

用法（历史归档用途）：
    python release.py <版本名> <版本码> <更新说明> [--dry-run] [--only 步骤,...] [--no-push]

步骤顺序固定：bump → build → site → inbox → web → repo → release → records → verify。
中断后不要整条重跑：先用 --only verify 只读核对哪几步已生效，再用 --only 补跑剩余步骤。

版本号唯一来源：android-app/app/build.gradle 的 versionCode / versionName，
脚本只改这两处；代码、页面、其它脚本里不写第二处版本号。
"""
import argparse
import datetime
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import urllib.error
from pathlib import Path

# ---------------- 固定配置 ----------------
APP_NAME = "ColdSmoke"
APP_DISPLAY_NAME = "雪迹 Cold Smoke"
PKG = "com.snowychunk.coldsmoke"
APP_NO = 6
REPO = "180lisilence/coldsmoke"
HOST = os.environ.get("COLD_SSH_HOST", "59.110.105.227")
# 域名 HTTPS 为对外入口；核验与投递以 ECS 8081 静态目录为准（博客机副本不在本工程管控范围）。
DOMAIN_URL = "https://lizyi.asia/coldsmoke"
SITE_URL = "http://59.110.105.227:8081/coldsmoke"
SSH_USER = "root"
SSH_KEY = os.environ.get("MARKET_KEY", os.environ.get("COLD_SSH_KEY", r"C:\Users\Administrator\.ssh\yun.pem"))
SITE_DIR = "/www/wwwroot/coldsmoke"
INBOX_DIR = "/www/wwwroot/updater/inbox"
TOKEN_ENV = r"E:\workaddress\github-token.env"

ROOT = Path(__file__).resolve().parent.parent
ANDROID_DIR = ROOT / "android-app"
APP_GRADLE = ANDROID_DIR / "app" / "build.gradle"
DIST_DIR = ROOT / "dist"
WEBSITE_DIR = ROOT / "website"
GEN_RELEASES = ROOT / "tools" / "gen_releases.py"
SEED_VERSIONS = ROOT / "tools" / "seed_versions.json"
VERSIONS_PATH = SITE_DIR + "/versions.json"

REPORT = []


def log(msg):
    print(msg, flush=True)


def record(step, status, detail=""):
    REPORT.append({"step": step, "status": status, "detail": detail})
    log("[%s] %s %s" % (step, status, detail))


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_dist_apk(ver_name):
    """补跑（未走 build）时从 dist 目录找回本版本产物；找不到返回 None。"""
    if not DIST_DIR.is_dir():
        return None
    apks = sorted(DIST_DIR.glob("*.apk"), key=lambda p: p.stat().st_mtime, reverse=True)
    by_name = [p for p in apks if p.name == "%s-%s.apk" % (APP_NAME, ver_name)]
    return (by_name or apks or [None])[0]


def load_token():
    vals = {}
    for line in open(TOKEN_ENV, encoding="utf-8"):
        if "=" in line:
            k, v = line.strip().split("=", 1)
            vals[k] = v
    if not vals.get("GITHUB_TOKEN"):
        sys.exit("未在 %s 读到 GITHUB_TOKEN" % TOKEN_ENV)
    return vals["GITHUB_TOKEN"]


# ---------------- 步骤 1：写版本号 ----------------
def step_bump(ver_name, ver_code):
    text = APP_GRADLE.read_text(encoding="utf-8")
    m_code = re.search(r"versionCode\s+(\d+)", text)
    m_name = re.search(r'versionName\s+"([^"]*)"', text)
    old_code = int(m_code.group(1)) if m_code else 0
    old_name = m_name.group(1) if m_name else ""
    if ver_code < old_code:
        sys.exit("versionCode 只增不减：当前 %d，传入 %d" % (old_code, ver_code))
    if ver_code == old_code and ver_name == old_name:
        record("bump", "SKIP", "版本号已是 code=%d name=%s" % (ver_code, ver_name))
        return
    text = re.sub(r"versionCode\s+\d+", "versionCode %d" % ver_code, text)
    text = re.sub(r'versionName\s+"[^"]*"', 'versionName "%s"' % ver_name, text)
    APP_GRADLE.write_text(text, encoding="utf-8")
    record("bump", "PASS", "build.gradle -> code=%d name=%s" % (ver_code, ver_name))


# ---------------- 步骤 2：构建 ----------------
def step_build(ver_name, ver_code):
    DIST_DIR.mkdir(exist_ok=True)
    log("gradle assembleRelease ...")
    gradle_exe = shutil.which("gradle") or "gradle"
    if os.name == "nt":
        cmd = " ".join([gradle_exe, ":app:assembleRelease", "--console=plain", "--no-daemon"])
        p = subprocess.run(cmd, cwd=str(ANDROID_DIR), capture_output=True,
                            text=True, timeout=300, shell=True)
    else:
        p = subprocess.run(
            [gradle_exe, ":app:assembleRelease", "--console=plain", "--no-daemon"],
            cwd=str(ANDROID_DIR), capture_output=True, text=True, timeout=300)
    if p.returncode != 0:
        log(p.stdout[-2000:])
        log(p.stderr[-1000:])
        sys.exit("构建失败，停止后续步骤")
    src = ANDROID_DIR / "app" / "build" / "outputs" / "apk" / "release" / "app-release.apk"
    if not src.is_file():
        sys.exit("未找到构建产物 %s" % src)
    dst = DIST_DIR / ("%s-%s.apk" % (APP_NAME, ver_name))
    shutil.copy2(src, dst)
    size = dst.stat().st_size
    sha = sha256_of(dst)
    record("build", "PASS", "%s (%d B, sha256=%s…)" % (dst.name, size, sha[:12]))
    return dst, size, sha


# ---------------- SSH 辅助 ----------------
def ssh_connect():
    import paramiko
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, 22, SSH_USER, key_filename=SSH_KEY, timeout=20)
    return c


def ssh_run(c, cmd, timeout=120):
    i, o, e = c.exec_command(cmd, timeout=timeout)
    return o.read().decode("utf-8", "replace"), e.read().decode("utf-8", "replace")


# ---------------- 步骤 3：站点 version.json + 安装包 ----------------
def step_site(c, apk, ver_name, ver_code, note, size, sha):
    apk_name = apk.name
    version = {
        "versionCode": ver_code,
        "versionName": ver_name,
        "apk": apk_name,
        "note": note,
        "size": size,
        "sha256": sha,
        "rollout": 100,
    }
    sftp = c.open_sftp()
    ssh_run(c, "mkdir -p %s" % SITE_DIR)
    sftp.put(str(apk), "%s/%s" % (SITE_DIR, apk_name))
    with sftp.open("%s/version.json" % SITE_DIR, "w") as f:
        f.write(json.dumps(version, ensure_ascii=False).encode("utf-8"))

    # 历史版本校验值归档：versions.json 按 versionCode 去重累积，远端缺失时先用种子兜底。
    try:
        with sftp.open(VERSIONS_PATH, "r") as rf:
            vdata = json.loads(rf.read().decode("utf-8"))
    except IOError:
        vdata = json.loads(SEED_VERSIONS.read_text(encoding="utf-8")) if SEED_VERSIONS.is_file() else {"items": []}
    items = [x for x in vdata.get("items", []) if int(x.get("versionCode", 0)) != ver_code]
    items.append({
        "versionName": ver_name,
        "versionCode": ver_code,
        "apk": apk_name,
        "size": size,
        "sha256": sha,
        "date": datetime.date.today().isoformat(),
        "signature": "release",
    })
    items.sort(key=lambda x: int(x.get("versionCode", 0)), reverse=True)
    with sftp.open(VERSIONS_PATH, "w") as vf:
        vf.write(json.dumps({"items": items}, ensure_ascii=False, indent=1).encode("utf-8"))

    sftp.close()
    record("site", "PASS", "%s + version.json + versions.json(%d)" % (apk_name, len(items)))
    return version


# ---------------- 步骤 4：投递更新器市场 inbox ----------------
def step_inbox(c, apk, ver_name, ver_code, note):
    if apk is None:
        sys.exit("inbox 步骤缺少安装包产物：请先跑 build，或在 dist 目录放置 %s-%s.apk" % (APP_NAME, ver_name))
    base = "%d_%s_%d_%s" % (APP_NO, PKG, ver_code, ver_name)
    remote_apk = "%s/%s.apk" % (INBOX_DIR, base)
    remote_json = "%s/%s.json" % (INBOX_DIR, base)
    sftp = c.open_sftp()

    # 幂等登记市场注册表（应用名与编号），扫描器从 apps.json 取展示名
    reg_path = "/www/wwwroot/updater/apps.json"
    try:
        with sftp.open(reg_path, "r") as rf:
            reg = json.loads(rf.read().decode("utf-8"))
    except IOError:
        reg = {}
    reg[PKG] = {"no": APP_NO, "name": APP_DISPLAY_NAME}
    with sftp.open(reg_path, "w") as wf:
        wf.write(json.dumps(reg, ensure_ascii=False, indent=2).encode("utf-8"))

    try:
        sftp.stat(remote_apk)
        record("inbox", "SKIP", "同名包已存在，未覆盖：%s.apk" % base)
        sftp.close()
        return
    except IOError:
        pass
    ssh_run(c, "mkdir -p %s" % INBOX_DIR)
    sftp.put(str(apk), remote_apk)
    side = {"notes": note, "force": False}
    with sftp.open(remote_json, "w") as f:
        f.write(json.dumps(side, ensure_ascii=False).encode("utf-8"))
    sftp.close()
    out, err = ssh_run(c, "cd /www/wwwroot/updater && python3 scan.py 2>&1 | tail -3", 120)
    record("inbox", "PASS", "%s.apk + .json，扫描已触发" % base)
    if out.strip():
        log(out.strip())


# ---------------- 步骤 5：官网下载/更新记录页 ----------------
def step_web(c):
    page = WEBSITE_DIR / "index.html"
    if not page.is_file():
        record("web", "FAIL", "缺少 website/index.html")
        return
    sftp = c.open_sftp()
    ssh_run(c, "mkdir -p %s/official" % SITE_DIR)
    sftp.put(str(page), "%s/official/index.html" % SITE_DIR)
    priv = WEBSITE_DIR / "privacy.html"
    if priv.is_file():
        sftp.put(str(priv), "%s/official/privacy.html" % SITE_DIR)
    sftp.close()
    record("web", "PASS", "official/index.html" + (" + privacy.html" if priv.is_file() else ""))


# ---------------- 步骤 6：本地提交并推送远端 ----------------
def git(*args, check=True):
    p = subprocess.run(["git"] + list(args), cwd=str(ROOT),
                        capture_output=True, text=True)
    if check and p.returncode != 0:
        sys.exit("git %s 失败：%s" % (" ".join(args), p.stderr[-500:]))
    return p.stdout.strip()


def step_repo(token, ver_name, no_push):
    # 本地仓库初始化
    if not (ROOT / ".git").is_dir():
        git("init", "-b", "main")
        git("config", "user.name", "coldsmoke")
        git("config", "user.email", "coldsmoke@local")
    git("add", "-A")
    # 没有改动时 commit 会失败，忽略
    subprocess.run(["git", "commit", "-m", "release %s" % ver_name],
                   cwd=str(ROOT), capture_output=True, text=True)
    head = git("rev-parse", "HEAD")
    if no_push:
        record("repo", "SKIP", "--no-push，本地 HEAD=%s" % head[:8])
        return head
    push_url = "https://x-access-token:%s@github.com/%s.git" % (token, REPO)
    p = subprocess.run(["git", "push", push_url, "main"], cwd=str(ROOT),
                        capture_output=True, text=True, timeout=180)
    if p.returncode != 0:
        sys.exit("推送失败：%s" % p.stderr[-500:])
    record("repo", "PASS", "已推送 main @ %s" % head[:8])
    return head


# ---------------- GitHub API ----------------
def gh(method, path, data=None, token=None):
    url = path if path.startswith("http") else "https://api.github.com" + path
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "coldsmoke-release")
    if token:
        req.add_header("Authorization", "token " + token)
    if body:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "{}")


def ensure_repo(token):
    st, _ = gh("GET", "/repos/%s" % REPO, token=token)
    if st == 200:
        return
    if st == 404:
        st, rs = gh("POST", "/user/repos", {
            "name": REPO.split("/")[1], "private": False,
            "description": "雪迹 Cold Smoke 雪山滑行小游戏安卓壳", "auto_init": False}, token)
        if st not in (200, 201):
            sys.exit("创建仓库失败 %s: %s" % (st, str(rs)[:200]))
        log("已创建远端仓库 %s" % REPO)
    else:
        sys.exit("查询仓库失败 %s" % st)


# ---------------- 步骤 7：建 tag / Release 并传附件 ----------------
def step_release(token, apk, ver_name, note):
    if apk is None:
        sys.exit("release 步骤缺少安装包产物：请先跑 build，或在 dist 目录放置 %s-%s.apk" % (APP_NAME, ver_name))
    st, main = gh("GET", "/repos/%s/commits/main" % REPO, token=token)
    sha = main.get("sha") if st == 200 else None
    tag = "v" + ver_name
    st, rel = gh("GET", "/repos/%s/releases/tags/%s" % (REPO, tag), token=token)
    if st == 200:
        rid = rel["id"]
        gh("PATCH", "/repos/%s/releases/%d" % (REPO, rid), {"body": note}, token)
        log("Release 已存在，已更新说明：%s" % tag)
    else:
        payload = {"tag_name": tag, "name": "雪迹 %s" % ver_name,
                   "body": note, "draft": False, "prerelease": False}
        if sha:
            payload["target_committish"] = sha
        st, rel = gh("POST", "/repos/%s/releases" % REPO, payload, token)
        if st not in (200, 201):
            sys.exit("创建 Release 失败 %s: %s" % (st, str(rel)[:200]))
        rid = rel["id"]
        log("Release 已创建：%s" % tag)

    name = apk.name
    up = "https://uploads.github.com/repos/%s/releases/%d/assets?name=%s" % (REPO, rid, name)
    out = subprocess.run(
        ["curl", "-sS", "-o", os.devnull, "-w", "%{http_code}", "-X", "POST",
         "-H", "Authorization: token " + token,
         "-H", "Content-Type: application/vnd.android.package-archive",
         "--data-binary", "@" + str(apk), up],
        capture_output=True, text=True, timeout=300)
    code = out.stdout.strip()
    if code not in ("201", "422"):
        sys.exit("附件上传失败 HTTP %s" % code)
    record("release", "PASS", "%s 附件 %s（HTTP %s）" % (tag, name, code))


# ---------------- 步骤 8：刷新更新记录数据 ----------------
def step_records(c):
    sftp = c.open_sftp()
    sftp.put(str(GEN_RELEASES), "/root/gen_releases_coldsmoke.py")
    sftp.close()
    out, err = ssh_run(c, "python3 /root/gen_releases_coldsmoke.py", 120)
    log(out.strip())
    if err.strip():
        log("records stderr: " + err.strip()[-300:])
    st, rels = gh("GET", "/repos/%s/releases?per_page=30" % REPO, token=TOKEN_CACHE)
    record("records", "PASS" if out.strip().startswith("WROTE") else "FAIL",
           "releases.json 已刷新")


TOKEN_CACHE = ""


# ---------------- 步骤 9：发布后逐项核对 ----------------
def http_head(url):
    req = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.headers.get("Content-Length"), r.headers.get("Content-Type")
    except urllib.error.HTTPError as e:
        return e.code, None, e.headers.get("Content-Type")


def http_get_json(url):
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.loads(r.read().decode())


def step_verify(c, apk, ver_name, ver_code, size, sha):
    base = SITE_URL
    apk_name = apk.name if apk is not None else None
    # 1 version.json 字段一致
    try:
        v = http_get_json(base + "/version.json")
        ok = (v["versionCode"] == ver_code and v["versionName"] == ver_name
              and v["sha256"] == sha and v["size"] == size)
        record("verify.version.json", "PASS" if ok else "FAIL",
               "code=%s name=%s size=%s" % (v["versionCode"], v["versionName"], v["size"]))
    except Exception as e:
        record("verify.version.json", "FAIL", str(e)[:160])

    # 2 安装包可达且大小一致（HEAD 不带 Content-Length 时用 Range 取 Content-Range 总长）
    try:
        if apk_name is None:
            raise Exception("缺少安装包产物，跳过 HEAD 核对")
        url = "%s/%s" % (base, apk_name)
        st, cl, ct = http_head(url)
        total = cl
        if st == 200 and not total:
            req = urllib.request.Request(url, headers={"Range": "bytes=0-0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                cr = r.headers.get("Content-Range") or ""
                if "/" in cr:
                    total = cr.rsplit("/", 1)[1]
        ok = st == 200 and str(size) == total
        record("verify.apk-head", "PASS" if ok else "FAIL",
               "HTTP %s size=%s 期望=%d" % (st, total, size))
    except Exception as e:
        record("verify.apk-head", "FAIL", str(e)[:160])

    # 3 官网页面 text/html
    try:
        st, cl, ct = http_head(base + "/official/index.html")
        ok = st == 200 and ct and "text/html" in ct
        record("verify.page-html", "PASS" if ok else "FAIL",
               "HTTP %s Content-Type=%s" % (st, ct))
    except Exception as e:
        record("verify.page-html", "FAIL", str(e)[:160])

    # 4 inbox 双文件存在
    base_in = "%d_%s_%d_%s" % (APP_NO, PKG, ver_code, ver_name)
    out, _ = ssh_run(c, "ls -1 %s/%s.apk %s/%s.json 2>&1" % (INBOX_DIR, base_in, INBOX_DIR, base_in))
    ok = ".apk" in out and ".json" in out
    record("verify.inbox", "PASS" if ok else "FAIL", out.strip().replace("\n", " "))

    # 5 Release tag 与附件
    st, rel = gh("GET", "/repos/%s/releases/tags/v%s" % (REPO, ver_name), token=TOKEN_CACHE)
    if st == 200:
        assets = [a["name"] for a in rel.get("assets", [])]
        ok = apk_name is not None and apk_name in assets
        record("verify.release", "PASS" if ok else "FAIL",
               "tag=v%s assets=%s" % (ver_name, ",".join(assets)))
    else:
        record("verify.release", "FAIL", "HTTP %s" % st)

    # 6 releases.json 首条为本版本
    try:
        rj = http_get_json(base + "/releases.json")
        first = (rj.get("items") or [{}])[0].get("tag", "")
        ok = first == ver_name and "archiveCount" in rj
        record("verify.records", "PASS" if ok else "FAIL",
               "首条=%s archiveCount=%s" % (first, rj.get("archiveCount")))
    except Exception as e:
        record("verify.records", "FAIL", str(e)[:160])

    # 7 远端有本次提交
    try:
        head_local = git("rev-parse", "HEAD")
        out = git("ls-remote", "https://github.com/%s.git" % REPO, "main", check=False)
        ok = out.startswith(head_local)
        record("verify.repo-push", "PASS" if ok else "FAIL",
               "local=%s remote=%s" % (head_local[:8], out[:8]))
    except Exception as e:
        record("verify.repo-push", "FAIL", str(e)[:160])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ver_name")
    ap.add_argument("ver_code", type=int)
    ap.add_argument("note", nargs="?", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--only", default="", help="逗号分隔，只跑指定步骤，便于中断后补跑")
    args = ap.parse_args()

    ver_name, ver_code, note = args.ver_name, args.ver_code, args.note.strip()
    if not note:
        sys.exit("更新说明不能为空；无实质改动的版本请归入归档，不要单独发版")
    if len(note) > 200:
        sys.exit("更新说明超过 200 字")
    if any(q in note for q in ("“", "”", "「", "」")):
        sys.exit("更新说明不要使用中文引号")

    only = [s.strip() for s in args.only.split(",") if s.strip()]
    steps = ["bump", "build", "site", "inbox", "web", "repo", "release", "records", "verify"]
    if only:
        steps = [s for s in steps if s in only]

    global TOKEN_CACHE
    token = load_token()
    TOKEN_CACHE = token

    apk, size, sha = None, 0, ""
    version = None
    c = None

    if "build" in steps or "bump" in steps:
        if "bump" in steps:
            step_bump(ver_name, ver_code)
        if "build" in steps:
            apk, size, sha = step_build(ver_name, ver_code)

    # 补跑未走 build：从 dist 找回产物及其大小/校验值，避免后续步骤 apk 为 None 崩溃。
    if apk is None:
        apk = resolve_dist_apk(ver_name)
        if apk is not None:
            size = apk.stat().st_size
            sha = sha256_of(apk)

    if args.dry_run:
        log("dry-run：未上传、未建 Release、未推送。本地产物：%s" % apk)
        return

    # 需要 SSH / 网络的步骤
    needs_ssh = any(s in steps for s in ("site", "inbox", "web", "records", "verify"))
    if needs_ssh:
        c = ssh_connect()
    try:
        if "site" in steps:
            if apk is None:
                sys.exit("site 步骤需要先构建产物（补跑时先跑 build）")
            version = step_site(c, apk, ver_name, ver_code, note, size, sha)
        if "inbox" in steps:
            step_inbox(c, apk, ver_name, ver_code, note)
        if "web" in steps:
            step_web(c)
        if "repo" in steps:
            ensure_repo(token)
            step_repo(token, ver_name, args.no_push)
        if "release" in steps:
            step_release(token, apk, ver_name, note)
        if "records" in steps:
            step_records(c)
        if "verify" in steps:
            step_verify(c, apk, ver_name, ver_code, size, sha)
    finally:
        if c is not None:
            c.close()

    log("\n===== 发布结果汇总 =====")
    for r in REPORT:
        print("%-22s %-5s %s" % (r["step"], r["status"], r["detail"]))


if __name__ == "__main__":
    main()

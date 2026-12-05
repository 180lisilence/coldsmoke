# -*- coding: utf-8 -*-
"""从 GitHub Releases 生成更新记录数据文件 releases.json（在服务器上运行）。

规则：
- 正文为空，或命中安装包归档模板特征（包名：/签名：/提交号：）的版本，
  不进入 items，只累加 archiveCount；
- 有真实说明的版本进入 items，正文压缩空白并截断；
- archiveLatest 取归档列表中最新的一个 tag。
"""
import json
import os
import urllib.request

from _config import REPO, SITE_DIR

TOKEN = os.environ.get("COLD_GH_TOKEN", "")
TOKEN_FILE = os.environ.get("COLD_GH_TOKEN_FILE", "/root/.gh_token")
OUT = SITE_DIR + "/releases.json"
TPL_MARKS = ("包名：", "签名：", "提交号：")


def _token():
    if TOKEN:
        return TOKEN
    with open(TOKEN_FILE) as f:
        return f.read().strip()


def api(path):
    req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Authorization", "token " + _token())
    req.add_header("User-Agent", "coldsmoke-release")
    req.add_header("Accept", "application/vnd.github+json")
    return json.loads(urllib.request.urlopen(req, timeout=30).read().decode())


def main():
    rels = api("/repos/%s/releases?per_page=30" % REPO)
    items = []
    archive = []
    for x in rels:
        tag = (x.get("tag_name") or "")
        tag = tag[1:] if tag.startswith("v") else tag
        body = (x.get("body") or "").strip()
        if not tag:
            continue
        if not body or any(m in body for m in TPL_MARKS):
            archive.append(tag)
            continue
        text = " ".join(s.strip().lstrip("-*").strip()
                        for s in body.split("\n") if s.strip())
        if len(text) > 400:
            text = text[:396] + "…"
        date = (x.get("published_at") or "")[:10]
        items.append({"tag": tag, "text": text, "date": date})

    out = {
        "items": items,
        "archiveCount": len(archive),
        "archiveLatest": archive[0] if archive else "",
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("WROTE", OUT, "real", len(items), "archive", len(archive))


if __name__ == "__main__":
    main()

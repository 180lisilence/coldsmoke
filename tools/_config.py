# -*- coding: utf-8 -*-
"""雪迹 Cold Smoke 工具链统一配置。

所有部署 / 复核 / 探测脚本从本模块读取主机、端口、目录、域名、仓库与凭据路径；
默认值仅作为本机工程兜底，生产与环境差异一律走环境变量覆盖，脚本内不再重复
散落硬编码。

环境变量：
  COLD_SSH_HOST        部署主机（默认 59.110.105.227）
  COLD_SSH_PORT       SSH 端口（默认 22）
  COLD_SSH_USER       SSH 用户（默认 root）
  MARKET_KEY / COLD_SSH_KEY  私钥路径（默认 ~/.ssh/yun.pem）
  COLD_SSH_PWD        口令兜底（私钥不可用时使用，不建议长期使用）
  COLD_SITE_PORT      站点静态端口（默认 8081）
  COLD_SITE_DIR       远端站点目录（默认 /www/wwwroot/coldsmoke）
  COLD_UPDATER_DIR    更新器市场目录（默认 /www/wwwroot/updater）
  COLD_PUBLIC_DOMAIN  对外 HTTPS 域名（默认 lizyi.asia）
  COLD_GITHUB_REPO    GitHub 仓库 owner/name（默认 180lisilence/coldsmoke）
  COLD_TOKEN_ENV      本机 GitHub 令牌 env 文件路径
  COLD_EDGE           无头浏览器 Edge 可执行路径
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ---- SSH / 部署主机 ----
HOST = os.environ.get("COLD_SSH_HOST", "59.110.105.227")
SSH_PORT = int(os.environ.get("COLD_SSH_PORT", "22"))
SSH_USER = os.environ.get("COLD_SSH_USER", "root")
SSH_KEY = os.environ.get(
    "MARKET_KEY", os.environ.get("COLD_SSH_KEY", os.path.expanduser(r"~\.ssh\yun.pem"))
)
SSH_PWD = os.environ.get("COLD_SSH_PWD", "")

# ---- 站点 ----
SITE_PORT = os.environ.get("COLD_SITE_PORT", "8081")
SITE_DIR = os.environ.get("COLD_SITE_DIR", "/www/wwwroot/coldsmoke")
UPDATER_DIR = os.environ.get("COLD_UPDATER_DIR", "/www/wwwroot/updater")
INBOX_DIR = UPDATER_DIR + "/inbox"
PUBLIC_DOMAIN = os.environ.get("COLD_PUBLIC_DOMAIN", "lizyi.asia")

# 公网静态复核地址（IP + 端口，不走对外域名）
SITE_URL = "http://%s:%s/coldsmoke" % (HOST, SITE_PORT)
# 对外 HTTPS 入口（canonical / og:url 使用）
PUBLIC_URL = "https://%s/coldsmoke" % PUBLIC_DOMAIN

# ---- GitHub ----
REPO = os.environ.get("COLD_GITHUB_REPO", "180lisilence/coldsmoke")
TOKEN_ENV = os.environ.get(
    "COLD_TOKEN_ENV", r"E:\workaddress\github-token.env"
)

# ---- 无头浏览器 ----
EDGE = os.environ.get(
    "COLD_EDGE",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
)
CHROMIUM = os.path.expanduser(
    r"~\AppData\Local\ms-playwright\chromium-1255\chrome-win64\chrome.exe"
)

# ---- 应用身份（工程固定约定，非环境机密）----
APP_NAME = "ColdSmoke"
APP_DISPLAY_NAME = "雪迹 Cold Smoke"
PKG = "com.snowychunk.coldsmoke"
APP_NO = 6

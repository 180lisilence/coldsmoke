# -*- coding: utf-8 -*-
"""幂等挂载 /coldsmoke/ 静态目录到 nginx（IP:80 与 443 两个 server 块都加）。

做三件事：备份原配置 -> 插入 location 块（已存在则跳过）-> nginx -t 通过后 reload；
校验失败自动回滚备份。
"""
import os
import time
import paramiko

# 凭据从环境变量读取，脚本内不写死主机与口令：
#   COLD_SSH_HOST / COLD_SSH_USER / MARKET_KEY(或 COLD_SSH_KEY) / COLD_SSH_PWD，
#   口径与 ssh_probe.py、release.py 一致；私钥优先，口令兜底。
HOST = os.environ.get("COLD_SSH_HOST", "59.110.105.227")
USER = os.environ.get("COLD_SSH_USER", "root")
KEY = os.environ.get("MARKET_KEY", os.environ.get("COLD_SSH_KEY", os.path.expanduser(r"~\.ssh\yun.pem")))
PWD = os.environ.get("COLD_SSH_PWD", "")
CONF = "/www/server/panel/vhost/nginx/blog2.1.conf"
MARK = "location ^~ /coldsmoke/"

BLOCK = """
    # ---- 雪迹 ColdSmoke 更新分发（静态目录）----
    location ^~ /coldsmoke/ {
        alias /www/wwwroot/coldsmoke/;
        autoindex off;
        index index.html;
        default_type application/octet-stream;
        types {
            text/html html htm;
            text/css css;
            application/javascript js;
            application/json json;
            application/vnd.android.package-archive apk;
            text/plain txt;
            image/jpeg jpg jpeg;
            image/png png;
            image/svg+xml svg;
            image/x-icon ico;
        }
        add_header Cache-Control "no-store" always;
    }
"""

ANCHOR = "    location / {"


def connect():
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    kw = {"username": USER, "timeout": 20}
    if KEY and os.path.isfile(KEY):
        kw["key_filename"] = KEY
    elif PWD:
        kw["password"] = PWD
    else:
        raise SystemExit("缺少 SSH 凭据：设置 MARKET_KEY/COLD_SSH_KEY 私钥路径，或 COLD_SSH_PWD 口令")
    c.connect(HOST, 22, **kw)
    return c


def main():
    c = connect()
    sftp = c.open_sftp()

    with sftp.open(CONF, "r") as f:
        conf = f.read().decode("utf-8")

    if MARK in conf:
        print("已存在 /coldsmoke/ 块，跳过插入")
        c.close()
        return

    backup = "%s.bak-coldsmoke-%s" % (CONF, int(time.time()))
    with sftp.open(backup, "w") as f:
        f.write(conf.encode("utf-8"))
    print("备份 ->", backup)

    # 每个 server 块的 `location / {` 前插入一次（80 与 443 各一处）
    count = conf.count(ANCHOR)
    new_conf = conf.replace(ANCHOR, BLOCK + "\n" + ANCHOR)
    if new_conf.count(MARK) != count:
        raise SystemExit("插入位置数量异常：anchor=%d block=%d" % (count, new_conf.count(MARK)))

    with sftp.open(CONF, "w") as f:
        f.write(new_conf.encode("utf-8"))

    out, err = c.exec_command("nginx -t 2>&1")[1:3]
    test = out.read().decode() + err.read().decode()
    if "test is successful" not in test:
        print("nginx -t 失败，回滚备份：", test)
        sftp.put(backup, CONF)
        c.close()
        raise SystemExit(1)

    c.exec_command("nginx -s reload")[1].read()
    print("nginx 校验通过并已 reload，挂载 %d 处 /coldsmoke/" % count)
    sftp.close()
    c.close()


if __name__ == "__main__":
    main()

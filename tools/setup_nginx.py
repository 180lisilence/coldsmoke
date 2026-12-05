# -*- coding: utf-8 -*-
"""幂等挂载 /coldsmoke/ 静态目录到 nginx（IP:80 与 443 两个 server 块都加）。

做三件事：备份原配置 -> 插入 location 块（已存在则跳过）-> nginx -t 通过后 reload；
校验失败自动回滚备份。
"""
import os
import paramiko

from _config import HOST, SSH_PORT, SSH_USER, SSH_KEY, SSH_PWD, SITE_DIR
CONF = os.environ.get("COLD_NGINX_CONF", "/www/server/panel/vhost/nginx/blog2.1.conf")
MARK = "location ^~ /coldsmoke/"

BLOCK = """
    # ---- 雪迹 ColdSmoke 更新分发（静态目录）----
    location ^~ /coldsmoke/ {
        alias SITE_DIR_PLACEHOLDER/;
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

BLOCK = BLOCK.replace("SITE_DIR_PLACEHOLDER", SITE_DIR)

ANCHOR = "    location / {"


def connect():
    import os
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    kw = {"username": SSH_USER, "timeout": 20}
    if SSH_KEY and os.path.isfile(SSH_KEY):
        kw["key_filename"] = SSH_KEY
    elif SSH_PWD:
        kw["password"] = SSH_PWD
    else:
        raise SystemExit("缺少 SSH 凭据：设置 MARKET_KEY/COLD_SSH_KEY 私钥路径，或 COLD_SSH_PWD 口令")
    c.connect(HOST, SSH_PORT, **kw)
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

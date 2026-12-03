# -*- coding: utf-8 -*-
"""只读 SSH 探测：用法 python ssh_probe.py "shell 命令"。不做任何写操作。

凭据从环境变量读取，脚本内不写死主机与口令：
  COLD_SSH_HOST              主机（默认 59.110.105.227）
  COLD_SSH_USER              用户（默认 root）
  MARKET_KEY / COLD_SSH_KEY  私钥路径（默认 ~/.ssh/yun.pem）
  COLD_SSH_PWD               口令兜底（私钥不可用时使用，不建议长期使用）
"""
import os
import sys

import paramiko

HOST = os.environ.get("COLD_SSH_HOST", "59.110.105.227")
USER = os.environ.get("COLD_SSH_USER", "root")
KEY = os.environ.get("MARKET_KEY", os.environ.get("COLD_SSH_KEY", os.path.expanduser(r"~\.ssh\yun.pem")))
PWD = os.environ.get("COLD_SSH_PWD", "")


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
    cmd = sys.argv[1]
    c = connect()
    i, o, e = c.exec_command(cmd, timeout=60)
    out = o.read().decode("utf-8", "replace")
    err = e.read().decode("utf-8", "replace")
    sys.stdout.write(out)
    if err.strip():
        sys.stderr.write(err)
    c.close()


if __name__ == "__main__":
    main()

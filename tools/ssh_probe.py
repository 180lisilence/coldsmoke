# -*- coding: utf-8 -*-
"""只读 SSH 探测：用法 python ssh_probe.py "shell 命令"。不做任何写操作。"""
import sys, paramiko

HOST, USER, PWD = "206.187.214.190", "root", "LIli186137lc"

def main():
    cmd = sys.argv[1]
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, 22, USER, PWD, timeout=20)
    i, o, e = c.exec_command(cmd, timeout=60)
    out = o.read().decode("utf-8", "replace")
    err = e.read().decode("utf-8", "replace")
    sys.stdout.write(out)
    if err.strip():
        sys.stderr.write(err)
    c.close()

if __name__ == "__main__":
    main()

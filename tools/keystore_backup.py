# -*- coding: utf-8 -*-
"""签名密钥本机加密备份（不含任何口令常量；口令来自环境变量或现场生成并单独存放）。

用法：
    python tools/keystore_backup.py                # 现场生成备份口令，写入 backup/PASSPHRASE.txt
    set COLD_KEYSTORE_PASS=... && python tools/keystore_backup.py

产物（均在 gitignore 的 app/keystore/ 内，不入库）：
    backup/coldsmoke-keystore-backup-<日期>.zip   AES-256 加密，含 jks / properties / fingerprint
    backup/PASSPHRASE.txt                          备份包口令（与压缩包分开保管，需随第二介质带走）

注意：本脚本只在本机生成一份加密副本，不等于异地备份；异地/离线介质拷贝见
docs/signing-migration.md 第三节与 docs/key-backup-drill-2026-12-03.md。
"""
import datetime
import os
import secrets
import sys
import zipfile
from pathlib import Path

try:
    import pyzipper
except ImportError:
    sys.exit("缺少 pyzipper：python -m pip install pyzipper")

ROOT = Path(__file__).resolve().parent.parent
KS_DIR = ROOT / "android-app" / "app" / "keystore"
BACKUP_DIR = KS_DIR / "backup"
SOURCES = ["coldsmoke-release.jks", "keystore.properties", "fingerprint.txt"]


def main():
    missing = [n for n in SOURCES if not (KS_DIR / n).is_file()]
    if missing:
        sys.exit("密钥目录缺少：%s" % ", ".join(missing))

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    day = datetime.date.today().isoformat()
    zip_path = BACKUP_DIR / ("coldsmoke-keystore-backup-%s.zip" % day)

    passphrase = os.environ.get("COLD_KEYSTORE_PASS", "").strip()
    pass_file = BACKUP_DIR / "PASSPHRASE.txt"
    if not passphrase:
        passphrase = secrets.token_urlsafe(32)
        pass_file.write_text(
            "雪迹 ColdSmoke 密钥备份包口令（备份包与本文件必须分开存放到不同介质）\n"
            "备份包：%s\n"
            "生成日期：%s\n"
            "口令：%s\n"
            % (zip_path.name, day, passphrase),
            encoding="utf-8",
        )

    with pyzipper.AESZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED,
                             encryption=pyzipper.WZ_AES) as zf:
        zf.setpassword(passphrase.encode())
        for name in SOURCES:
            zf.write(KS_DIR / name, arcname=name)

    # 回读校验：能解开且指纹文件与原件一致
    with pyzipper.AESZipFile(zip_path, "r") as zf:
        zf.setpassword(passphrase.encode())
        bad = zf.testzip()
        if bad:
            sys.exit("备份包校验失败：%s" % bad)
        saved_fp = zf.read("fingerprint.txt").decode("utf-8")
    orig_fp = (KS_DIR / "fingerprint.txt").read_text(encoding="utf-8")
    if saved_fp != orig_fp:
        sys.exit("备份包内指纹与原件不一致")

    print("BACKUP OK: %s (%d B)" % (zip_path.name, zip_path.stat().st_size))
    print("包含: %s" % ", ".join(SOURCES))
    if pass_file.is_file():
        print("口令单独存放: %s（勿与压缩包同介质长期存放，随第二介质带走）" % pass_file.name)
    else:
        print("口令来自环境变量 COLD_KEYSTORE_PASS")


if __name__ == "__main__":
    main()

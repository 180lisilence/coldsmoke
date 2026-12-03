# 密钥备份与恢复演练记录（2026-12-03）

> 配套 `tools/keystore_backup.py`。本文档只记录备份内容、恢复步骤与保管责任，**不记录任何口令**；口令在被 gitignore 的 `app/keystore/backup/PASSPHRASE.txt`，需随第二介质分开带走。

## 一、本轮已完成（本机加密副本）

| 项 | 内容 |
|---|---|
| 备份对象 | `coldsmoke-release.jks`、`keystore.properties`、`fingerprint.txt` |
| 备份包 | `app/keystore/backup/coldsmoke-keystore-backup-2026-12-03.zip`（AES-256 / WZ_AES，3709 B） |
| 口令 | 现场生成 32 字节 urlsafe 随机串，单独存 `backup/PASSPHRASE.txt` |
| 回读校验 | 解开备份包，`fingerprint.txt` 与原件逐字一致；`testzip` 通过 |
| 入库状态 | `app/keystore/` 整目录被 `.gitignore` 排除；`git ls-files` 无任何密钥文件，备份包与口令文件均被忽略 |

公钥指纹（公开信息，可入库核对）：

- SHA-1 `86:94:2B:4A:C6:71:68:BF:F5:A8:FE:B8:DA:B5:BA:60:D4:AC:21:00`
- SHA-256 `3A:4B:5B:C3:4C:65:06:A8:4F:45:77:E5:13:9D:EC:FE:A7:22:BD:82:25:4A:9E:6C:6C:3D:7D:3B:54:1A:9E:1B`
- alias `coldsmoke`，有效期 2026-12-01 至 2056-11-23

## 二、仍阻塞：异地第二介质

- [ ] 把备份 zip **和** `PASSPHRASE.txt` 分别拷到至少一个离线/异地位置（加密 U 盘或私有云），两者不要放在同一介质。**阻塞**：当前只有本机一份加密副本。
- [ ] 记录备份位置、保管人；丢失密钥将导致后续版本无法覆盖升级（签名不一致只能卸载重装）。
- [ ] 异地副本到位后做一次恢复演练（见下节）并记录结果。

## 三、恢复演练步骤（换机 / 本机密钥损坏时）

1. 从第二介质取回备份 zip 与口令文件（两者来自不同介质）。
2. 解压到 `android-app/app/keystore/`：
   - Python：`pyzipper.AESZipFile(zip).setpassword(口令)` 解出三个文件；
   - 或 7-Zip：输入口令解压。
3. 核对指纹，必须与第一节一致：
   `keytool -list -v -keystore coldsmoke-release.jks -alias coldsmoke`
4. 确认 `keystore.properties` 内 storePassword / keyPassword 与口令文件对应，未损坏。
5. 走一次 release 构建并用 `apksigner verify` 检查产物证书指纹与上表一致，即恢复成功。
6. 演练后把临时解压件按原保管策略归位，不在仓库留存明文密钥。

## 四、日常备份更新

- 未更换 keystore / 口令前，无需重复备份；更换密钥后重跑 `python tools/keystore_backup.py` 生成新日期备份包，并同步更新第二介质。
- 脚本不含口令常量；口令优先读环境变量 `COLD_KEYSTORE_PASS`，未设置时现场生成并写入 `PASSPHRASE.txt`。

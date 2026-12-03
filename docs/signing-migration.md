# 签名迁移与密钥备份说明（雪迹 Cold Smoke）

## 一、正式 release 签名信息

| 项 | 值 |
|---|---|
| 密钥库 | `android-app/app/keystore/coldsmoke-release.jks`（PKCS12） |
| 别名 alias | `coldsmoke` |
| 证书主体 | `CN=ColdSmoke, OU=Dev, O=SnowChunk, L=Jiaozuo, ST=Henan, C=CN` |
| 有效期 | 2026-12-01 至 2056-11-23 |
| SHA-1 | `86:94:2B:4A:C6:71:68:BF:F5:A8:FE:B8:DA:B5:BA:60:D4:AC:21:00` |
| SHA-256 | `3A:4B:5B:C3:4C:65:06:A8:4F:45:77:E5:13:9D:EC:FE:A7:22:BD:82:25:4A:9E:6C:6C:3D:7D:3B:54:1A:9E:1B` |

> 口令保存在本地 `keystore/keystore.properties`，已在 `.gitignore` 排除，不入库、不写入任何文档或聊天记录。

## 二、覆盖安装迁移规则

- **同一正式签名**打出的后续版本，可以直接覆盖升级，数据与入口保留。
- **旧 debug 签名**安装的版本（线上现存 1.0 / 1.0.1）与新 release 签名签名不一致，**不能直接覆盖安装**：安装器会提示签名冲突。
- 迁移方式（二选一）：
  1. 先卸载旧 debug 版，再安装新正式签名包（本地游戏资产随包下发，无账号数据需要迁移）；
  2. 在更新说明与官网下载卡片写明：首次升级到正式签名版需先卸载旧版。
- 新签名测试包在真机验证覆盖/卸载重装流程前，不要发版到市场与线上。

## 三、密钥备份清单（待执行）

密钥库与口令只在本机存在，正式对外分发前必须在**仓库之外**异地备份：

- [x] 本机加密副本：2026-12-03 已用 `tools/keystore_backup.py` 生成 AES-256 备份包（jks + properties + fingerprint），回读校验通过；见 `key-backup-drill-2026-12-03.md`。仍在本机，不等于异地备份。
- [ ] 备份 `coldsmoke-release.jks` 到至少一个离线/异地位置（加密U盘或私有云盘）。**阻塞**：缺少第二介质；备份包与口令文件需分开存放到不同介质。
- [ ] 单独安全记录 `keystore.properties` 中的 storePassword / keyPassword（与 jks 分开存放，不要随仓库提交）。**部分落地**：口令在加密备份包内，口令文件 `PASSPHRASE.txt` 与压缩包同机待拆分到第二介质。
- [ ] 记录备份位置与负责人，丢失密钥将导致后续版本无法覆盖升级。
- [x] `.gitignore` 已排除 `app/keystore/`、`*.jks`、`*.keystore`、`keystore.properties`（2026-12-03 复核：`git ls-files` 无任何密钥文件入库）。
- [x] 本机 jks 完整性与指纹已核对（2026-12-03 `keytool -list -v`：SHA-1 / SHA-256 与上表一致，别名 `coldsmoke`，库可读未损坏；指纹已补录到 `keystore/fingerprint.txt`）。

## 四、当前状态

- 线上 1.0 / 1.0.1 为 **debug 签名**；1.0.2 / code3 起改为 **release 正式签名**（指纹见上），已上线站点、市场 inbox 与 GitHub Release。
- 1.0.2 包已通过 `apksigner verify`，证书指纹与 release keystore 一致。
- 真机签名迁移验证（旧 debug 版卸载重装、同签名后续覆盖）属待执行实机项，见 `device-test-checklist.md`；本次发版更新链路尚未经真机实测。

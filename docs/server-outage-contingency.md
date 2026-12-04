# 服务器下线应急预案（雪迹 Cold Smoke）

> 适用场景：自建更新服务器（`206.187.214.190`）到期、欠费、关停、数据丢失或不可恢复时，评估影响、提前备份与事后恢复的处置方案。
> 关联文档：`remediation-roadmap.md`、`device-test-checklist.md`、`signing-migration.md`。
> 口径：本文只记录已核实的现状与可复现步骤；未执行的动作明确标注，不默认已完成。

## 一、服务器当前承载

| 角色 | 服务器路径 / 地址 | 说明 |
|---|---|---|
| 更新版本清单 | `/www/wwwroot/coldsmoke/version.json` | App 启动静默自检与手动检查时拉取，比对 versionCode |
| 更新包下载源 | `/www/wwwroot/coldsmoke/*.apk` | 校验通过后下载并拉起系统安装器 |
| 历史版本归档 | `/www/wwwroot/coldsmoke/versions.json`、`releases.json` | 历史版本 versionCode / 版本名 / 大小 / SHA-256 / 签名类型归档 |
| 自建市场投递 | `/www/wwwroot/updater/inbox/`、`/www/wwwroot/updater/apps.json` | 新包投递进自建更新市场并登记注册表 |
| 官网静态页 | 站点目录下 `website/` 构建产物 | 产品介绍、版本记录、隐私政策入口 |

**不在该服务器上、不依赖它的资产**

- 源码：GitHub 仓库 `180lisilence/coldsmoke`（main 分支）。
- 历史版本 APK 备份：GitHub Release `v1.0` / `v1.0.1` / `v1.0.2` 均已挂 APK 资产。
- 签名密钥与口令：本机 `E:\new-address\keyroom\`（项目源在 `android-app/app/keystore/`，已 gitignore，不入库）。

## 二、下线影响评估

| 模块 | 服务器下线后的影响 | 兜底 / 现状 |
|---|---|---|
| App 内自检更新 | 拉不到 `version.json`，检查失败静默返回，不弹窗、不强制退出；存量旧版仍可离线游玩 | 失败分支保留旧版本可用，不依赖服务器运行游戏本体 |
| 新版本分发 | 自建更新器与自建市场通道中断，新包无法经此渠道送达 | GitHub Release 作为不依赖自建服务器的兜底分发渠道 |
| 官网静态页 | 站点目录页面打不开 | 官网源码在仓库 `website/`，可重新部署到任意静态托管 |
| 历史归档 | 服务器上的 `versions.json` / `releases.json` 若未另存，会随机器丢失 | 需在停机前把归档文件拉取留存（见第四节） |
| 已安装旧版本 | 本地游戏本体不联网即可玩，不受停机影响 | 无账号、无云端存档，不涉及用户数据丢失 |

> 注意：App 内 `AppConfig.BASE_URL` 当前写死服务器 IP。服务器一旦下线，**存量已安装旧版的更新自检会永久指向死地址**，旧包自身无法切换到新服务器；只能通过 GitHub Release 兜底分发或用户重装新包。

## 三、停机前预防性备份（建议在服务器仍在线时完成）

| 编号 | 备份项 | 来源 | 留存位置 | 状态 |
|---|---|---|---|---|
| B1 | 版本清单 `version.json` | 服务器 `/www/wwwroot/coldsmoke/` | 本机 `docs/server-archive/2026-12-03/` | 已执行（2026-12-03 拉取，JSON 可解析） |
| B2 | 历史归档 `versions.json`、`releases.json` | 服务器站点目录 | 本机 `docs/server-archive/2026-12-03/` | 已执行（2026-12-03 拉取，JSON 可解析） |
| B3 | 官网静态页全部文件 | 服务器站点目录 `website/` | 本机（仓库 `website/` 已有源码） | 已核对：`official/` 由仓库 `website/index.html`、`privacy.html` 经 `step_web` 上传，源码在库 |
| B4 | 市场投递清单与注册表 | `updater/inbox/` 目录列表、`apps.json` | 本机 `docs/server-archive/2026-12-03/` | 已执行（2026-12-03 拉取 `apps.json` 与 inbox 清单；含共享市场数据，已 gitignore 不入库） |
| B5 | 各版本产物校验值清单 | GitHub Release + 服务器清单交叉核对 | 本文第六节留存表 | 已核实（2026-12-03：1.0/1.0.1 取自 GitHub Release，1.0.2/1.0.3/1.0.4/1.1.0 取自本机 dist，6 个包大小与 SHA-256 全部与 `versions.json` 一致） |
| B6 | 签名密钥异地副本 | 本机 `android-app/app/keystore/` | 本机之外的第二介质（云端 / 离线盘 / 另一台设备） | 未执行（当前仅本机一份；缺第二介质，见 `signing-migration.md` 第三节） |

备份完成后应校验：归档 JSON 可解析、APK 大小与 SHA-256 与清单一致、官网静态页可在本地打开。

## 四、服务器已下线后的恢复流程

### 4.1 应急处置（先保可分发）

1. 从 GitHub Release 取对应版本 APK 对外分发；已装用户走重装或新渠道安装。
2. 官网静态页用仓库 `website/` 源码重新部署到可用的静态托管（GitHub Pages、对象存储或新服务器）。
3. 核对 GitHub Release 各版本资产完整：APK、大小、SHA-256 与归档表一致；缺失的从本机 `dist/` 或备份包补齐。

### 4.2 重建更新通道

1. 准备新服务器（或对象存储 / 静态托管），目录结构对齐：
   - 更新清单：`version.json`
   - 更新包：对应 APK
   - 归档：`versions.json`、`releases.json`
2. 修改客户端与发版脚本中的地址：
   - `android-app/app/src/main/java/.../AppConfig.java`：`HOST` / `BASE_URL` / `VERSION_URL` 指向新地址。
   - `tools/release.py`：`HOST`、`SITE_DIR`、`INBOX_DIR` 同步改为新环境。
3. 走 `tools/release.py` 流程重新构建发版：bump → build → site → inbox → web → repo → release → records → verify。
4. 验证：新装机冷启动自检、手动检查更新、下载进度、大小 + SHA-256 校验、拉起安装器全链路按 `device-test-checklist.md` 跑一遍。

### 4.3 恢复后核对清单

- [ ] 新地址 `version.json` 可访问，versionCode / versionName 正确。
- [ ] 更新包可下载且校验通过（大小、SHA-256 一致）。
- [ ] 历史版本归档可在官网版本记录页展示。
- [ ] 源码已提交并推送到 GitHub main。
- [ ] 新 Release 资产已上传，校验值归档已追加。

## 五、存量旧版的已知限制

- 旧包内写死旧服务器 IP，服务器下线后旧包无法通过自身更新链路找到新地址。
- 旧 debug 签名版本与正式签名包签名不一致，不能直接覆盖升级；迁移时需卸载后安装（详见 `signing-migration.md`）。
- 无云端账号与存档，重装不影响已下载的离线游玩能力，但不保留本机内的临时进度（如有）。

## 六、版本产物留存表

> 停机前把每行补齐；每行至少记录 versionCode、versionName、APK 文件名、大小（字节）、SHA-256、Release 标签。

| versionCode | versionName | APK 文件名 | 大小（B） | SHA-256 | Release 标签 | 备注 |
|---|---|---|---|---|---|---|
| 6 | 1.1.0 | `ColdSmoke-1.1.0.apk` | 1,174,019 | `77458c112e3b1116c761ae014ddfcb265612d34946965dc2fd4aa252397255e3` | `v1.1.0` | 当前线上版本 |
| 5 | 1.0.4 | `ColdSmoke-1.0.4.apk` | 1,172,699 | `336409370570989d80e8e5e3b76c24507db0ebf0b408a8b51bebc51a966a58e6` | `v1.0.4` | 历史归档 |
| 4 | 1.0.3 | `ColdSmoke-1.0.3.apk` | 1,172,487 | `34d0abe67f086486a5bdcb4ad00c68390eaa4e72a066b6549f0d09ed953782e0` | `v1.0.3` | 历史归档 |
| 3 | 1.0.2 | `ColdSmoke-1.0.2.apk` | 1,172,291 | `d7e4777c4331670f2c9a5d6f22c5756187cc3830fa13722ed3c56c3e4bb4e49b` | `v1.0.2` | 历史归档 |
| 2 | 1.0.1 | `ColdSmoke-1.0.1.apk` | 1,166,906 | `402f5f295068375d819c63132d4b9ebd127c30c51bde2f8beab570395a0f13af` | `v1.0.1` | 历史归档；2026-12-03 已从 GitHub Release 回捞核对，哈希一致 |
| 1 | 1.0 | `ColdSmoke-1.0.apk` | 1,166,874 | `a3f9eae1260b1dad8012925beae4ca2a7f6b3813d6dc003b2b1c17c72d77f070` | `v1.0` | 历史归档；2026-12-03 已从 GitHub Release 回捞核对，哈希一致 |

## 七、长期改进建议

| 编号 | 建议 | 目的 | 现状 |
|---|---|---|---|
| L1 | 客户端配置域名而非 IP | 以后换服务器只改 DNS 解析，不动安装包；走 HTTPS | 已落地：code7/1.2.0 起 `AppConfig.BASE_URL` 切到 `https://lizyi.asia/coldsmoke/`，禁明文；真机链路待 U1–U12，见 `ip-http-compatibility.md` |
| L2 | 版本地址做配置化/可降级，避免硬编码单一主机 | 服务器不可用时具备切换与回退能力 | 当前 `AppConfig` 仍写死域名，未做多镜像降级 |
| L3 | 签名密钥做异地第二介质备份 | 服务器与本机同时故障时仍能给同一包名签发升级包 | 仅本机 `android-app/app/keystore/` 一份；2026-12-03 已本地核对指纹完整，异地副本仍缺第二介质 |
| L4 | 定期导出清单与校验值脱离服务器留存 | 脱离服务器也能核对包完整性 | 链路在 `versions.json` / `gen_releases.py`；2026-12-03 已把 `version.json`/`versions.json`/`releases.json`/`apps.json`/inbox 清单备份到本机 `docs/server-archive/`（gitignore，不入库） |

## 八、复核记录

| 日期 | 复核人 | 内容 | 结果 |
|---|---|---|---|
| 2026-12-02 | — | 初稿；基于当前线上 1.0.2/code3 与仓库现状整理 | 预案待落地；备份项 B1–B6 均未执行 |

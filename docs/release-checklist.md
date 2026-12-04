# 发版检查单（雪迹 Cold Smoke）

> 对应 `tools/release.py` 固定九步与七项只读 verify。本单用于发版前预检与发版后逐项核对；未跑过的项不得默认通过。
> 发版命令：`python tools/release.py <版本名> <版本码> <更新说明> [--dry-run] [--only 步骤,...] [--no-push]`。
> 版本号唯一来源：`android-app/app/build.gradle` 的 `versionCode` / `versionName`。

## 一、发版前预检（不构建、不上传）

| # | 检查项 | 判据 | 方法 |
|---|---|---|---|
| P1 | GitHub token 可用 | `E:\workaddress\github-token.env` 含 `GITHUB_TOKEN`，可访问仓库 | `load_token()`；API `GET /repos/180lisilence/coldsmoke` |
| P2 | 签名密钥就位 | `android-app/app/keystore/coldsmoke-release.jks` 与 `keystore.properties` 存在，指纹与 `signing-migration.md` 一致 | `keytool -list -v` |
| P3 | 版本号只增不减 | 新 `versionCode` ≥ 当前；版本名与码匹配 | 比对 `build.gradle` 与线上 `version.json` |
| P4 | 更新说明合法 | 非空、≤200 字、不含中文引号 `“ ” 「 」` | `release.py` 参数校验 |
| P5 | 工作区状态 | 无遗漏的未跟踪源码改动；`dist/`、密钥、日志按 gitignore 排除 | `git status --short` |
| P6 | 线上现状已知 | 线上 `version.json` 的 code/name/size/sha 已记录，便于回滚对照 | GET 清单 |

## 二、九步流水线（`release.py` 顺序固定）

| 步骤 | 动作 | 产物 / 判据 |
|---|---|---|
| bump | 改写 `build.gradle` 版本码与版本名 | 已为同版本则 SKIP |
| build | `gradle :app:assembleRelease`，产物复制到 `dist/ColdSmoke-<版本名>.apk` | 产物存在；记录 size 与 sha256 前 12 位 |
| site | 上传 APK；写 `version.json`；去重累积 `versions.json` | 站点目录清单与归档更新 |
| inbox | 投递市场 `inbox/<编号>_<包名>_<码>_<名>.apk/.json`，登记 `apps.json`，触发扫描 | 同名包已存在则 SKIP 不覆盖 |
| web | 上传 `official/index.html`、`privacy.html` | 官网页就位 |
| repo | 本地 commit 并推送 `main` | local HEAD = remote main |
| release | 建/更新 tag `v<版本名>`，上传 APK 附件 | Release 资产含本包 |
| records | 服务器跑 `gen_releases.py` 刷新 `releases.json` | 输出 `WROTE …` |
| verify | 七项只读核对（见下节） | 逐项 PASS |

> 中断后不要整条重跑：先用 `--only verify` 只读核对哪几步已生效，再用 `--only <缺失步骤>` 补跑。补跑未走 build 时，脚本从 `dist/` 找回产物及其 size/sha（2026-12-03 加固）。

## 三、七项发版后只读核对（`step_verify`）

核对基准为 ECS 静态目录 `http://59.110.105.227:8081/coldsmoke`；域名 `lizyi.asia` 副本同步不在本工程核验范围。

| # | 核对项 | PASS 判据 |
|---|---|---|
| V1 | `version.json` 字段 | `versionCode` / `versionName` / `size` / `sha256` 与本版本一致 |
| V2 | 安装包可达 | HEAD 200；`Content-Length` 缺失时用 `Range: bytes=0-0` 的 `Content-Range` 总长，等于清单 size |
| V3 | 官网页 | HEAD 200，`Content-Type: text/html` |
| V4 | 市场 inbox | `<编号>_<包名>_<码>_<名>.apk` 与 `.json` 双文件存在 |
| V5 | GitHub Release | tag `v<版本名>` 存在，资产列表含本 APK |
| V6 | 更新记录 | `releases.json` 首条 tag = 本版本名，含 `archiveCount` 字段 |
| V7 | 远端提交 | `git ls-remote main` 前缀等于本地 HEAD |

## 四、回滚与兜底

- 任一 verify 项 FAIL：先按上表定位通道（站点 / inbox / Release / 记录 / 仓库），用 `--only` 补跑对应步骤；不要覆盖已存在的同名市场包。
- 服务器不可用时的影响、备份与恢复见 `server-outage-contingency.md`；旧 IP/HTTP 兼容期见 `ip-http-compatibility.md`。
- 历史版本完整性以 `versions.json` 留存表为准，六版大小与 SHA-256 已交叉核对（2026-12-03）。

## 五、本次（1.1.0 / code6）核对记录

2026-12-03 只读复核：V1–V7 全部 PASS；线上版本仍为 1.1.0/code6，本轮为文档与工具链加固，未发新版本，提交后 local/remote main 保持一致。

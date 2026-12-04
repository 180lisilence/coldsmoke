# 旧 IP / HTTP 兼容期运维方案（雪迹 Cold Smoke）

> 适用：已安装的历史版本（1.0 – 1.1.0）更新端点写死在包内，服务器地址或协议变更后旧包无法自行切换。
> 关联文档：`server-outage-contingency.md`、`remediation-roadmap.md`、`signing-migration.md`。
> 复核日期：2026-12-03，结论基于当日对服务器与本机配置的实测，未执行的动作明确标注。

## 一、约束前提

- 所有已发版本（code 1 – 6）的 `AppConfig.BASE_URL` 都硬编码为 `http://206.187.214.190/coldsmoke/`，旧包内没有配置项或多镜像可切换。
- 游戏本体为本地离线资产，不联网即可玩；服务器只承担三件事：更新清单 `version.json`、更新包下载、官网静态页。服务器不可用时，旧包自检失败静默返回，仍可继续游玩（见 `UpdateChecker.check()` / `MainActivity.checkUpdate()` 的失败分支）。
- 项目已公告 1.1.0 为收尾版本；本方案只做兼容与加固，**不新增功能、不为兼容期专门发版**。是否发 1.1.1 维护版由 U1–U12 真机结果决定。

## 二、当前端点矩阵（2026-12-03 实测）

站点目录 `/www/wwwroot/coldsmoke/`，Nginx 在 `blog2.1.conf` 有三处 `location ^~ /coldsmoke/` 指向同一目录：

| 入口 | 协议 / 端口 | 地址 | 实测状态 | 用途 |
|---|---|---|---|---|
| IP 直连 | HTTP / 80 | `http://206.187.214.190/coldsmoke/` | 200，清单与 APK 可取 | **旧包唯一内置地址，兼容期必须保留** |
| 域名明文 | HTTP / 80 | `http://lizyi.asia/coldsmoke/` | 200 | 备用明文入口，可做跳转/公告 |
| 域名 TLS | HTTPS / 443 | `https://lizyi.asia/coldsmoke/` | 200，清单与 APK 可取 | 新包应使用的加密入口 |

- DNS：`lizyi.asia` → `206.187.214.190`（同一台机器）。
- 证书：Let's Encrypt `YE2`，`CN=lizyi.asia`，有效期 `2026-11-10` 至 `2027-02-08`，由 acme 自动续期。
- 安装包 MIME：`application/vnd.android.package-archive`；清单 `application/json`；`Cache-Control: no-store`。

> 结论更正：早期文档记为「HTTPS 阻塞于域名绑定、IP 直连无法申请证书」。实测域名 `lizyi.asia` 与可信证书已存在且 443 已在服务 `/coldsmoke/`；当前唯一没切 TLS 的原因是**客户端 `AppConfig` 写死 IP**，需要一次新构建才能改，而非缺域名或缺证书。

## 三、兼容期保留策略

1. **保留 IP 明文端点**：在仍有旧包安装的期间，不得下线 `blog2.1.conf` 中 80 端口 `server_name 206.187.214.190` 下的 `/coldsmoke/` 块；`version.json` 与当前 APK 继续可下载。
2. **清单维持收尾版本**：博客机 `206.187.214.190`（IP 80、域名 80/443）的 `version.json` 保持 `versionCode=6 / 1.1.0`，不再向旧包推送更高版本码；ECS `59.110.105.227:8081/coldsmoke` 站点目录服务 code7/1.2.0，二者按管控范围分开维护。
3. **旧包不可救回新家**：若服务器迁址或 IP 变更，存量旧包无法自行指向新地址，只能靠 GitHub Release 兜底分发或用户重装新包（与应急预案第五节一致）。
4. **明文策略按包区分**：1.1.0 及更早旧包的 `network_security_config.xml` 只对 `206.187.214.190` 放行明文；新构建已移除该 `domain-config`，`base-config cleartextTrafficPermitted="false"`，全程 HTTPS。

## 四、监控与下线条件

### 4.1 日常监控（无需设备，可由外部定时探测）

| 检查项 | 方法 | 判据 |
|---|---|---|
| IP 清单存活 | 定时 GET `http://206.187.214.190/coldsmoke/version.json` | HTTP 200，JSON 可解析，`versionCode=6` |
| IP 包可下载 | HEAD `…/ColdSmoke-1.1.0.apk` | 200，`Content-Length=1174019` |
| 域名 TLS 存活 | GET `https://lizyi.asia/coldsmoke/version.json` | 200，证书未过期 |
| 证书有效期 | 续期后复核 `notAfter` | 距到期 > 30 天告警 |
| 官网页 | HEAD `…/official/index.html` | 200，`text/html` |

### 4.2 下线（退役 IP 明文端点）条件，需同时满足

- 确认线上不再有 1.1.0 之前的旧包活跃安装（本应用无统计 SDK，只能按分发窗口与装机量估算）；且
- 不存在需要经 IP 端点升级的遗留渠道；且
- 新包（若有 1.1.1）已切到 `https://lizyi.asia/…`，不依赖 IP。

退役时先在 80 域名与 443 保留清单与下载，再观察一个周期后移除 IP vhost 的 `/coldsmoke/` 块；不要先删 IP 端点。

## 五、HTTPS 迁移落地记录

迁移改动清单（代码侧已完成，随本次新构建下发；真机链路待复核）：

1. `AppConfig.java`：`HOST` 改为 `lizyi.asia`，`BASE_URL` 为 `https://lizyi.asia/coldsmoke/`；`VERSION_URL` 随之走域名 TLS。**已落地**。
2. `network_security_config.xml`：删除仅放行 `206.187.214.190` 的 `domain-config` 段，保留 `base-config cleartextTrafficPermitted="false"`。**已落地**。
3. `tools/release.py`：`DOMAIN_URL=https://lizyi.asia/coldsmoke` 仅作对外入口记录；`SITE_URL=http://59.110.105.227:8081/coldsmoke` 为投递与核验源，`step_verify` 七项对 ECS 静态目录核对；`HOST` 为 SSH 投递主机（ECS），不改登录路径；下载包域名白名单与大小/SHA-256 双校验保留，协议收敛为仅 HTTPS。**已落地**。
4. 服务端分工：ECS `59.110.105.227:8081/coldsmoke` 的 `version.json` / APK / 官网页 / `releases.json` 已核实 code7/1.2.0；博客机 443/80 副本仍 code6/1.1.0，不在本工程管控范围；旧 IP 80 块按第四节条件再退役。
5. 发版后按 `device-test-checklist.md` 复核：TLS 清单拉取、HTTPS 下载、校验、安装全链路。**阻塞：真机**。
6. 兼容期清单分工：IP 明文端点的 `version.json` 维持 code6，不向旧包推送更高版本码；域名 TLS 端点待博客机侧同步后服务新包清单。

## 六、与应急预案的衔接

- 服务器整体下线/欠费时的影响评估、备份与恢复流程，见 `server-outage-contingency.md`。
- 本方案只覆盖「地址与协议兼容期」；密钥备份、归档校验值等见该文档 B1–B6 与 `signing-migration.md`。

## 七、复核记录

| 日期 | 复核人 | 内容 | 结果 |
|---|---|---|---|
| 2026-12-03 | — | 实测 IP 80 / 域名 80 / 域名 443 三处 `/coldsmoke/` 均 200；证书 LE YE2 至 2027-02-08；清单 code6/1.1.0，包长 1174019 | 兼容端点可用；HTTPS 入口已具备，待新构建切换 |
| 2026-12-05 | — | code7/1.2.0 构建投递；ECS 8081 站点/inbox/GitHub Release/manifest 全链路复核 PASS（APK 1180087 B，sha `38343be9a065…`）；博客机 IP 80 / 域名 80/443 仍回 code6/1.1.0 | ECS 管控源已更新；博客机副本同步属范围外遗留，真机 TLS 链路待 U1–U12 |
| 2026-12-05 | — | code8/1.3.0 构建投递；ECS 8081 站点/inbox/GitHub Release v1.3.0/manifest 复核 PASS（APK 1181027 B，sha `3bd3e3060b9a…`，证书指纹不变）；扩展玩法补禅模式与终身里程碑徽章 | ECS 管控源已更新；博客机副本仍 code6，真机链路待 U1–U12 |
| 2026-12-05 | — | code9/1.3.1 构建投递；更新链路逐跳白名单校验与 Provider 路径规范化加固；ECS 站点/inbox/GitHub Release v1.3.1/manifest 复核 PASS（APK 1181403 B，sha `41a80b8b81d8…`，证书指纹不变） | ECS 管控源已更新；博客机副本仍 code6，真机链路待 U1–U12 |

# AI 开发对话总结记录（雪迹 Cold Smoke）

> 本稿复盘本工程与 AI 辅助协作的需求演变、关键决策、踩坑结论与遗留项，便于后续会话快速接续。命令与取证明细见 `docs/` 各文档与提交记录，本稿只记结论与取舍。

## 一、协作背景

- 工程目录：`E:\new-address\15-雪游`；GitHub 仓库 `180lisilence/coldsmoke`，分支 `main`。
- 管控范围：阿里云 ECS `59.110.105.227`；博客机 `206.187.214.190` 与其他服务器不在范围内。
- 站点唯一入口：`http://59.110.105.227:8081/coldsmoke/`；`lizyi.asia` 属别的项目，不排查其指向、反代或证书。
- 工作方式：需求由用户逐轮下达；AI 在本机（LC Windows）完成盘点、改码、复核脚本、SSH 部署与 git 推送；复杂逻辑写脚本文件执行，避免 PowerShell 内联嵌套引号被破坏。

## 二、需求演变主线

1. **最初**：安卓 WebView 壳 + 两份自包含 WebGL2 单文件游戏，走清单更新、正式签名、隐私说明与版本归档；版本迭代到 1.3.1。
2. **加固期**：收紧 WebView 导航与文件访问、更新链路 fail-closed、凭据去明文、正式签名与真机清单走查、静态审计与兼容矩阵成文。
3. **转向期（2026-12-05）**：用户决定停用 APK 分发，编号 6 在自建市场登记为网页友链；工程转为纯网页优先，落地页/隐私页/选择页/两版游戏上线到 ECS。
4. **完善期**：SW 离线预缓存、字体自托管、窄屏与全屏/音频适配复核、OG/sitemap/分享图、本机留存说明；本机无头取证 PASS。
5. **归档期**：发布日志、服务器归档快照、截图与历史 APK 纳入仓库；密钥/本机配置/编译产物保持 gitignore。

## 三、关键决策与取舍

| 决策 | 结论 | 理由/约束 |
|---|---|---|
| 渠道形态 | 停 APK，只保留网页版 | 用户拍板；安卓壳源码与历史包仅归档，不再裁剪改造或发版 |
| 成绩留存 | 纯本地 localStorage，不上传 | 隐私优先；联网排行榜默认不做，不再列为待办 |
| 字体 | 子集自托管，去 Google Fonts 外链 | 离线可用、弱网可控；无网回退系统字体 |
| 离线 | Service Worker 预缓存 + stale-while-revalidate | 同源缓存，跨域 API 直连不缓存；仅安全上下文注册 |
| 仓库纳入范围 | 文档/日志/截图/历史 APK 入库 | 便于追溯；密钥、口令、`local.properties`、`build/.gradle` 不入库 |
| 缓存头 | 页面/清单 no-store，游戏中期缓存，字体/OG 长缓存 immutable | 更新即时可见，静态资产利用 CDN/浏览器缓存 |
| 游戏物理 | 静态改造不擅动手感数值 | 调优以真机实测为准 |

## 四、踩坑与复核结论

- **安全上下文**：`127.0.0.1` 在 Chromium 归为不安全上下文，SW 注册守卫由仅 `https:` 放宽为「https 或 localhost/127.0.0.1」；线上 http IP 直连时 SW 自动跳过，不影响在线游玩。
- **SW 预缓存缺口**：首版清单漏 `./official/` 目录索引与 `./releases.json`，补齐后本机四段取证（注册激活、20 项命中、断网五页可玩、旧缓存清理）全 PASS。
- **凭据与推送**：SSH 22 被拒/不稳，推送走内嵌 PAT 的 HTTPS 一次性 URL；PowerShell 内联读 env 拼 URL 会认证失败，可靠做法是临时 Python 脚本读 `E:\workaddress\github-token.env`、`urllib.parse.quote` 后 `git push HEAD:main`，推送成功即删临时脚本。
- **paramiko**：`sftp.rename` 不能覆盖目标，先 `remove` 再上传。
- **Playwright**：自带 chromium/headless-shell 缺失，无头回退本机 Edge；`page.evaluate` 不接受顶层 `return`，需包 IIFE；游戏页软渲染截图 30s 超时需容错。
- **网络环境**：云主机 vm 出口到 ECS 不通，部署只能 LC 走 SSH 私钥；vm 无 GitHub 写令牌。
- **签名口径**：旧 debug 签名包与新 release 签名包不能直接覆盖升级；密钥本体与口令不入库，仓库只留指纹记录。
- **范围边界**：`lizyi.asia`、博客机旧副本不纳入本工程排查；旧 IP/HTTP 兼容期方案见 `docs/ip-http-compatibility.md`。

## 五、已完成复核

- 五页线上 200；落地/选择/隐私/两版游戏链路无头无未捕获异常，WebGL2 上下文取得。
- 远端字体 MIME、canonical/OG、本地字体引用、sitemap、OG 图复核 PASS；窄屏 390/360/768 无横向溢出。
- 本机 SW 离线四段取证 PASS；历史归档 APK 与校验值交叉核对；仓库扫描无密钥/口令/私钥/构建缓存泄露。

## 六、遗留项（需真机或后续拍板）

- 真机浏览器：音频解锁与前后台 resume、全屏/方向锁、竖屏分辨率与安全区、帧率/发热/内存、触摸手感、线上 SW 激活与离线表现。
- 待定：游戏单文件拆分、可选联网榜、历史 Release 附件清理、本地内容包/变现；详见 `docs/roadmap-future.md`。

## 七、接续本工程时的口径

- 先核对当前环境与工程目录 `E:\new-address\15-雪游`；命令在 LC Windows 用 PowerShell，Bash 不可用。
- 改代码后按既定口径同步站点与文档；不擅自恢复 APK 发版、不引入账号/统计/广告、不把密钥或本机配置提交入库。
- 复核脚本：远端 `tools/verify_p1.py`，本机 SW `tools/verify_sw_local.py`，无头探测 `tools/browser_nav_probe.py` / `browser_narrow_probe.py`。

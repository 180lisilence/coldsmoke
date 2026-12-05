# 开发记录（雪迹 Cold Smoke）

> 本稿由工程内既有文档、提交历史与取证记录凝结而成，按时间与阶段梳理。详单见 `docs/web-pivot-roadmap.md`、`docs/remediation-roadmap.md` 与 `docs/server-archive/`。

## 一、项目脉络

项目最初以安卓 WebView 壳 + 两份自包含 WebGL2 单文件游戏的形态开发，经历 1.0 → 1.3.1 共七个历史版本；2026-12-05 决定渠道转向，**停用 APK 分发，只保留网页版**。安卓壳源码与历史安装包作为归档保留，不再裁剪改造或发版。

## 二、阶段记录

### 阶段 1：安卓壳与游戏本体（2026-12-01 ~ 12-05，版本 1.0 ~ 1.3.1）

- **游戏本体**：两份单文件 HTML，程序化生成地形、雪雾、天空与天气；内置画质四档、声音/全屏/语言/画质设置面板。
- **壳层**：`MainActivity` 承载 WebView；`UpdateChecker` / `UpdateInfo` 走清单拉取、HTTPS 白名单逐跳校验、大小与 SHA-256 校验、`.part` 临时文件、失败可重试并保留旧版；`ColdSmokeProvider` 负责本地文件访问。
- **安全加固**：关闭 WebView content 访问与跨文件域放行，拦截外部/非 asset 导航；JS 桥仅本地资产页面可达；明文网络按域收敛，`base-config cleartextTrafficPermitted="false"`；清单缺大小/校验值或 versionCode 非法时拒绝下载（fail-closed）。
- **正式签名**：生成独立 release keystore，`build.gradle` 走 release 签名；密钥与口令本地保存并 gitignore；release 包 apksigner 校验通过。证书 DN `CN=ColdSmoke, OU=Dev, O=SnowChunk, L=Jiaozuo, ST=Henan, C=CN`，SHA-256 `3a4b5bc34c6506a84f4577e5139decfea722bd82254a9e6c6c3d7d3b541a9e1b`。debug 签名旧版与新签名包不能直接覆盖升级。
- **隐私与说明**：选择页「关于与隐私说明」浮层；独立隐私政策页；说明不采集信息、权限用途与更新校验；字体为渐进增强。
- **扩展玩法（默认关闭）**：主动起身、落地分级、技巧连击与临时提速、局内三任务与本地徽章、动物搭伴加速、可选追击模式、禅模式、终身统计与里程碑徽章、本地最佳成绩；全部走菜单变体开关，不开不写物理量、不显示 HUD。无容器环境排行榜改为本地留存时长，不提交远端。
- **版本记录**：`releases.json` / `versions.json` 累积版本说明、大小、哈希与日期；官网历史版本列表展示短哈希。
- **真机与取证（壳阶段）**：荣耀真机首轮记录；版本一壳内一次 59.3 fps / 224 MB / 34.4 ℃，版本二性能未采；其余机型矩阵、更新失败分支、音频解锁等受真机条件限制未全部闭环。

### 阶段 2：渠道迁移到阿里云 ECS（2026-12-03）

- 发版投递主机从原辅助环境迁到阿里云 ECS `59.110.105.227`，SSH 改私钥认证，凭据改环境变量，移除脚本内明文口令。
- 静态兼容矩阵、隐私静态复核、密钥本机加密备份与恢复演练成文；U1–U12 真机清单代码依据离线走查；六版归档哈希与 verify 交叉核对。
- 博客机 `206.187.214.190` 的旧副本不在本工程管控范围。

### 阶段 3：网站化 P0 —— 网页可玩（2026-12-05）

- 市场编号 6 由 `platform=android` 改为 `platform=web` 网页友链；旧 APK、side json 与镜像残留清理；注册表补分类、摘要与标签。
- 落地页/隐私页移除 APK 下载、安装权限与更新包校验表述，改为网页口径。
- 上线 `/coldsmoke/play/` 选择页 + `first.html` + `second.html`；选择页链接改写为同目录相对路径，隐私浮层指向 `../official/privacy.html`；远端哈希与本地一致。
- 落地页 CTA 与导航「游玩」指向 `../play/`。
- 缓存响应头：页面/清单 `no-store`，游戏 HTML `max-age=3600, must-revalidate`；nginx `-t` 通过后 reload，回环与公网复核 PASS。
- headless Chromium/Edge 取证：五页 200、无未捕获异常、WebGL2 可用、两版画布取得 GL2 上下文、选择页跳转与隐私浮层正常。

### 阶段 4：网站化 P1/P2 —— 离线、体验、元信息（2026-12-05）

- **Service Worker**：`website/sw.js` 预缓存页面、两版游戏、`releases.json` 与字体切片；同源 GET stale-while-revalidate，跨域 GitHub API 直连；install skipWaiting、activate 清旧缓存；安全上下文注册。本机 localhost 无头四段取证 PASS：注册激活、20 项预缓存命中、断网五页可加载、旧 v1 缓存清理。
- **字体自托管**：Jost / Cormorant Garamond / Noto Serif SC 子集落到 `website/fonts/`（3 CSS + 9 woff2，约 203 KB）；两版游戏外链 Google Fonts 改本地引用；远端 12 项字体资源 MIME 正确、长缓存 immutable。
- **浏览器适配静态复核**：全屏 Fullscreen API 守卫与回退；AudioContext 回退与手势解锁、前后台 suspend/resume；按键用 `e.code`；窄屏 390/360/768 三档无头无横向溢出，选择页窄屏堆叠正常。
- **元信息与分享**：三页 title/description/keywords/theme-color/canonical/OG；`sitemap.xml` 5 条 URL；`og-image.png` 1200×630 三页引用；分享参数入口核实（`?seed=`/`#seed-`/`?lang=`/`?quality=` 等）。
- **本机留存说明**：落地页、选择页、隐私页写明成绩/徽章/变体开关存本机浏览器，不上传服务器。

## 三、提交记录（main）

| 提交 | 说明 |
|---|---|
| `8925a43` | 纳入发布日志、服务器归档快照、截图与历史 APK 归档 |
| `f484d54` | SW 注册守卫放宽至 localhost 回环，预缓存补目录索引与 releases.json；本机离线四段取证 PASS |
| `d5af74a` | OG 分享图 1200×630，三页接入 og:image 并长缓存 |
| `4ebf10a` | 窄屏探测、字体缓存头部署与远端复核脚本，路线图记录部署结论 |
| `33e6168` | SW 预缓存、字体自托管子集、OG/canonical 元信息与 sitemap，补本机留存说明 |
| `319d68f` | headless 浏览器取证选择页/两版游戏链路与 WebGL2 状态 |
| `58f68a9` | 站点缓存响应头：页面/清单 no-store，游戏中期缓存 |
| `15dae8b` | 上线网页可玩路径 play/，落地页接入在线游玩入口 |
| `217365e` | 编号 6 转为网页友链，停用 APK 分发渠道 |
| `00918a3` | 归档表补 code9；记录 1.3.1 链路加固 |
| `614e0fe` | release 1.3.1 |
| `94d57f1` | 归档表补 code8；记录 1.3.0 投递与禅模式/里程碑 |
| `1e91978` | release 1.3.0 |
| `ddffcfa` | verify 基准切到 ECS 8081 静态目录；补 code7 投递状态 |
| `09c11cd` | release 1.2.0 |
| `a6cbeeb` | SSH 凭据改环境变量与私钥认证，移除脚本内明文口令 |
| `b6ba874` | 发版投递主机迁到阿里云 ECS，SSH 私钥认证 |
| `e98bc2a` | 静态兼容矩阵/隐私复核/密钥备份演练；U1–U12 离线走查；六版归档哈希复核 |
| `73611d6` | 浏览器侧官网/选择页/端点可达性取证记录 |
| `374980b` | 成文兼容期方案/静态审计/发版检查单；归档种子补齐；备份服务器清单 |
| `9d36fbf` | 发版脚本防空崩溃；归档校验值交叉核对；签名指纹本地复核补录 |
| `aec0765` | release 1.1.0 |
| `1d1103f` | 记录荣耀真机首轮测试结果与帧率口径修正 |
| `8af6265` | release 1.0.4 |
| `8080ee6` | release 1.0.3 |
| `7e95c87` | 标注 1.0.2 已正式签名上线 |
| `a44ad9d` | release 1.0.2 |
| `108ecaa` | 隐私页、versions 归档、音频提示、https 预留、签名迁移文档 |
| `64a76dd` | 修正官网覆盖升级说明，旧 debug 版需先卸载 |
| `d904a9a` | 更新下载域名白名单与 fail-closed 校验 |
| `6eccf49` | 选择页操作说明与 WebGL2 预检、版本记录补时间、明文网络按域收敛 |
| `b169c06` | 补正式签名指纹 |
| `93e72bb` | 正式签名配置、收紧 WebView 导航与文件访问、隐私说明、失败重试，附自测清单与整改路线 |
| `af66f2b` | release 1.0.1 |
| `a082b61` | 忽略构建与运行日志 |
| `918a81a` | release 1.0 |

## 四、当前基线（2026-12-05）

- 站点五页（落地、隐私、选择、版本一、版本二）线上 200，字体/OG/sitemap/SW 远端复核 PASS。
- 源码、站点资产、工具脚本、文档、截图与历史 APK 已入库；签名密钥、本机配置与编译产物按 `.gitignore` 排除。
- 未闭环项集中在真机浏览器取证，见 `docs/roadmap-future.md` 与 `docs/device-test-checklist.md`。

# 网站化方向路线（雪迹 Cold Smoke）

> 2026-12-05 起草。背景：产品方向从「安卓壳发版」转向「网站/Web 优先」。本稿只规划下一步做什么、先后顺序与依赖，不改变现有游戏玩法与物理逻辑。
> 范围：源码与静态站点在本工程内；服务端以阿里云 ECS `59.110.105.227` 管控目录为准，博客机 `206.187.214.190` 副本不在范围内。

## 一、结论先行

- **下一步主线：把现有已经是 Web 的资产直接挂成一个浏览器可玩的静态站点**，不先做后端、不做账号、不做联网榜。
- 游戏本体本来就是两份自包含 WebGL2 单文件 HTML，浏览器可直开；安卓壳只是 WebView 容器 + 更新/安装通道。网站化不需要重写游戏，主要工作是**站点组织、托管挂载、浏览器体验适配与离线缓存**。
- 分三步推进：
  - **P0 网页可玩**：选择页 + 两版游戏 + 隐私页挂到静态目录，落地页加「在线游玩」入口；无后端。
  - **P1 离线与体验**：Service Worker 缓存、浏览器适配（全屏/音频/横竖屏/性能档位）、自托管字体子集。
  - **P2 站点能力与渠道取舍**：可选联网榜、直达分享链接、决定 APK 壳层去留。
- **APK 渠道已停用（2026-12-05 决定）**：不再构建/分发安卓安装包，编号 6 在自建市场转为网页友链；历史壳版本仅作源码与归档记录保留，壳层裁剪不再单独立项。

## 一·补、已执行记录（2026-12-05）

| 项 | 结果 |
|---|---|
| 市场条目转换 | 编号 6 `com.snowychunk.coldsmoke` 由 `platform=android` 改为 `platform=web`；manifest 复核：`direct/url=https://lizyi.asia/coldsmoke/official/`，`size=0`、`sha256/md5` 为空，PASS |
| inbox 清理 | 删除 `6_com.snowychunk.coldsmoke_9_1.3.1.apk` 及其旧 side json；新友链 side json 为 `6_com.snowychunk.coldsmoke_1_1.0.0.json`（platform=web） |
| 镜像补位清理 | 从 `mirror.json` 移除 #6 旧 APK 条目，防止扫描时按 vc5 补位复活 |
| 注册表 | `apps.json` #6 补 category=游戏 / developer=SnowChunk / summary / tags |
| 落地页与隐私页 | 移除 APK 下载按钮、version.json/versions.json 绑定与安装权限表述，改为网页渠道口径；脚本语法自检通过 |
| play 可玩路径 | 部署 `/coldsmoke/play/`：选择页 `index.html`（web 版链接改写、壳层隐私表述替换）+ `first.html` + `second.html`；两版游戏远端 SHA-256 与本地一致，HTTP 200 `text/html` |
| 落地页入口 | 落地页主 CTA「进入网页版」与导航「游玩」指向 `../play/`；选择页隐私浮层链接到 `../official/privacy.html` |
| 缓存响应头 | nginx `yuzhou.conf` 新增 P0-5 规则：页面/清单 `no-store`，游戏 HTML `max-age=3600, must-revalidate`；`nginx -t` 通过后 reload，回环+公网 12 项复核 PASS；原配置备份 `yuzhou.conf.bak-cache-20261205-050039` |
| 浏览器无头取证 | headless Chromium/Edge 加载落地页/选择页/两版游戏/隐私页：链路与浮层通过、无未捕获异常、WebGL2 可用；报告与选择页截图存 `docs/server-archive/2026-12-05/`；真机与真实桌面窗口表现仍列入 P1 待验 |
| P1/P2 Sweep（2026-12-05） | SW 预缓存上线；字体子集自托管并移除 Google Fonts 外链；三页 OG/canonical/keywords 标签与 sitemap 上线；选择页元信息/本机留存说明固化进 `deploy_play.py` 生成逻辑；远端 5 页 + SW + sitemap + 12 项字体资源复核 PASS；nginx 补字体长缓存、SW `no-cache`、sitemap `no-store`；窄屏 390/360/768 三档无头无横向溢出，选择页堆叠正常；`og-image.png` 1200×630 已上线。遗留：真机音频/全屏/竖屏渲染、帧率发热内存未取证 |
| SW 本机取证（2026-12-05） | `tools/verify_sw_local.py` 在 localhost 安全上下文起本地静态副本，无头 Edge 四段取证 PASS：SW 注册激活、20 项预缓存全部命中、断网二次进入选择页/两版游戏/落地页/隐私页均可从缓存加载、SW 版本号升级后旧 v1 缓存被 activate 清理、无未捕获异常。SW 注册守卫由仅 `https:` 放宽为「https 或 localhost/127.0.0.1 回环」；预缓存补 `./official/` 目录索引与 `./releases.json`。线上 http IP 直连仍不注册 SW（符合安全上下文预期）；真机浏览器下的 SW 激活与离线表现仍待真机复核 |
| 备份 | ECS `/www/wwwroot/updater/backup/weblink-20261205-035938/` 留存转换前 apps/mirror/manifest；本地快照在 `docs/server-archive/2026-12-05/` |
| 未做 | SW 在 https 域名下的实际激活与离线回退、浏览器多机型/帧率发热/音频解锁/竖屏真机取证；GitHub 历史 Release 附件作为归档保留，未删除 |

## 二、现状基线（已核实）

### 2.1 现有资产

| 资产 | 路径（工程内） | 体积 | 网站化可复用性 |
|---|---|---|---|
| 落地页 | `website/index.html` | 10,826 B | 可直接复用；目前只展示 APK 下载与更新记录，需补「在线游玩」入口 |
| 落地隐私页 | `website/privacy.html` | 3,333 B | 可复用；网页版需去掉「安装权限/安装更新包」相关表述 |
| 选择页 | `android-app/app/src/main/assets/index.html` | 7,288 B | 可直接复用：相对链接 `games/first.html`、`games/second.html`；`window.coldsmoke` 桥接已做存在性判断，浏览器下「检查更新」入口自动隐藏 |
| 游戏版本一 | `assets/games/first.html` | 1,699,872 B | 自包含单文件，脚本/样式/画面声音全部内联；可直接挂静态目录 |
| 游戏版本二 | `assets/games/second.html` | 1,701,477 B | 同上 |
| 壳内隐私页 | `assets/privacy.html` | 3,613 B | 与落地隐私页文案有差异，网站化以 `website/privacy.html` 为准并同步壳内副本 |
| 根目录快照 | `2026snowfirst.html`、`2026snowsecond.html` | 1,700,239 / 1,701,844 B | 历史快照副本，不作为站点源文件；站点以 `assets/games/` 为准 |

### 2.2 依赖与边界（从代码核实）

- **外部引用仅字体**：两份游戏 HTML 内只外链 3 条 Google Fonts CSS（Jost、Cormorant Garamond、Noto Serif SC）；属渐进增强，无网时回退系统字体。无外部图片、音频、脚本、统计 SDK、广告或支付依赖。
- **容器桥接已兜底**：榜单走 `window.xhs.miniTool`，更新入口走 `window.coldsmoke`，均先判断方法是否存在；无容器环境自动回退本地 localStorage 留存（`coldsmoke.playtime`、`coldsmoke.exp.v1`、`coldsmoke.prefs` 等键）。
- **服务端清单可复用**：`version.json`、`versions.json`、`releases.json` 已被落地页读取，网站化后继续作为版本与更新记录数据源，不需要新增接口。
- **当前网页部署现状**：ECS `/www/wwwroot/coldsmoke/official/` 下只有落地页 `index.html` 与 `privacy.html`；**两版游戏与选择页尚未挂到任何网页路径**。

### 2.3 安卓壳层与网站无关的部分

以下壳层能力在纯网站形态下用不到，P0 不动，留待 P2 取舍：

- 更新清单拉取、HTTPS 逐跳白名单校验、APK 大小/SHA-256 校验、`.part` 临时文件、拉起安装；
- `ColdSmokeProvider` 文件访问、安装权限、网络状态权限；
- 选择页内「检查更新」桥接入口（浏览器下已隐藏）。

## 三、目标形态

- **纯静态站点**：落地页介绍 + 选择页选版本 + 两版游戏 + 隐私政策；全部由 ECS 静态目录提供，不引入服务端渲染、数据库或账号体系。
- **一套资产双端共用**：网页与安卓壳读取同一份 `assets/games/` 游戏文件与选择页，不维护第二份游戏逻辑；落地页 `website/` 只面向浏览器。
- **浏览器打开即玩**：点「在线游玩」进选择页，再进对应版本；成绩、徽章、变体开关继续存在本机浏览器 localStorage。
- **离线优先可选**：P1 用 Service Worker 把选择页和两版游戏预缓存，二次进入无网可玩；清单与版本提示走网络，失败不阻塞游玩。
- **APK 渠道已停用**：落地页只提供网页版入口；历史壳版本作为源码与归档记录保留，不再更新分发。

## 四、站点信息架构（建议 URL）

| 站点路径（相对 `/coldsmoke/`） | 内容 | 来源文件 | 备注 |
|---|---|---|---|
| `/official/index.html` 落地页 | 介绍、双版本说明、在线游玩入口、更新记录、隐私链接 | `website/index.html` | 已上线；游玩入口指向 `../play/` |
| `/play/`（选择页） | 版本一/版本二卡片、操作说明、WebGL2 预检提示、关于隐私浮层 | 生成自 `assets/index.html`，本地留存 `website/play/index.html` | 已定目录 `play/`；链接改写为 `first.html` / `second.html`，隐私浮层链接 `../official/privacy.html` |
| `/play/first.html` | 版本一 | `assets/games/first.html` | 已上线，直链可直达；远端哈希与本地一致 |
| `/play/second.html` | 版本二 | `assets/games/second.html` | 已上线，直链可直达；远端哈希与本地一致 |
| `/official/privacy.html` | 隐私政策 | `website/privacy.html` | 网页版已去除安装权限/更新包校验段落 |

## 五、分阶段路线

### P0 网页可玩（无后端，静态托管）

| 序号 | 事项 | 说明 | 依赖 / 判据 |
|---|---|---|---|
| P0-1 | 选择页路径校正 | ✅ 已落地：游戏链接改为同目录 `first.html` / `second.html`；无 `window.coldsmoke` 时更新入口隐藏，隐私浮层可开关 | 浏览器直开选择页，两版均可进入 |
| P0-2 | 游戏文件挂静态目录 | ✅ 已落地：两份游戏 HTML 与选择页上传到 `/coldsmoke/play/`；远端 SHA-256 与本地一致，无 404、无跨目录引用 | 从落地页进选择页再进游戏链路已通 |
| P0-3 | 落地页加游玩入口 | ✅ 已落地：CTA「进入网页版」与导航「游玩」指向 `../play/`；APK 下载入口已随渠道停用移除 | 落地页不再提供安装包链接 |
| P0-4 | 隐私页双端文案拆分 | ✅ 已落地：网页版删除安装权限、更新包校验等 APK 段落；壳内 `assets/privacy.html` 保留原表述 | 两份文案分别对应网页与壳内场景 |
| P0-5 | 静态响应头与缓存 | ✅ 已落地：落地页/隐私页/选择页 HTML 与 `releases.json` 均 `no-store`；两版游戏 `public, max-age=3600, must-revalidate`；回环与公网响应头复核 PASS，MIME 正确 | 游戏文件名暂未带内容哈希；P1 加指纹后再改长缓存 |
| P0-6 | 浏览器兼容性检查 | 部分取证（headless Chromium/Edge 引擎）：五页 HTTP 200、无未捕获 JS 异常；WebGL2 可用，预检提示未出现；两版游戏画布存在、CSS 铺满视口、GL2 上下文取得；选择页卡片跳转 first/second 成功，隐私浮层可开、政策链接正确；检查更新入口在浏览器下隐藏。遗留：真机/移动浏览器、帧率发热、音频解锁、竖屏布局与画布实际渲染分辨率未取证；版本一外链 Noto Serif SC 字体一次连接重置，已回退系统字体 | 桌面 Chrome/Edge 真实窗口、安卓 Chrome 真机各验一次；机型矩阵仍阻塞真机 |

### P1 离线与浏览器体验

| 序号 | 事项 | 说明 | 依赖 |
|---|---|---|---|
| P1-1 | Service Worker 预缓存 | ✅ 已上线并本机取证：`website/sw.js` 预缓存落地页/隐私页/选择页/两版游戏/`releases.json` 与自托管字体切片；同源 GET stale-while-revalidate，跨域 GitHub API 不缓存；安全上下文（https 或 localhost 回环）注册，http 内网直连跳过；install skipWaiting、activate 清旧缓存。localhost 无头验证：注册激活、20 项预缓存命中、断网五页可加载、v1 旧缓存清理均 PASS（报告 `docs/server-archive/2026-12-05/sw-local-probe.json`）。线上 https 真机浏览器下的 SW 激活与离线表现仍待真机复核 | P0 站点结构稳定 |
| P1-2 | 字体自托管或子集化 | ✅ 已上线：Jost / Cormorant Garamond / Noto Serif SC 子集落在 `website/fonts/`（3 个 CSS + 9 个 woff2，共约 203 KB）；两版游戏外链 Google Fonts 改为本地 `../fonts/*.css`；Noto 子集字形沿用游戏内固定串；无网回退系统字体逻辑保留。远端 12 项字体资源 200（CSS `text/css`、woff2 `font/woff2`），长缓存 `max-age=31536000, immutable`；复核两版游戏无 `fonts.googleapis/gstatic` 引用 | 字体体积与首屏体积权衡 |
| P1-3 | 浏览器全屏与音频适配 | 静态复核通过：全屏走标准 Fullscreen API（`fullscreenEnabled` 守卫、`exitFullscreen().catch()`、orientation.lock 包 try/catch）；AudioContext 带 `webkitAudioContext` 回退，`unlock()` 在出发手势内调用并 `resume()`，切后台 suspend、回前台 resume；按键用 `e.code`（KeyM 静音、KeyF 全屏）。遗留：真机音频解锁、移动端全屏/竖屏锁待真机取证 | 需桌面 + 移动浏览器各验一次 |
| P1-4 | 竖屏/窄屏与安全区 | ✅ 无头复核完成：390×844、360×640、768×1024 三档视口下五页均无横向溢出；选择页窄屏正确切为 `column` 上下堆叠（截图 `docs/server-archive/2026-12-05/选择页-窄屏390.png`）；两版游戏画布 CSS 铺满视口。遗留：SwiftShader 软渲染下后备缓冲 300×150，真机竖屏画布实际渲染分辨率、安全区避让与触摸手感仍待真机取证 | 多分辨率截图取证 |
| P1-5 | 性能档位与首屏体积 | 已记录：版本一 1,699,429 B、版本二 1,701,034 B 单文件；游戏内置 自动/高/均衡/流畅 四档，`devicePixelRatio` 封顶（高 2 / 均衡 1.25 / 流畅 1），负载高自动降档；设置面板含声音/全屏/语言/画质。拆分内联脚本/样式、按版本懒加载尚未决策，本轮不改游戏物理逻辑 | 浏览器帧率、内存记录 |
| P1-6 | 本地成绩网页展示 | ✅ 已补文案：落地页「本地留存」卡片、选择页版本卡片下方说明行、隐私页「本机数据留存」段落均写明成绩/徽章/变体开关存本机浏览器、不上传服务器；无后端改动 | 无后端改动 |

### P2 站点能力与渠道取舍

| 序号 | 事项 | 说明 | 前置条件 |
|---|---|---|---|
| P2-1 | 可选联网排行榜 | 匿名标识 + 远端接口，本地先存成绩再上报；双榜（极速/时长）；隐私政策同步说明采集范围。**不做则继续纯本地留存** | P0/P1 体验稳定后再评估；需后端接口与合规复核 |
| P2-2 | 直达分享链接 | 两版游戏直链本就可用（`/play/first.html`、`/play/second.html`）；落地页/选择页/隐私页 OG type/title/description/url 已上线并复核 PASS；`og-image.png`（1200×630，深色山景+品牌暖阳）已随站点托管，三页均引用，长缓存 immutable。参数入口已核实：`?seed=<n>` / `#seed-<n>` 指定同一座山，`?lang=`、`?quality=`、`?v-<n>=`、`?wx=`、`?manual=` 均可读；两版同构 | 游戏内参数读取入口确认 |
| P2-3 | ~~APK 壳层取舍~~ | **已决定：停用壳层，只留网页版**（2026-12-05）；壳层源码与历史归档保留，不再裁剪改造 | 已闭环 |
| P2-4 | 站点元信息 | ✅ 已上线：三页 title/description/keywords/theme-color/canonical/OG 标签远端复核 PASS；`website/sitemap.xml` 5 条 URL 200 `text/xml`；标签输出与直链可达 | 扩大分发前 |

## 六、服务端与部署约定（ECS 管控范围）

- 静态站点落在 ECS `/www/wwwroot/coldsmoke/` 既有目录下；落地页继续在 `official/`，游戏与选择页新增子目录（P0-1 定名）。
- 现有清单 `version.json` / `versions.json` / `releases.json` 继续复用；网页版不读取 APK 大小/SHA 之外的壳层字段。
- 缓存策略（已在 nginx 落地，2026-12-05）：
  - HTML 页面与清单 JSON：`no-store`，保证刷新拿到最新版本说明；
  - 游戏 HTML：当前 `max-age=3600, must-revalidate`；文件名带内容哈希后再改静态长缓存；
  - 字体（若自托管）：长缓存 + 子集化。
- 不在本轮引入服务端程序、数据库、账号登录；联网榜到 P2 再单独立项。
- 博客机 `206.187.214.190` 与域名 443/80 旧副本同步属范围外遗留，不在本路线执行项内。

## 七、风险与未取证项

| 项 | 现状 | 处置 |
|---|---|---|
| WebGL2 浏览器/机型兼容 | 选择页已有预检提示；headless Chromium/Edge 下 GL2 上下文取得、预检提示未出现；桌面真实窗口与安卓 Chrome 矩阵未取证 | P1 桌面 + 安卓 Chrome 先验一轮；完整机型矩阵仍阻塞真机 |
| 移动端帧率 / 发热 / 内存 | 仅有安卓壳内一次版本一记录（59.3 fps / 224 MB / 34.4 ℃），版本二未采；浏览器下未测 | P1 补浏览器侧帧率、内存、发热记录，必要时降画质/像素比 |
| 音频自动播放限制 | 浏览器要求首次交互后解锁音频；现有「首次触摸后解锁」提示待浏览器实测 | P1-3 复核 |
| 首包体积 | 版本一 1,699,429 B、版本二 1,701,034 B 内联单文件，移动端弱网首屏等待明显；字体切片另约 203 KB 并可被 SW 预缓存 | P1-5 评估拆分与缓存；拆分程度待拍板 |
| 字体可达性 | ✅ 已改自托管：字体 CSS 与 woff2 切片随站点 `fonts/` 目录提供，不再请求 Google Fonts；无网回退系统字体；待部署后复核 MIME 与加载 | 已落地，部署复核 |
| 真机手感与数值 | 扩展玩法手感、追击/禅模式数值未在真机/浏览器调优 | 阻塞真机，记录进 `device-test-checklist.md` 后续补测 |

## 八、待拍板事项

1. ~~**是否保留 APK 渠道**~~：已决定停用（2026-12-05），只留网页版，壳层源码与历史归档保留。
2. **是否做联网榜**：默认不做，纯本地留存；需要远端榜单时再立项评估接口与隐私合规。
3. ~~**站点目录命名**~~：已定 `/play/`。
4. ~~**字体方案**~~：已定 P1 自托管子集（2026-12-05），外链 Google Fonts 已移除。
5. **游戏文件拆分程度**：保持单文件内联（现状，改动小），还是后续拆出脚本/样式以利缓存与并行加载；本轮未改。

## 九、与既有文档的关系

- 玩法、扩展开关、统计徽章现状：见 `product-notes.md`、`remediation-roadmap.md`。
- 安卓壳更新链路、安全配置、签名与归档：见 `ip-http-compatibility.md`、`release-checklist.md`、`static-audit-2026-12-03.md`；本路线不推翻这些结论，只在网站形态下标注哪些壳层能力不再使用。
- 真机待取证清单：见 `device-test-checklist.md`；本路线第七节的浏览器/真机缺口并入该清单后续补测。
- 竞品方向 D1–D14 与 R1/R2 分层：竞品调研记录在会话调研稿；网站化优先落地不依赖后端的 R1 项，运营变现类（每日挑战、周联赛、冷却宝箱、变现接口）维持延后。

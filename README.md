# 雪迹 Cold Smoke

浏览器打开即玩的 WebGL2 雪山滑行小游戏。两份自包含单文件 HTML 承载画面、声音与玩法，成绩、徽章与变体开关仅留存本机浏览器，无账号、无广告、无内购、无统计 SDK。

- 在线游玩：`http://59.110.105.227:8081/coldsmoke/play/`
- 落地介绍页：`http://59.110.105.227:8081/coldsmoke/official/`
- 隐私政策：`http://59.110.105.227:8081/coldsmoke/official/privacy.html`

> 渠道口径（2026-12-05 起）：本项目已停用安卓 APK 分发，只保留网页版；自建市场编号 6 登记为网页友链。安卓壳源码与历史安装包仅作归档保留，不再构建发版。

## 玩法与版本

- **版本一** `/play/first.html`：雪山滑行主场景，可换山 seed、调天色/天气/视角/路段/偶遇。
- **版本二** `/play/second.html`：同一座山的另一版表现。
- 操作：鼠标左右拖动或方向键 / A D 转弯；屏幕按钮换视角、加速、跳跃；空格/回车出发；`M` 静音，`F` 全屏。首次交互后声音解锁。
- 扩展玩法（菜单内可选开关，默认关闭）：主动起身、干净落地连击、局内三任务与本地徽章、动物搭伴加速、追击模式、禅模式（不追不结束）、终身统计与里程碑徽章、本地最佳成绩；不开则与原自由滑一致。
- 直达参数（两版同构）：`?seed=<n>` 或 `#seed-<n>` 指定同一座山；`?lang=`、`?quality=`、`?v-<n>=`、`?wx=`、`?manual=` 可调语言/画质/变体/天气/手动步进。

## 目录结构

```
android-app/                 安卓壳源码（历史归档，不再发版）
  app/src/main/
    assets/games/first.html   版本一游戏（自包含 WebGL2 单文件）
    assets/games/second.html  版本二游戏
    assets/index.html         壳内选择页（web 版由脚本生成）
    assets/privacy.html       壳内隐私页
    java/com/snowychunk/coldsmoke/  壳层 Activity / 更新检查 / Provider
website/                      静态站点源码
  official/index.html        落地页
  official/privacy.html      网页隐私页
  play/index.html            版本选择页（deploy_play.py 生成留存）
  play/first.html            版本一游戏（与 assets/games/first.html 同源）
  play/second.html           版本二游戏（与 assets/games/second.html 同源）
  releases.json              更新记录清单（本地源码副本）
  sw.js                      Service Worker 离线预缓存
  sitemap.xml                站点地图
  og-image.png               社交分享图 1200×630
  fonts/                     自托管字体子集（3 CSS + 9 woff2）
tools/                        部署、复核、取证与构建脚本
docs/                         产品备注、路线图、审计与取证记录
dist/                         历史 APK 归档（仅存档，不再分发）
screenshots/                  界面与真机/无头截图
```

## 技术要点

- **渲染**：WebGL2，程序化生成地形、雪雾、天空与天气；内置 自动/高/均衡/流畅 四档画质，按 `devicePixelRatio` 封顶（高 2 / 均衡 1.25 / 流畅 1），负载高自动降档。
- **离线缓存**：`sw.js` 预缓存五页、两版游戏、`releases.json` 与字体切片；同源 GET 走 stale-while-revalidate，跨域 GitHub API 直连不缓存；仅安全上下文（https 或 localhost 回环）注册。
- **字体**：Jost / Cormorant Garamond / Noto Serif SC 子集自托管（约 203 KB），无网回退系统字体。
- **音频**：`AudioContext`（带 `webkitAudioContext` 回退），首次手势内解锁并 `resume()`，切后台 suspend、回前台 resume。
- **全屏/方向**：标准 Fullscreen API，`fullscreenEnabled` 守卫；方向锁包 try/catch。
- **数据留存**：成绩、徽章、变体开关存本机 localStorage（`coldsmoke.*` 键），不上传服务器；无远端账号体系。

## 本地运行

纯静态站点，无需后端。任选一种方式在站点根目录起静态服务器即可：

```powershell
# 在 website 对应的站点结构上（official/、play/、fonts/、sw.js 等同级）
& "E:\tool\pythonpath\python.exe" -m http.server 8080
# 浏览器打开 http://localhost:8080/coldsmoke/play/
```

- 游戏两份 HTML 也可直接双击在浏览器打开。
- Service Worker 只在 https 或 localhost 下注册；http IP 直连会自动跳过，不影响在线游玩。

## 部署与复核（ECS 59.110.105.227）

- 静态目录：`/www/wwwroot/coldsmoke/`（`official/`、`play/`、`fonts/`、`sw.js`、`sitemap.xml`、`og-image.png`、`releases.json`）。
- 部署：`tools/deploy_play.py`（生成选择页、上传页面/游戏/SW/字体/OG，HTTP 复核与快照归档）。
- 远端复核：`tools/verify_p1.py`（字体 MIME、canonical/OG、本地字体引用、sitemap、OG 图）。
- 本机 SW 离线取证：`tools/verify_sw_local.py`（localhost 起本地副本，验注册激活、预缓存命中、断网可玩、旧缓存清理）。
- 浏览器无头取证：`tools/browser_nav_probe.py`、`tools/browser_narrow_probe.py`。
- 缓存头配置：`tools/deploy_cache_headers.py`、`tools/deploy_font_cache.py`。

## 安全与隐私

- 不注册账号、不收集个人信息，不接入统计、广告、支付或第三方账号 SDK。
- 签名密钥、`keystore.properties`、本机 `local.properties` 与编译产物不入库（见 `.gitignore`）；密钥仅在本机与第二介质保管。
- 游戏内外部引用仅字体（已自托管）；无外部图片、音频、脚本或统计依赖。

## 文档索引

| 文档 | 内容 |
|---|---|
| `docs/development-log.md` | 开发历程与版本/提交记录 |
| `docs/roadmap-future.md` | 后期方向展望与待办 |
| `docs/ai-session-summary.md` | AI 辅助开发对话与决策总结 |
| `docs/web-pivot-roadmap.md` | 网站化路线 P0/P1/P2 状态表 |
| `docs/product-notes.md` | 产品定位、差异化与更新节奏 |
| `docs/remediation-roadmap.md` | 整改项与兼容/安全现状 |
| `docs/device-test-checklist.md` | 真机待取证清单 |
| `docs/static-audit-2026-12-03.md` | 静态安全与一致性审计 |
| `docs/ip-http-compatibility.md` | 端点、HTTPS 与兼容期说明 |

## 许可与状态

个人作品，当前免费、无变现。源码与历史归档见本仓库；历史 APK 存于 `dist/`，仅作存档不再分发。

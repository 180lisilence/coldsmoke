# 浏览器侧自测记录（2026-12-03，无需真机）

> 环境：内置 Chromium（bib，WebMCP），桌面视口 1280×960。仅覆盖浏览器可及范围：官网页面、数据加载、链接可达性、选择页布局与预检、端点存活。游戏内 WebGL 实机渲染、更新链路、安装流程依赖原生 `coldsmoke` 桥与 Android 安装器，不在本轮范围，仍以 `device-test-checklist.md` 的 U/L 用例真机取证为准。

## 一、官网首页（HTTPS）

`https://lizyi.asia/coldsmoke/official/index.html`

| 检查项 | 实测 | 结论 |
|---|---|---|
| 页面标题 | 雪迹 Cold Smoke · 雪山滑行小游戏 | ✅ |
| 当前版本行 | v1.1.0 · versionCode 6 · 1.1 MB | ✅ 取自 version.json |
| 下载按钮 | v1.1.0，指向 `/coldsmoke/ColdSmoke-1.1.0.apk` | ✅ |
| 下载卡片校验值 | 77458c112e3b… | ✅ 与归档一致 |
| 历史版本校验值 | 6 条：1.1.0 / 1.0.4 / 1.0.3 / 1.0.2 正式签名，1.0.1 / 1.0 旧 debug 签名 | ✅ 与 versions.json 一致 |
| 更新记录 | 6 条 Release 说明全部渲染 | ✅ 取自 releases 数据 |
| 页脚 | 隐私政策、GitHub 链接就位 | ✅ |
| 在线字体 | 3 条 Google Fonts CSS 与 WOFF2 均 200；无网按设计回退系统字体 | ✅ |
| 混合内容 / 被拦请求 | 未发现 | ✅ |
| 控制台 error | 无 | ✅ |

已知装饰性小项：站点源码未声明 favicon，浏览器默认请求根目录 `/favicon.ico` 返回 404；不影响功能，冻结期不处理。

## 二、隐私政策页

`https://lizyi.asia/coldsmoke/official/privacy.html`

- 七节正文（应用简介 / 信息收集 / 权限用途 / 更新与校验 / 在线字体 / 数据留存与删除 / 联系与更新）及末尾说明全部渲染 ✅。
- 「← 返回官网」链接指向首页 ✅。
- 控制台无 error / warn ✅。

## 三、打包选择页（本地 `assets/index.html`，file://）

在无原生桥的桌面浏览器打开，用于核对布局与预检逻辑（非真机表现）：

| 检查项 | 实测 | 结论 |
|---|---|---|
| 标题 / 操作说明 / 返回两级提示 | 均渲染 | ✅ |
| 版本一、版本二入口卡片 | 2 张 | ✅ |
| WebGL2 预检 | `getContext('webgl2')` 可用 | ✅ |
| 原生桥 | `window.coldsmoke` 为 undefined（浏览器无桥，符合预期） | ✅ |
| 手动更新入口 | 无桥时 `checkver` 为 `display:none`，正确隐藏 | ✅ |
| 隐私浮层 | 顶部「关闭」、五段正文、底部「完整隐私政策 / 知道了」就位 | ✅ |
| 浮层关闭 | 点「知道了」后 `mask.on = false` | ✅ |
| 控制台 error | 无 | ✅ |

## 四、兼容端点与外链可达性

| 端点 | 实测 | 结论 |
|---|---|---|
| `http://lizyi.asia/coldsmoke/official/index.html` | 自动跳转 HTTPS 首页，版本 v1.1.0/code6 | ✅ HTTP 域名已收敛到 TLS |
| `http://206.187.214.190/coldsmoke/version.json` | code6 / 1.1.0 / size 1174019 / sha256 77458c112e3b… | ✅ 旧包写死的 IP 明文端点存活 |
| `http://206.187.214.190/coldsmoke/versions.json` | 6 条归档，首条 size/sha256 与归档一致 | ✅ |
| `http://206.187.214.190/coldsmoke/releases.json` | 6 条 Release 说明 | ✅ |
| APK `https://lizyi.asia/.../ColdSmoke-1.1.0.apk` | HEAD 200，Content-Length 1174019 | ✅ |
| APK `http://206.187.214.190/.../ColdSmoke-1.1.0.apk` | HEAD 200，Content-Length 1174019 | ✅ |
| GitHub `https://github.com/180lisilence/coldsmoke` | 仓库标题「180lisilence/coldsmoke: 雪迹 Cold Smoke 雪山滑行小游戏安卓壳」；页面加载偏慢（>5s）但落地正常 | ✅ |

## 五、未在浏览器跑通、归入真机取证的部分

- 两份打包游戏页（`games/first.html`、`games/second.html`）在该内置 Chromium 中未走完启动管线：停在加载遮罩「醒来」阶段；WebGL2 上下文可获取，`AudioContext` 因无用户手势被挂起（浏览器预期行为），无 error 级日志。
- 环境背景：该浏览器暴露 `navigator.gpu`，但 WebGPU 适配器阶段挂起；强制 `?backend=webgl2` 走 GL2 路径后仍未走完后续管线。判定为桌面内置浏览器的 GPU / 着色器编译 / 文件协议环境差异，**不据此判定 App 在 Android WebView 上存在缺陷**。
- 仍需真机验证（见 `device-test-checklist.md`）：游戏实机渲染与首屏分帧、帧率/发热、音频首次触摸解锁听感、横屏与返回键两级导航、U1–U12 更新链路各分支。

## 六、本轮结论

浏览器可及的官网、隐私页、选择页静态交互、三类 JSON 端点、APK 双端点与 GitHub 外链全部通过；唯一 404 为无声明的 favicon，属装饰性。游戏内表现与更新链路维持「待真机取证」，不触发 1.1.1 破例发版判断。

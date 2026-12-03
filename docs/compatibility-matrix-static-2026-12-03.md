# 静态兼容矩阵与布局走查（2026-12-03，无需真机）

> 范围：壳层 Manifest / WebView 配置 / 选择页 CSS 与预检脚本 / 游戏内方向与音频解锁路径的静态走查。真机 WebView 版本、各比例实机渲染、帧率发热仍以 `device-test-checklist.md` L/U 用例为准，本表「真机待填」列不得默认通过。

## 一、构建基线（`app/build.gradle`）

| 项 | 值 | 说明 |
|---|---|---|
| compileSdk | 34 | 编译目标 Android 14 |
| minSdk | 24 | 最低 Android 7.0（API 24） |
| targetSdk | 34 | 目标 Android 14 |
| versionCode / versionName | 6 / 1.1.0 | 线上当前版本 |
| applicationId | com.snowychunk.coldsmoke | 包名 |
| Java / Gradle | Java 17 / Gradle 8.9 | 壳层构建链 |

## 二、WebView 能力与安全配置（`MainActivity.java`）

| 配置 | 取值 | 静态结论 |
|---|---|---|
| JavaScript | 启用 | 本地资产页面运行游戏脚本所必需 |
| DOM Storage / Database | 启用 | 本地存档与设置 |
| `allowFileAccess` | true | 仅用于 `file:///android_asset/` 本地资产 |
| `allowContentAccess` | false | 关闭 content:// 访问 |
| `allowFileAccessFromFileURLs` | false | 关闭跨文件域放行 |
| `allowUniversalAccessFromFileURLs` | false | 关闭跨源通用放行 |
| 外部导航拦截 | 仅放行 `file:///android_asset/`，其余 http/https/content 一律拦截不跳转 | ✅ |
| 缩放 | 关闭内置与双击缩放 | — |
| 媒体播放需用户手势 | `setMediaPlaybackRequiresUserGesture(false)` | 配合首次触摸解锁音频 |
| WebView 调试 | `setWebContentsDebuggingEnabled(false)` | 发布态关闭 |
| JS 桥 | 仅 `coldsmoke.checkUpdate` 一个方法，挂在本地资产页 | ✅ |

## 三、图形能力预检

| 层级 | 实现 | 静态结论 |
|---|---|---|
| 选择页预检 | `index.html` 建临时 canvas 取 `webgl2` / `experimental-webgl2`；不可用显示 `glwarn` 提示更换设备或更新 WebView | ✅ 进入游戏前先提示 |
| 游戏内兜底 | 两份游戏脚本 `boot()` 在 GL 后端创建失败时抛「不支持 WebGL2，画面无法启动」，`reportError` 显示 fatal 文案 | ✅ fail-closed，不白屏静默 |
| 后端选择 | 优先 WebGPU，不可用/构建失败回退 WebGL2；WebView 内 `navigator.gpu` 通常不存在，直接走 GL2 | 真机 WebGL2 可用性待 L3 取证 |

## 四、方向与布局

| 项 | 实现 | 静态结论 |
|---|---|---|
| 屏幕方向 | Manifest `screenOrientation="sensorLandscape"`；`onCreate` 再 `setRequestedOrientation(SENSOR_LANDSCAPE)` | 正反横屏均可，不回竖屏 |
| 配置变更 | `configChanges="orientation|screenSize|screenLayout|keyboardHidden|smallestScreenSize|uiMode"` | 旋转不重建 Activity |
| 选择页主布局 | 横屏左右分栏：左标题/说明，右两卡上下排列；间距 `clamp(32px,7vw,96px)`，内边距含 `env(safe-area-inset-*)` | ✅ 适配刘海/安全区 |
| 窄屏/竖屏回退 | `@media (max-aspect-ratio:1/1), (max-width:620px)` 切上下堆叠，最大宽 560px | ✅ 窄屏不溢出 |
| 游戏内视角 | 读取 `screen.orientation.angle` / `window.orientation` 换算旋转角；全屏时尝试 `orientation.lock('landscape')` | 真机比例待 L2 取证 |

## 五、返回键两级导航（`MainActivity.onBackPressed`）

1. WebView 可回退（`canGoBack`）→ `goBack()`：游戏内返回选择页。
2. 已在选择页 → 弹「结束雪迹」确认框（结束 / 继续滑），`exitAskShowing` 防重复弹窗。

静态路径与 `index.html` 提示文案一致；两级导航真机表现待 L4 取证。

## 六、音频解锁路径

- 上下文：`window.AudioContext || window.webkitAudioContext`；无该能力则静默跳过。
- 解锁：首次 `pointerdown` 调 `Sound.unlock()`，置 `unlocked=true` 并 `ctx.resume()`；页面隐藏时 `suspend`，回前台且已解锁再 `resume`。
- 静音：M 键切换 `Sound.setOn`；选择页文案已提示「首次触摸屏幕后声音解锁」。
- 真机听感与解锁时机待 L5 取证；浏览器无手势时 AudioContext 被挂起属预期行为，不判缺陷。

## 七、兼容矩阵（真机待填）

| 档位 | 机型/系统 | WebView 版本 | WebGL2 | 横屏/比例 | 返回两级 | 音频解锁 | 帧率/内存/发热 | 结果 |
|---|---|---|---|---|---|---|---|---|
| 最低基线 | Android 7.0（API 24） | 待填 | 待填 | 待填 | 待填 | 待填 | 待填 | 未执行 |
| 中端对照 | 荣耀 NTN-AN20 / Android 12 | 待填 | 支持（A10 未触发警告） | 通过（A3/A7） | 通过（A6） | 未验证（A8） | 版本一 59.3 fps / 224 MB / 34.4 ℃；版本二首屏约 50s，性能未采 | 部分通过 |
| 待补 | Android 10 | 待填 | 待填 | 待填 | 待填 | 待填 | 待填 | 未执行 |
| 待补 | Android 14 | 待填 | 待填 | 待填 | 待填 | 待填 | 待填 | 未执行 |

> 现有真机记录来自 2026-12-02 首轮（1.0.3/1.0.4），详见 `device-test-checklist.md` 第六节；1.1.0/code6 尚未在真机复测。

## 八、静态走查未覆盖（需真机）

- 不同 WebView 版本下 WebGL2 上下文与着色器编译差异。
- 16:9 / 19.5:9 / 平板比例下游戏内画面与 HUD 是否溢出。
- 低端机帧率档位自动降档、内存峰值、长时间发热与电量曲线。
- 版本二首屏分帧（粗画面 / 可交互 / 完整铺雪）实测时长。

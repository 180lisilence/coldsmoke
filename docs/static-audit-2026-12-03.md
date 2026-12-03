# 静态安全与一致性审计（2026-12-03，无需真机）

> 范围：壳层 Java、Manifest、隐私页、更新链路 fail-closed、官网数据一致性。仅静态阅读与只读核对，未在真机执行；真机行为以 `device-test-checklist.md` 的 U/L 用例为准。

## 一、权限与隐私声明一致性

`AndroidManifest.xml` 声明三项权限，与 `assets/privacy.html` 第三节一一对应：

| Manifest 权限 | 隐私页用途说明 | 一致性 |
|---|---|---|
| `INTERNET` | 检查更新与下载官方更新包 | ✅ 一致 |
| `ACCESS_NETWORK_STATE` | 判断是否联网，决定是否检查更新/加载在线字体 | ✅ 一致 |
| `REQUEST_INSTALL_PACKAGES` | 用户确认更新时安装应用内下载的更新包 | ✅ 一致 |

- 未声明位置、通讯录、短信、相册、电话、设备标识等权限；隐私页"不读取通讯录、短信、位置、相册或设备标识"与清单一致 ✅。
- 未接入统计/广告/支付/推送/第三方账号 SDK；`dependencies` 无第三方库（壳层仅用系统 API）✅。
- 打包进壳的两份游戏 HTML 枚举全部 http(s) 外链，仅 3 条 Google Fonts CSS（Jost / Cormorant Garamond / Noto Serif SC），无统计、广告或追踪脚本；与隐私页第五节"在线字体渐进增强"一致 ✅。根目录两份同名原件另带一条 Cloudflare beacon，未进入打包资产（见清理复核记录）。
- `ColdSmokeProvider` `exported=false`、`grantUriPermissions=true`，仅以只读模式打开私有更新目录内的 APK 交给系统安装器；`insert/update/delete` 均禁用 ✅。

## 二、更新链路 fail-closed 复核（`UpdateChecker.java`）

| 环节 | 代码行为 | 结论 |
|---|---|---|
| 清单版本码 | `versionCode<=0` 抛异常；`remoteCode<=localCode` 返回无更新 | ✅ fail-closed |
| 缺安装包名 | `apk` 为空即拒绝下载 | ✅ |
| 缺大小 | `size<=0` 拒绝下载 | ✅ |
| 缺 SHA-256 | 长度不等于 64 拒绝下载 | ✅ |
| 域名白名单 | 安装包 URL host 必须等于 `BASE_URL` host，否则拒绝 | ✅ |
| 协议限制 | 仅允许 http/https，其余拒绝 | ✅ |
| 大小校验 | 实读字节数与清单 `size` 不符即抛错，不改名落盘 | ✅ |
| 哈希校验 | SHA-256 不一致即抛错，不安装 | ✅ |
| 临时文件 | 先写 `.part`，校验通过才改名；`finally` 清理残片 | ✅ |
| 失败保留旧版 | 下载/校验/安装失败弹窗给原因与重试，取消后留在旧版本，不强制退出 | ✅（代码路径；真机分支待 U6–U11 取证） |

## 三、残留风险（不阻塞当前冻结；若发 1.1.1 再评估）

1. **跟随重定向未二次校验主机**：下载连接 `setInstanceFollowRedirects(true)`，白名单只校验初始 URL 的 host，未校验 302 跳转后的实际主机。当前信任模型下更新包来自自有服务器，风险有限；维护版可改为不跟随重定向，或对每跳 Location 重新做白名单校验。
2. **Provider 路径未做规范化校验**：`fileFor()` 用 `uri.getLastPathSegment()` 拼私有目录，未做 canonical 路径穿越检查；因 Provider 非导出、URI 仅内部生成并临时授权给安装器，暴露面很低。维护版可补一层 `canonicalPath` 必须位于更新目录内的断言。
3. **自有 IP 明文 HTTP**：见 `ip-http-compatibility.md`；客户端切 HTTPS 需新构建。
4. **`rollout` 字段已解析未使用**：清单支持灰度比例，当前恒为全量；不影响安全，属预留字段。

## 四、官网与归档数据一致性（只读核对）

- 官网 `website/index.html` 版本号、历史校验值、更新记录全部数据驱动（`version.json` / `versions.json` / GitHub Releases API），页面不写死版本号 ✅。
- 本地 `website/index.html`、`privacy.html` 与服务器 `official/` 对应文件 SHA-256 一致（2026-12-03）✅。
- 六版 `versions.json` 大小与 SHA-256 已交叉核对通过，见 `server-outage-contingency.md` 第六节。
- 本地兜底种子 `tools/seed_versions.json` 已由原 2 条补齐为全部 6 条；服务器归档丢失时重建可恢复完整历史，不再只回退到 1.0/1.0.1。

## 五、未覆盖（需真机，见任务清单）

- U1–U12 更新链路各成功/失败分支的真机表现。
- WebGL2 不可用降级、横竖屏、返回键两级导航、音频解锁听感。
- 多机型/WebView 兼容矩阵、低端机帧率发热。

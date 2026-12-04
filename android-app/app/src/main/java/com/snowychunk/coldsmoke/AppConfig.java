package com.snowychunk.coldsmoke;

/**
 * 应用分发常量。版本号（versionCode / versionName）不在此处出现，
 * 唯一来源是 app/build.gradle，运行时通过 PackageManager 读取。
 */
public final class AppConfig {

    private AppConfig() {}

    /**
     * 更新服务器主机。域名 lizyi.asia 与可信证书已就绪（443 实测可用）；
     * 历史包内置的是旧 IP 明文地址，见 docs/ip-http-compatibility.md 兼容期方案。
     */
    public static final String HOST = "lizyi.asia";

    /**
     * 自建更新站点根地址，version.json 与安装包都放在该目录下，全程 HTTPS。
     * 明文网络已在 res/xml/network_security_config.xml 关闭，不再放行 IP 明文。
     */
    public static final String BASE_URL = "https://" + HOST + "/coldsmoke/";

    /** 客户端检查更新的唯一依据。 */
    public static final String VERSION_URL = BASE_URL + "version.json";

    /** 应用包名与市场编号，仅用于日志与投递约定。 */
    public static final String APP_PKG = "com.snowychunk.coldsmoke";
    public static final int APP_NO = 6;
}

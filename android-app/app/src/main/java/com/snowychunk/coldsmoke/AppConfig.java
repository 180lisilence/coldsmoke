package com.snowychunk.coldsmoke;

/**
 * 应用分发常量。版本号（versionCode / versionName）不在此处出现，
 * 唯一来源是 app/build.gradle，运行时通过 PackageManager 读取。
 */
public final class AppConfig {

    private AppConfig() {}

    /**
     * 更新服务器主机。服务端域名 lizyi.asia 与可信证书已就绪（443 实测可用）；
     * 切 HTTPS 时把 HOST 改为域名、BASE_URL 协议改 https，需随一次新构建下发，
     * 旧包内仍写死本 IP，见 docs/ip-http-compatibility.md。
     */
    public static final String HOST = "206.187.214.190";

    /**
     * 自建更新站点根地址，version.json 与安装包都放在该目录下。
     * 切 HTTPS：协议改为 https、HOST 换成域名，并同步移除
     * res/xml/network_security_config.xml 中对该 IP 的明文放行。
     */
    public static final String BASE_URL = "http://" + HOST + "/coldsmoke/";

    /** 客户端检查更新的唯一依据。 */
    public static final String VERSION_URL = BASE_URL + "version.json";

    /** 应用包名与市场编号，仅用于日志与投递约定。 */
    public static final String APP_PKG = "com.snowychunk.coldsmoke";
    public static final int APP_NO = 6;
}

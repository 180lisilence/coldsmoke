package com.snowychunk.coldsmoke;

/**
 * 应用分发常量。版本号（versionCode / versionName）不在此处出现，
 * 唯一来源是 app/build.gradle，运行时通过 PackageManager 读取。
 */
public final class AppConfig {

    private AppConfig() {}

    /** 自建更新站点根地址，version.json 与安装包都放在该目录下。 */
    public static final String BASE_URL = "http://206.187.214.190/coldsmoke/";

    /** 客户端检查更新的唯一依据。 */
    public static final String VERSION_URL = BASE_URL + "version.json";

    /** 应用包名与市场编号，仅用于日志与投递约定。 */
    public static final String APP_PKG = "com.snowychunk.coldsmoke";
    public static final int APP_NO = 6;
}

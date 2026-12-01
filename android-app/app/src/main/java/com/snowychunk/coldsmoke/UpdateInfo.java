package com.snowychunk.coldsmoke;

/** version.json 解析后的一条更新信息，字段名与服务端契约严格一致。 */
public final class UpdateInfo {

    public final int versionCode;
    public final String versionName;
    public final String apk;
    public final String note;
    public final long size;
    public final String sha256;
    public final int rollout;

    public UpdateInfo(int versionCode, String versionName, String apk, String note,
                      long size, String sha256, int rollout) {
        this.versionCode = versionCode;
        this.versionName = versionName;
        this.apk = apk;
        this.note = note;
        this.size = size;
        this.sha256 = sha256 == null ? "" : sha256.toLowerCase();
        this.rollout = rollout;
    }

    /** 安装包完整下载地址。 */
    public String apkUrl() {
        return AppConfig.BASE_URL + apk;
    }
}

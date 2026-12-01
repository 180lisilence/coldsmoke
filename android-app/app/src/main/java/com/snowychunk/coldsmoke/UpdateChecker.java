package com.snowychunk.coldsmoke;

import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.net.Uri;
import android.os.Build;

import org.json.JSONObject;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.security.MessageDigest;

/**
 * 自检更新链路：拉 version.json 比对 versionCode → 下载并校验大小与 sha256 →
 * 拉起系统安装器。不做静默安装，不引入第三方依赖。
 */
public final class UpdateChecker {

    public interface Progress {
        void onProgress(int percent);
    }

    private final Context ctx;

    public UpdateChecker(Context context) {
        this.ctx = context.getApplicationContext();
    }

    /** 读取本机已安装版本号（运行时读取，代码内不硬编码版本）。 */
    private int localVersionCode() {
        try {
            PackageInfo pi = ctx.getPackageManager()
                    .getPackageInfo(ctx.getPackageName(), 0);
            if (Build.VERSION.SDK_INT >= 28) {
                return (int) pi.getLongVersionCode();
            }
            return pi.versionCode;
        } catch (Exception e) {
            return 0;
        }
    }

    /** 拉取 version.json；无更新、网络失败或解析失败均返回 null。 */
    public UpdateInfo check() throws Exception {
        String body = httpGet(AppConfig.VERSION_URL, 12000, 15000);
        JSONObject root = new JSONObject(body);
        int remoteCode = root.optInt("versionCode", 0);
        if (remoteCode <= 0) {
            throw new IllegalStateException("版本清单 versionCode 不合法");
        }
        if (remoteCode <= localVersionCode()) {
            return null;
        }
        return new UpdateInfo(
                remoteCode,
                root.optString("versionName", ""),
                root.optString("apk", ""),
                root.optString("note", ""),
                root.optLong("size", 0L),
                root.optString("sha256", ""),
                root.optInt("rollout", 100));
    }

    /** 下载到私有目录，完成后校验大小与 sha256；失败删除临时文件并抛异常。 */
    public File download(UpdateInfo info, Progress progress) throws Exception {
        if (info.apk == null || info.apk.isEmpty()) {
            throw new IllegalStateException("version.json 缺少安装包文件名");
        }
        if (info.size <= 0) {
            throw new IllegalStateException("版本清单缺少安装包大小，拒绝下载");
        }
        if (info.sha256 == null || info.sha256.length() != 64) {
            throw new IllegalStateException("版本清单缺少有效 SHA-256，拒绝下载");
        }
        URL apkUrl = new URL(info.apkUrl());
        String expectedHost = new URL(AppConfig.BASE_URL).getHost();
        if (!expectedHost.equals(apkUrl.getHost())) {
            throw new IllegalStateException("安装包地址域名不在白名单内，拒绝下载");
        }
        String proto = apkUrl.getProtocol();
        if (!"http".equals(proto) && !"https".equals(proto)) {
            throw new IllegalStateException("安装包协议不合法，拒绝下载");
        }
        File dir = ctx.getExternalFilesDir("updates");
        if (dir == null) {
            dir = new File(ctx.getCacheDir(), "updates");
        }
        if (!dir.exists() && !dir.mkdirs()) {
            throw new IllegalStateException("下载目录不可用");
        }
        File dest = new File(dir, "ColdSmoke-" + info.versionName + "-" + info.versionCode + ".apk");
        File tmp = new File(dir, dest.getName() + ".part");

        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(info.apkUrl()).openConnection();
            c.setConnectTimeout(15000);
            c.setReadTimeout(60000);
            c.setInstanceFollowRedirects(true);
            c.setRequestProperty("User-Agent", "ColdSmoke/1.0");
            int code = c.getResponseCode();
            if (code < 200 || code >= 300) {
                throw new IllegalStateException("下载失败 HTTP " + code);
            }
            long total = c.getContentLengthLong();
            if (total <= 0) {
                total = info.size;
            }

            MessageDigest sha = null;
            if (info.sha256.length() == 64) {
                sha = MessageDigest.getInstance("SHA-256");
            }
            long read = 0;
            InputStream in = c.getInputStream();
            FileOutputStream out = new FileOutputStream(tmp);
            byte[] buf = new byte[65536];
            int n;
            while ((n = in.read(buf)) > 0) {
                out.write(buf, 0, n);
                read += n;
                if (sha != null) {
                    sha.update(buf, 0, n);
                }
                if (progress != null && total > 0) {
                    progress.onProgress((int) Math.min(100, read * 100 / total));
                }
            }
            out.flush();
            out.close();
            in.close();

            if (info.size > 0 && read != info.size) {
                throw new IllegalStateException("大小不符：期望 " + info.size + " 实得 " + read);
            }
            if (sha != null) {
                String got = toHex(sha.digest());
                if (!got.equalsIgnoreCase(info.sha256)) {
                    throw new IllegalStateException("安装包校验失败（sha256 不一致）");
                }
            }
            if (dest.exists()) {
                dest.delete();
            }
            if (!tmp.renameTo(dest)) {
                throw new IllegalStateException("安装包落盘失败");
            }
            if (progress != null) {
                progress.onProgress(100);
            }
            return dest;
        } finally {
            if (tmp.exists()) {
                tmp.delete();
            }
            if (c != null) {
                c.disconnect();
            }
        }
    }

    /** 拉起系统安装器；不做静默安装。 */
    public void install(File apk) {
        Uri uri = ColdSmokeProvider.uriFor(ctx, apk);
        Intent intent = new Intent(Intent.ACTION_VIEW);
        intent.setDataAndType(uri, "application/vnd.android.package-archive");
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        ctx.startActivity(intent);
    }

    private String httpGet(String url, int connectMs, int readMs) throws Exception {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(url).openConnection();
            c.setConnectTimeout(connectMs);
            c.setReadTimeout(readMs);
            c.setInstanceFollowRedirects(true);
            c.setRequestProperty("Cache-Control", "no-cache");
            c.setRequestProperty("User-Agent", "ColdSmoke/1.0");
            int code = c.getResponseCode();
            if (code < 200 || code >= 300) {
                throw new IllegalStateException("HTTP " + code);
            }
            InputStream in = c.getInputStream();
            java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) > 0) {
                out.write(buf, 0, n);
            }
            in.close();
            return out.toString("UTF-8");
        } finally {
            if (c != null) {
                c.disconnect();
            }
        }
    }

    private static String toHex(byte[] digest) {
        StringBuilder sb = new StringBuilder(digest.length * 2);
        for (byte b : digest) {
            sb.append(String.format("%02x", b));
        }
        return sb.toString();
    }
}

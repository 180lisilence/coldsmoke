package com.snowychunk.coldsmoke;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.pm.ActivityInfo;
import android.app.AlertDialog;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import java.io.File;

public class MainActivity extends Activity {

    private WebView web;
    private final Handler main = new Handler(Looper.getMainLooper());
    private UpdateChecker checker;
    private AlertDialog progressDialog;
    private boolean exitAskShowing = false;

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE);
        setContentView(R.layout.activity_main);

        checker = new UpdateChecker(this);
        web = findViewById(R.id.webview);

        WebSettings ws = web.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setDatabaseEnabled(true);
        // 本地游戏资产走 file:///android_asset/；关闭 content:// 访问与跨文件域放行，
        // 避免页面读取设备其他文件。
        ws.setAllowFileAccess(true);
        ws.setAllowContentAccess(false);
        ws.setAllowFileAccessFromFileURLs(false);
        ws.setAllowUniversalAccessFromFileURLs(false);
        ws.setLoadWithOverviewMode(true);
        ws.setUseWideViewPort(true);
        ws.setMediaPlaybackRequiresUserGesture(false);
        ws.setCacheMode(WebSettings.LOAD_DEFAULT);
        ws.setSupportZoom(false);
        ws.setBuiltInZoomControls(false);

        WebView.setWebContentsDebuggingEnabled(false);

        web.addJavascriptInterface(new UpdateBridge(), "coldsmoke");

        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, String url) {
                return intercept(url, view);
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, android.webkit.WebResourceRequest request) {
                return intercept(request.getUrl() == null ? "" : request.getUrl().toString(), view);
            }

            private boolean intercept(String url, WebView view) {
                // 只允许加载本地打包资产；http/https/content 等外部导航一律拦截，不跳转。
                if (url != null && url.startsWith("file:///android_asset/")) {
                    view.loadUrl(url);
                }
                return true;
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onConsoleMessage(android.webkit.ConsoleMessage msg) {
                android.util.Log.i("ColdSmokeWeb",
                        msg.message() + " [" + msg.lineNumber() + ":" + msg.sourceId() + "]");
                return true;
            }
        });

        enterImmersive();
        web.loadUrl("file:///android_asset/index.html");

        // 进入应用先给一次收尾公告
        main.postDelayed(this::showWrapUpNotice, 600);

        // 启动后静默自检一次；失败不打扰用户。
        main.postDelayed(() -> checkUpdate(false), 900);
    }

    private String versionName() {
        try {
            return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
        } catch (Exception e) {
            return "";
        }
    }

    /** 收尾公告：本版本是最后一个版本。 */
    private void showWrapUpNotice() {
        if (isFinishing()) return;
        String ver = versionName();
        String head = ver.isEmpty() ? "这个项目到此为止，这是最后一个版本。" : "这个项目到此为止，" + ver + " 是最后一个版本。";
        new AlertDialog.Builder(this)
                .setTitle("雪迹已收尾")
                .setMessage(head + "\n\n"
                        + "之后不会再加新功能，也不会再推送更新；两座山都可以照常滑，选择页里的入口都保留着。\n\n"
                        + "谢谢你陪它滑到最后。")
                .setPositiveButton("知道了", null)
                .setCancelable(true)
                .show();
    }

    /** 供选择页 JS 调用的手动检查入口。 */
    private final class UpdateBridge {
        @JavascriptInterface
        public void checkUpdate() {
            MainActivity.this.checkUpdate(true);
        }
    }

    private void checkUpdate(final boolean manual) {
        new Thread(() -> {
            try {
                final UpdateInfo info = checker.check();
                main.post(() -> {
                    if (info != null) {
                        showUpdateDialog(info);
                    } else if (manual) {
                        toast(R.string.check_latest);
                    }
                });
            } catch (Exception e) {
                main.post(() -> {
                    if (manual) {
                        toast(R.string.check_fail);
                    }
                });
            }
        }).start();
    }

    private void showUpdateDialog(final UpdateInfo info) {
        String title = getString(R.string.update_title) + " v" + info.versionName;
        String message = info.note == null || info.note.trim().isEmpty()
                ? getString(R.string.update_default_note) : info.note;
        new AlertDialog.Builder(this)
                .setTitle(title)
                .setMessage(message)
                .setCancelable(false)
                .setPositiveButton(R.string.update_now, (d, w) -> {
                    d.dismiss();
                    startDownload(info);
                })
                .setNegativeButton(R.string.update_later, (d, w) -> d.dismiss())
                .show();
    }

    private void startDownload(final UpdateInfo info) {
        progressDialog = new AlertDialog.Builder(this)
                .setTitle(R.string.downloading)
                .setMessage("0%")
                .setCancelable(false)
                .show();

        new Thread(() -> {
            try {
                final File apk = checker.download(info, percent ->
                        main.post(() -> {
                            if (progressDialog != null) {
                                progressDialog.setMessage(percent + "%");
                            }
                        }));
                main.post(() -> {
                    dismissProgress();
                    try {
                        checker.install(apk);
                    } catch (Exception e) {
                        showRetryDialog(R.string.install_fail, e.getMessage(),
                                () -> checker.install(apk));
                    }
                });
            } catch (Exception e) {
                main.post(() -> {
                    dismissProgress();
                    // 下载/校验失败保留旧版本可用，弹窗给原因与重试，不强制退出。
                    showRetryDialog(R.string.download_fail, e.getMessage(), () -> startDownload(info));
                });
            }
        }).start();
    }

    /** 失败弹窗：可重试或取消；取消后停留在当前旧版本。 */
    private void showRetryDialog(int titleRes, String reason, Runnable retry) {
        String msg = reason == null || reason.trim().isEmpty()
                ? getString(titleRes) : getString(titleRes) + "\n" + reason;
        new AlertDialog.Builder(this)
                .setTitle(titleRes)
                .setMessage(msg)
                .setCancelable(true)
                .setPositiveButton(R.string.retry, (d, w) -> {
                    d.dismiss();
                    main.post(retry);
                })
                .setNegativeButton(R.string.cancel, (d, w) -> d.dismiss())
                .show();
    }

    private void dismissProgress() {
        if (progressDialog != null) {
            try {
                progressDialog.dismiss();
            } catch (Exception ignored) {
            }
            progressDialog = null;
        }
    }

    private void toast(int resId) {
        Toast.makeText(this, resId, Toast.LENGTH_SHORT).show();
    }

    private void enterImmersive() {
        View decor = getWindow().getDecorView();
        int flags = View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_FULLSCREEN
                | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY;
        decor.setSystemUiVisibility(flags);
        decor.setOnSystemUiVisibilityChangeListener(visibility -> {
            if ((visibility & View.SYSTEM_UI_FLAG_FULLSCREEN) == 0) {
                decor.setSystemUiVisibility(flags);
            }
        });
    }

    @Override
    public void onBackPressed() {
        if (web != null && web.canGoBack()) {
            web.goBack();
            return;
        }
        // 已在选择页：先给一次确认，避免误触直接把应用结束掉
        showExitDialog();
    }

    private void showExitDialog() {
        if (exitAskShowing) return;
        exitAskShowing = true;

        String ver = versionName();

        AlertDialog d = new AlertDialog.Builder(this)
                .setTitle("结束雪迹")
                .setMessage("要离开这座山了吗？再次打开会回到选择页。" +
                        (ver.isEmpty() ? "" : "\n\n版本 " + ver))
                .setPositiveButton("结束", (dialog, which) -> {
                    exitAskShowing = false;
                    finish();
                })
                .setNegativeButton("继续滑", (dialog, which) -> exitAskShowing = false)
                .setOnCancelListener(dialog -> exitAskShowing = false)
                .create();
        d.show();
    }

    @Override
    protected void onDestroy() {
        if (web != null) {
            web.destroy();
            web = null;
        }
        super.onDestroy();
    }
}

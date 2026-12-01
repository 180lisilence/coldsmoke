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
        ws.setAllowFileAccess(true);
        ws.setAllowContentAccess(true);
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
                view.loadUrl(url);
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

        // 启动后静默自检一次；失败不打扰用户。
        main.postDelayed(() -> checkUpdate(false), 900);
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
                        toast(R.string.install_fail);
                    }
                });
            } catch (Exception e) {
                main.post(() -> {
                    dismissProgress();
                    toast(R.string.download_fail);
                });
            }
        }).start();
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
        } else {
            super.onBackPressed();
        }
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

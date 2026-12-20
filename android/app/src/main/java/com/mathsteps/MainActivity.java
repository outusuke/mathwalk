package com.mathsteps;

import android.app.Activity;
import android.content.ClipData;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.util.Base64;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.TextView;

import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

import java.io.File;
import java.io.FileOutputStream;

public class MainActivity extends Activity {
    private WebView web;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        TextView status = new TextView(this);
        status.setText("Loading MathWalk…");
        status.setTextSize(18);
        status.setPadding(48, 48, 48, 48);
        setContentView(status);
        new Thread(() -> {
            try {
                if (!Python.isStarted()) {
                    Python.start(new AndroidPlatform(this));
                }
                int port = Python.getInstance().getModule("android_main").callAttr("start").toInt();
                runOnUiThread(() -> show(port));
            } catch (Exception e) {
                runOnUiThread(() -> status.setText("Could not start: " + e.getMessage()));
            }
        }).start();
    }

    private void show(int port) {
        web = new WebView(this);
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        if (Build.VERSION.SDK_INT >= 29) {
            settings.setForceDark(WebSettings.FORCE_DARK_AUTO);   // lets the page's own dark colours follow the phone
        }
        web.setWebViewClient(new WebViewClient());
        web.addJavascriptInterface(new Object() {
            @JavascriptInterface
            public void shareImage(String base64) {
                try {
                    File dir = new File(getCacheDir(), "shared");
                    dir.mkdirs();
                    File png = new File(dir, "mathwalk-solution.png");
                    try (FileOutputStream out = new FileOutputStream(png)) {
                        out.write(Base64.decode(base64, Base64.DEFAULT));
                    }
                    Uri uri = Uri.parse("content://com.mathsteps.share/" + png.getName());
                    Intent send = new Intent(Intent.ACTION_SEND);
                    send.setType("image/png");
                    send.putExtra(Intent.EXTRA_STREAM, uri);
                    send.setClipData(ClipData.newRawUri("", uri));
                    send.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                    runOnUiThread(() -> startActivity(Intent.createChooser(send, "Share solution")));
                } catch (Exception ignored) {
                    // nothing to share if the image could not be written
                }
            }
        }, "MathWalkApp");
        setContentView(web);
        web.loadUrl("http://127.0.0.1:" + port + "/");
    }

    @Override
    public void onBackPressed() {
        if (web != null && web.canGoBack()) {
            web.goBack();
        } else {
            super.onBackPressed();
        }
    }
}

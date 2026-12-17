package com.nightcosmos.app;

import android.app.Activity;
import android.content.Intent;
import android.content.res.Configuration;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URI;
import java.nio.charset.StandardCharsets;

/**
 * Night Cosmos - single-activity Android shell around the offline WebView app.
 *
 * The reading app itself (dark cosmic UI, categories, search, night walk,
 * favourites, read progress, font controls) lives in assets/www/index.html.
 * New posts are synced from the public WordPress.com REST API:
 * https://public-api.wordpress.com/wp/v2/sites/nightcosmos.wordpress.com/posts
 */
public class MainActivity extends Activity {

    private static final String START_URL = "file:///android_asset/www/index.html";
    // Paper editorial (light) / quiet night study (dark) — mirrors the web UI.
    private static final String BG_LIGHT = "#FAF8F4";
    private static final String BG_DARK = "#11151E";
    private static final String API_HOST = "public-api.wordpress.com";
    private static final int MAX_RESPONSE_BYTES = 5 * 1024 * 1024;

    private FrameLayout rootView;
    private WebView webView;
    private volatile boolean readerOpen = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        FrameLayout root = new FrameLayout(this);
        boolean systemDark = isSystemNight();
        root.setBackgroundColor(Color.parseColor(systemDark ? BG_DARK : BG_LIGHT));
        rootView = root;

        webView = new WebView(this);
        webView.setBackgroundColor(Color.parseColor(systemDark ? BG_DARK : BG_LIGHT));

        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setDatabaseEnabled(true);
        settings.setAllowFileAccess(true);
        settings.setAllowContentAccess(false);
        settings.setJavaScriptCanOpenWindowsAutomatically(false);
        settings.setSupportMultipleWindows(false);
        settings.setMediaPlaybackRequiresUserGesture(true);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setCacheMode(WebSettings.LOAD_DEFAULT);

        webView.addJavascriptInterface(new AppBridge(), "AndroidBridge");

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                if (uri == null) {
                    return false;
                }
                String scheme = uri.getScheme();
                if ("file".equalsIgnoreCase(scheme)) {
                    return false;
                }
                if ("http".equalsIgnoreCase(scheme)
                        || "https".equalsIgnoreCase(scheme)
                        || "mailto".equalsIgnoreCase(scheme)) {
                    openExternal(uri);
                }
                // Never navigate the WebView away from the bundled app.
                return true;
            }
        });

        root.addView(webView, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT));
        setContentView(root);

        configureSystemBars(root);
        applyShellTheme(systemDark);

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                    android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT,
                    this::handleBack);
        }

        if (savedInstanceState == null) {
            webView.loadUrl(START_URL);
        } else {
            webView.restoreState(savedInstanceState);
        }
    }

    private void configureSystemBars(FrameLayout root) {
        Window window = getWindow();
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            // Android 11+ (and enforced on Android 15 with targetSdk 35):
            // draw behind the system bars and pad the content ourselves.
            window.setDecorFitsSystemWindows(false);
            window.setStatusBarColor(Color.TRANSPARENT);
            window.setNavigationBarColor(Color.TRANSPARENT);
            root.setOnApplyWindowInsetsListener((v, insets) -> {
                Insets bars = insets.getInsets(
                        WindowInsets.Type.systemBars()
                                | WindowInsets.Type.displayCutout()
                                | WindowInsets.Type.ime());
                v.setPadding(bars.left, bars.top, bars.right, bars.bottom);
                return WindowInsets.CONSUMED;
            });
        } else {
            window.setStatusBarColor(Color.parseColor(isSystemNight() ? BG_DARK : BG_LIGHT));
            window.setNavigationBarColor(Color.parseColor(isSystemNight() ? BG_DARK : BG_LIGHT));
        }
    }

    private boolean isSystemNight() {
        int mode = getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK;
        return mode == Configuration.UI_MODE_NIGHT_YES;
    }

    /**
     * Applies the web UI theme to the native shell: window background and the
     * status/navigation bar icon colour (dark icons on paper, light icons on ink).
     */
    private void applyShellTheme(boolean dark) {
        try {
            int color = Color.parseColor(dark ? BG_DARK : BG_LIGHT);
            if (rootView != null) {
                rootView.setBackgroundColor(color);
            }
            if (webView != null) {
                webView.setBackgroundColor(color);
            }
            Window window = getWindow();
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                WindowInsetsController controller = window.getInsetsController();
                if (controller != null) {
                    int mask = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS
                            | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
                    controller.setSystemBarsAppearance(dark ? 0 : mask, mask);
                }
            } else {
                window.setStatusBarColor(color);
                window.setNavigationBarColor(color);
            }
        } catch (Exception ignored) {
            // Never let a theme tweak crash the reader.
        }
    }

    private void handleBack() {
        if (webView == null) {
            finish();
            return;
        }
        if (readerOpen) {
            webView.evaluateJavascript("window.ncCloseReader && window.ncCloseReader();", null);
            return;
        }
        if (webView.canGoBack()) {
            webView.goBack();
            return;
        }
        finish();
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        handleBack();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (webView != null) {
            webView.onResume();
            webView.evaluateJavascript("window.ncRefresh && window.ncRefresh('resume');", null);
        }
    }

    @Override
    protected void onPause() {
        if (webView != null) {
            webView.onPause();
        }
        super.onPause();
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        if (webView != null) {
            webView.saveState(outState);
        }
    }

    @Override
    protected void onDestroy() {
        if (webView != null) {
            webView.removeJavascriptInterface("AndroidBridge");
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }

    private void openExternal(Uri uri) {
        try {
            Intent intent = new Intent(Intent.ACTION_VIEW, uri);
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            startActivity(intent);
        } catch (Exception ignored) {
            // No browser or mail app available to handle the link.
        }
    }

    /** Methods exposed to the bundled web app as window.AndroidBridge. */
    public class AppBridge {

        @JavascriptInterface
        public void setReaderOpen(boolean open) {
            readerOpen = open;
        }

        /** Called by the web UI whenever the reader opens or the theme toggles. */
        @JavascriptInterface
        public void setTheme(final boolean dark) {
            runOnUiThread(() -> applyShellTheme(dark));
        }

        @JavascriptInterface
        public void openExternal(String url) {
            if (url == null) {
                return;
            }
            runOnUiThread(() -> {
                try {
                    MainActivity.this.openExternal(Uri.parse(url));
                } catch (Exception ignored) {
                }
            });
        }

        /**
         * Fetches the public WordPress.com posts JSON on a background bridge
         * thread so the WebView never has to deal with CORS for list queries.
         * Only the public WordPress API host is allowed.
         */
        @JavascriptInterface
        public String fetchWordPressPosts(String url) {
            HttpURLConnection conn = null;
            try {
                URI uri = URI.create(url);
                if (!"https".equalsIgnoreCase(uri.getScheme())
                        || !API_HOST.equalsIgnoreCase(uri.getHost())) {
                    return "";
                }
                conn = (HttpURLConnection) uri.toURL().openConnection();
                conn.setConnectTimeout(10000);
                conn.setReadTimeout(15000);
                conn.setRequestMethod("GET");
                conn.setRequestProperty("Accept", "application/json");
                conn.setRequestProperty("User-Agent",
                        "NightCosmosAndroid/1.0 (https://nightcosmos.wordpress.com)");
                if (conn.getResponseCode() != HttpURLConnection.HTTP_OK) {
                    return "";
                }
                try (InputStream in = conn.getInputStream();
                     ByteArrayOutputStream out = new ByteArrayOutputStream()) {
                    byte[] buffer = new byte[8192];
                    int read;
                    while ((read = in.read(buffer)) != -1) {
                        out.write(buffer, 0, read);
                        if (out.size() > MAX_RESPONSE_BYTES) {
                            break;
                        }
                    }
                    return out.toString(StandardCharsets.UTF_8.name());
                }
            } catch (Exception e) {
                return "";
            } finally {
                if (conn != null) {
                    conn.disconnect();
                }
            }
        }
    }
}

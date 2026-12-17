# Keep every method annotated with @JavascriptInterface (WebView bridge).
-keepclassmembers class com.nightcosmos.app.MainActivity$AppBridge {
    @android.webkit.JavascriptInterface <methods>;
}
-keep class com.nightcosmos.app.MainActivity$AppBridge { *; }

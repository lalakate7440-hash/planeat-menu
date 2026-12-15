package com.planeat.menu;

import android.annotation.SuppressLint;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import androidx.activity.OnBackPressedCallback;
import androidx.annotation.NonNull;
import androidx.appcompat.app.AppCompatActivity;

/**
 * 오늘의 식단 — 수원 사내식당 메뉴 앱.
 *
 * GitHub Pages 에 배포된 웹앱(https://lalakate7440-hash.github.io/planeat-menu/)을
 * 전체 화면 WebView 로 감싼 껍데기입니다. 별점·픽은 페이지의 localStorage 에
 * 저장되므로 domStorageEnabled 를 반드시 켜 두어야 합니다.
 */
public class MainActivity extends AppCompatActivity {

    private static final String SITE_URL = "https://lalakate7440-hash.github.io/planeat-menu/";
    private static final String SITE_HOST = "lalakate7440-hash.github.io";

    private WebView webView;

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        webView = new WebView(this);
        webView.setBackgroundColor(Color.TRANSPARENT);
        setContentView(webView);

        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);      // 앱 로직 동작에 필수
        settings.setDomStorageEnabled(true);      // 별점/픽 localStorage 저장에 필수
        settings.setLoadWithOverviewMode(true);
        settings.setUseWideViewPort(true);
        settings.setJavaScriptCanOpenWindowsAutomatically(false);
        settings.setSupportMultipleWindows(false);
        settings.setBuiltInZoomControls(false);
        settings.setDisplayZoomControls(false);
        settings.setTextZoom(100);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setCacheMode(WebSettings.LOAD_DEFAULT);
        if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.O) {
            settings.setSafeBrowsingEnabled(true);
        }

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                String host = uri.getHost();
                if (host != null && host.equalsIgnoreCase(SITE_HOST)) {
                    return false; // 앱 안에서 계속 엽니다
                }
                openExternally(uri);
                return true;
            }

            @Override
            @SuppressWarnings("deprecation")
            public boolean shouldOverrideUrlLoading(WebView view, String url) {
                Uri uri = Uri.parse(url);
                String host = uri.getHost();
                if (host != null && host.equalsIgnoreCase(SITE_HOST)) {
                    return false;
                }
                openExternally(uri);
                return true;
            }

            @Override
            public void onReceivedError(@NonNull WebView view, @NonNull WebResourceRequest request,
                                        @NonNull WebResourceError error) {
                super.onReceivedError(view, request, error);
                if (request.isForMainFrame()) {
                    showOfflinePage();
                }
            }
        });

        // 뒤로가기: 페이지 히스토리가 있으면 뒤로, 없으면 앱 종료
        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {
            @Override
            public void handleOnBackPressed() {
                if (webView != null && webView.canGoBack()) {
                    webView.goBack();
                } else {
                    setEnabled(false);
                    getOnBackPressedDispatcher().onBackPressed();
                }
            }
        });

        if (savedInstanceState != null) {
            webView.restoreState(savedInstanceState);
        } else {
            webView.loadUrl(SITE_URL);
        }
    }

    private void openExternally(Uri uri) {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, uri));
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, R.string.no_browser, Toast.LENGTH_SHORT).show();
        }
    }

    private void showOfflinePage() {
        if (webView == null) {
            return;
        }
        String html = "<!DOCTYPE html><html lang=\"ko\"><head><meta charset=\"utf-8\">"
                + "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
                + "<style>"
                + "body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;"
                + "font-family:-apple-system,sans-serif;background:#f8f6f0;color:#221f1d;text-align:center;padding:24px}"
                + "@media (prefers-color-scheme: dark){body{background:#151413;color:#f4eee7}"
                + "a{background:#4299e1}}"
                + "a{display:inline-block;margin-top:16px;padding:10px 18px;border-radius:10px;"
                + "background:#2b6cb0;color:#fff;text-decoration:none;font-weight:700}"
                + "</style></head><body><div><h1 style=\"font-size:18px\">식단을 불러오지 못했어요</h1>"
                + "<p style=\"color:#786f65;font-size:14px\">인터넷 연결을 확인한 뒤 다시 시도해 주세요.</p>"
                + "<a href=\"" + SITE_URL + "\">다시 시도</a></div></body></html>";
        webView.loadDataWithBaseURL(SITE_URL, html, "text/html", "UTF-8", null);
    }

    @Override
    protected void onSaveInstanceState(@NonNull Bundle outState) {
        super.onSaveInstanceState(outState);
        if (webView != null) {
            webView.saveState(outState);
        }
    }

    @Override
    protected void onDestroy() {
        if (webView != null) {
            webView.setWebViewClient(null);
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }
}

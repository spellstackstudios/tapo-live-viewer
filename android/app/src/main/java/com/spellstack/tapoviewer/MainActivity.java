package com.spellstack.tapoviewer;

import android.app.Activity;
import android.os.Bundle;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.EditText;
import android.widget.Button;
import android.widget.LinearLayout;
import android.content.SharedPreferences;

public class MainActivity extends Activity {
    WebView webView;
    EditText ipInput;
    SharedPreferences prefs;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        prefs = getSharedPreferences("tapo", MODE_PRIVATE);
        String saved = prefs.getString("url", "http://192.168.1.100:5000");

        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);

        ipInput = new EditText(this);
        ipInput.setText(saved);
        ipInput.setHint("http://192.168.1.100:5000");

        Button go = new Button(this);
        go.setText("Connect");
        go.setOnClickListener(v -> {
            String url = ipInput.getText().toString().trim();
            if (!url.startsWith("http")) url = "http://" + url;
            prefs.edit().putString("url", url).apply();
            webView.loadUrl(url);
        });

        webView = new WebView(this);
        webView.getSettings().setJavaScriptEnabled(true);
        webView.getSettings().setDomStorageEnabled(true);
        webView.setWebViewClient(new WebViewClient());

        layout.addView(ipInput);
        layout.addView(go);
        layout.addView(webView, new LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT,
            LinearLayout.LayoutParams.MATCH_PARENT, 1));

        setContentView(layout);
        webView.loadUrl(saved);
    }
}

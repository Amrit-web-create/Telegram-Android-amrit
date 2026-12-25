package com.commercehub.app;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.telegram.ui.LaunchActivity;

public class HubActivity extends Activity {

    // Apni books ke naam yahan badlo
    private static final String[] BOOKS = {
            "Accountancy", "Business Studies", "Economics", "Marketing"
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.WHITE);
        root.setFitsSystemWindows(true);
        root.setPadding(dp(16), dp(16), dp(16), dp(16));

        root.addView(text("Commerce Hub", 26));

        LinearLayout list = new LinearLayout(this);
        list.setOrientation(LinearLayout.VERTICAL);
        for (String book : BOOKS) {
            TextView card = text("\uD83D\uDCD6  " + book, 18);
            card.setPadding(dp(20), dp(28), dp(20), dp(28));
            GradientDrawable background = new GradientDrawable();
            background.setColor(Color.rgb(242, 242, 242));
            background.setCornerRadius(dp(16));
            card.setBackground(background);
            LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(-1, -2);
            params.topMargin = dp(12);
            list.addView(card, params);
        }
        ScrollView scroll = new ScrollView(this);
        scroll.addView(list);
        root.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));

        Button open = new Button(this);
        open.setText("Open");
        open.setOnClickListener(v -> startActivity(new Intent(this, LaunchActivity.class)));
        root.addView(open, new LinearLayout.LayoutParams(-1, dp(56)));

        setContentView(root);
    }

    private TextView text(String value, int size) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextSize(size);
        view.setTextColor(Color.BLACK);
        view.setTypeface(Typeface.DEFAULT_BOLD);
        view.setGravity(Gravity.CENTER_VERTICAL);
        return view;
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }
}

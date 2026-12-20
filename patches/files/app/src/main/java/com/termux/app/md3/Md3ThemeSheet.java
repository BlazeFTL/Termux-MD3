package com.termux.app.md3;

import android.app.Activity;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import com.google.android.material.bottomsheet.BottomSheetBehavior;
import com.google.android.material.bottomsheet.BottomSheetDialog;
import com.termux.R;

import java.util.ArrayList;

/** Bottom sheet with one preview tile per color theme. */
public final class Md3ThemeSheet {

    private static final int COLUMNS = 3;

    private Md3ThemeSheet() {
    }

    public static void show(final Activity activity) {
        final float dp = activity.getResources().getDisplayMetrics().density;
        final BottomSheetDialog dialog = new BottomSheetDialog(activity);
        View root = LayoutInflater.from(activity).inflate(R.layout.md3_sheet_theme, null, false);
        LinearLayout grid = root.findViewById(R.id.md3_theme_grid);

        ArrayList<Md3Theme.Info> themes = Md3Theme.list(activity);
        String current = Md3Theme.currentId();
        LinearLayout row = null;
        for (int i = 0; i < themes.size(); i++) {
            if (i % COLUMNS == 0) {
                row = new LinearLayout(activity);
                row.setOrientation(LinearLayout.HORIZONTAL);
                grid.addView(row, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
            }
            row.addView(tile(activity, dp, themes.get(i), themes.get(i).id.equals(current), dialog));
        }
        // Keep the last row aligned with the others.
        int rest = themes.size() % COLUMNS;
        if (rest != 0 && row != null) {
            for (int i = rest; i < COLUMNS; i++) {
                View pad = new View(activity);
                row.addView(pad, new LinearLayout.LayoutParams(0, 1, 1f));
            }
        }

        dialog.setContentView(root);
        dialog.show();
        dialog.getBehavior().setState(BottomSheetBehavior.STATE_EXPANDED);
    }

    private static View tile(final Activity activity, float dp, final Md3Theme.Info info, boolean selected, final BottomSheetDialog dialog) {
        final int surface = Md3Theme.styleColor(activity, info.style, com.google.android.material.R.attr.colorSurface, 0xFFF8F5F2);
        final int primary = Md3Theme.styleColor(activity, info.style, com.google.android.material.R.attr.colorPrimary, 0xFFD93D60);
        final int onPrimary = Md3Theme.styleColor(activity, info.style, com.google.android.material.R.attr.colorOnPrimary, 0xFFFFFFFF);
        final int container = Md3Theme.styleColor(activity, info.style, com.google.android.material.R.attr.colorPrimaryContainer, 0xFFFFE2E8);
        final int onSurface = Md3Theme.styleColor(activity, info.style, com.google.android.material.R.attr.colorOnSurface, 0xFF231F1C);
        final int outline = Md3Theme.styleColor(activity, info.style, com.google.android.material.R.attr.colorOutlineVariant, 0xFFE4DDD7);
        final int lowest = Md3Theme.styleColor(activity, info.style, com.google.android.material.R.attr.colorSurfaceContainerLowest, 0xFFFFFFFF);

        FrameLayout tile = new FrameLayout(activity);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(surface);
        bg.setCornerRadius(20 * dp);
        bg.setStroke(Math.round(selected ? 2.5f * dp : dp), selected ? primary : outline);
        tile.setBackground(bg);
        tile.setClickable(true);
        tile.setContentDescription(info.name);

        // Mini preview: accent dot, tonal pill, text card.
        View dot = new View(activity);
        GradientDrawable dotBg = new GradientDrawable();
        dotBg.setShape(GradientDrawable.OVAL);
        dotBg.setColor(primary);
        dot.setBackground(dotBg);
        FrameLayout.LayoutParams dotLp = new FrameLayout.LayoutParams(Math.round(26 * dp), Math.round(26 * dp), Gravity.TOP | Gravity.START);
        dotLp.setMargins(Math.round(14 * dp), Math.round(14 * dp), 0, 0);
        tile.addView(dot, dotLp);

        View pill = new View(activity);
        GradientDrawable pillBg = new GradientDrawable();
        pillBg.setColor(container);
        pillBg.setCornerRadius(8 * dp);
        pill.setBackground(pillBg);
        FrameLayout.LayoutParams pillLp = new FrameLayout.LayoutParams(Math.round(34 * dp), Math.round(12 * dp), Gravity.TOP | Gravity.START);
        pillLp.setMargins(Math.round(46 * dp), Math.round(21 * dp), 0, 0);
        tile.addView(pill, pillLp);

        View card = new View(activity);
        GradientDrawable cardBg = new GradientDrawable();
        cardBg.setColor(lowest);
        cardBg.setCornerRadius(8 * dp);
        cardBg.setStroke(Math.round(dp), outline);
        card.setBackground(cardBg);
        FrameLayout.LayoutParams cardLp = new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, Math.round(16 * dp), Gravity.TOP | Gravity.START);
        cardLp.setMargins(Math.round(14 * dp), Math.round(48 * dp), Math.round(14 * dp), 0);
        tile.addView(card, cardLp);

        TextView name = new TextView(activity);
        name.setText(info.name);
        name.setTextColor(onSurface);
        name.setTextSize(13f);
        name.setSingleLine(true);
        name.setTypeface(name.getTypeface(), android.graphics.Typeface.BOLD);
        FrameLayout.LayoutParams nameLp = new FrameLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT, Gravity.BOTTOM | Gravity.START);
        nameLp.setMargins(Math.round(14 * dp), 0, 0, Math.round(10 * dp));
        tile.addView(name, nameLp);

        if (selected) {
            ImageView check = new ImageView(activity);
            GradientDrawable checkBg = new GradientDrawable();
            checkBg.setShape(GradientDrawable.OVAL);
            checkBg.setColor(primary);
            check.setBackground(checkBg);
            check.setImageResource(R.drawable.ic_md3m_check);
            check.setColorFilter(onPrimary);
            int pad = Math.round(3 * dp);
            check.setPadding(pad, pad, pad, pad);
            FrameLayout.LayoutParams checkLp = new FrameLayout.LayoutParams(Math.round(22 * dp), Math.round(22 * dp), Gravity.BOTTOM | Gravity.END);
            checkLp.setMargins(0, 0, Math.round(10 * dp), Math.round(10 * dp));
            tile.addView(check, checkLp);
        }

        tile.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                dialog.dismiss();
                Md3Theme.set(activity, info.id);
            }
        });

        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, Math.round(104 * dp), 1f);
        lp.setMargins(Math.round(4 * dp), Math.round(4 * dp), Math.round(4 * dp), Math.round(4 * dp));
        tile.setLayoutParams(lp);
        return tile;
    }
}

package com.termux.app.md3;

import android.app.Activity;
import android.content.Context;
import android.content.res.Resources;
import android.os.Build;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowManager;

import androidx.core.graphics.ColorUtils;
import androidx.core.view.DisplayCutoutCompat;
import androidx.core.view.WindowInsetsCompat;

import com.termux.R;
import com.termux.view.TerminalRenderer;

/** Applies the MD3 card style, terminal padding and display cutout handling. */
public final class Md3Ui {

    private Md3Ui() {
    }

    public static void init(Context context) {
        Resources r = context.getResources();
        TerminalRenderer.sCardsEnabled = true;
        TerminalRenderer.sCardMargin = r.getDimension(R.dimen.md3_card_margin);
        int pad = Math.round(TerminalRenderer.sCardMargin + r.getDimension(R.dimen.md3_card_padding));
        TerminalRenderer.sPadLeft = pad;
        TerminalRenderer.sCopySize = r.getDimension(R.dimen.md3_copy_size);
        TerminalRenderer.sPadRight = Math.round(TerminalRenderer.sCardMargin + TerminalRenderer.sCopySize
            + r.getDimension(R.dimen.md3_copy_gutter));
        TerminalRenderer.sCardRadius = r.getDimension(R.dimen.md3_card_radius);
        TerminalRenderer.sCardGap = r.getDimension(R.dimen.md3_card_gap);
        TerminalRenderer.sCardExt = r.getDimension(R.dimen.md3_card_ext);
        TerminalRenderer.sCardStroke = r.getDimension(R.dimen.md3_card_stroke);
        TerminalRenderer.sPadTop = Math.round(r.getDimension(R.dimen.md3_pad_top));
        TerminalRenderer.sLineExtra = Math.round(r.getDimension(R.dimen.md3_line_extra));

        // Colors come from the active theme overlay (see Md3Theme).
        int surface = Md3Theme.color(context, com.google.android.material.R.attr.colorSurface);
        int primary = Md3Theme.color(context, com.google.android.material.R.attr.colorPrimary);
        TerminalRenderer.sPageColor = surface;
        TerminalRenderer.sCopyIcon = Md3Theme.color(context, com.google.android.material.R.attr.colorOnSurfaceVariant);
        TerminalRenderer.sCopyTint = Md3Theme.color(context, com.google.android.material.R.attr.colorOnSurface);
        TerminalRenderer.sCmdFill = Md3Theme.color(context, com.google.android.material.R.attr.colorPrimaryContainer);
        TerminalRenderer.sCmdStroke = 0;
        TerminalRenderer.sOutFill = Md3Theme.color(context, com.google.android.material.R.attr.colorSurfaceContainerLowest);
        TerminalRenderer.sOutStroke = Md3Theme.color(context, com.google.android.material.R.attr.colorOutlineVariant);
        TerminalRenderer.sErrStroke = Md3Theme.color(context, com.google.android.material.R.attr.colorError);
        TerminalRenderer.sSelFill = ColorUtils.compositeColors(ColorUtils.setAlphaComponent(primary, 90), surface);
        TerminalRenderer.sSelText = Md3Theme.color(context, com.google.android.material.R.attr.colorOnSurface);

        // Draw behind the camera cutout (page colour fills it); content is padded away from it in applyCutout().
        if (context instanceof Activity && Build.VERSION.SDK_INT >= 28) {
            Activity a = (Activity) context;
            WindowManager.LayoutParams lp = a.getWindow().getAttributes();
            lp.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            a.getWindow().setAttributes(lp);
        }
    }

    /**
     * Called from the root view's insets listener after the default fitsSystemWindows padding is applied.
     * Pads the content so text never sits under a notch / punch-hole (portrait, landscape, fullscreen).
     */
    public static void applyCutout(View root, WindowInsets insets) {
        View content = root.findViewById(R.id.activity_termux_root_relative_layout);
        if (content == null) return;
        int l = 0;
        int t = 0;
        int r = 0;
        DisplayCutoutCompat cutout = WindowInsetsCompat.toWindowInsetsCompat(insets).getDisplayCutout();
        if (cutout != null) {
            l = Math.max(0, cutout.getSafeInsetLeft() - root.getPaddingLeft());
            t = Math.max(0, cutout.getSafeInsetTop() - root.getPaddingTop());
            r = Math.max(0, cutout.getSafeInsetRight() - root.getPaddingRight());
        }
        content.setPadding(l, t, r, 0);
    }
}

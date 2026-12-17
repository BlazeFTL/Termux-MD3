package com.termux.app.md3;

import android.content.Context;
import android.graphics.Typeface;

public final class Md3Fonts {

    private static Typeface sRegular;

    private Md3Fonts() {
    }

    public static synchronized Typeface regular(Context context) {
        if (sRegular == null) {
            try {
                sRegular = Typeface.createFromAsset(context.getApplicationContext().getAssets(), "fonts/JetBrainsMono-Regular.ttf");
            } catch (Throwable t) {
                sRegular = Typeface.MONOSPACE;
            }
        }
        return sRegular;
    }
}

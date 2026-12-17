package com.termux.app.md3;

import android.content.Context;
import android.content.res.Resources;

import androidx.core.content.ContextCompat;

import com.termux.R;
import com.termux.view.TerminalRenderer;

/** Applies the MD3 card style and terminal padding to the (static) renderer configuration. */
public final class Md3Ui {

    private Md3Ui() {
    }

    public static void init(Context context) {
        Resources r = context.getResources();
        TerminalRenderer.sCardsEnabled = true;
        TerminalRenderer.sCardMargin = r.getDimension(R.dimen.md3_card_margin);
        int pad = Math.round(TerminalRenderer.sCardMargin + r.getDimension(R.dimen.md3_card_padding));
        TerminalRenderer.sPadLeft = pad;
        TerminalRenderer.sPadRight = pad;
        TerminalRenderer.sCardRadius = r.getDimension(R.dimen.md3_card_radius);
        TerminalRenderer.sCardGap = r.getDimension(R.dimen.md3_card_gap);
        TerminalRenderer.sCardExt = r.getDimension(R.dimen.md3_card_ext);
        TerminalRenderer.sCardStroke = r.getDimension(R.dimen.md3_card_stroke);
        TerminalRenderer.sCmdFill = ContextCompat.getColor(context, R.color.md3_primary_container);
        TerminalRenderer.sCmdStroke = 0;
        TerminalRenderer.sOutFill = ContextCompat.getColor(context, R.color.md3_surface_lowest);
        TerminalRenderer.sOutStroke = ContextCompat.getColor(context, R.color.md3_outline_variant);
        TerminalRenderer.sErrStroke = ContextCompat.getColor(context, R.color.md3_error);
    }
}

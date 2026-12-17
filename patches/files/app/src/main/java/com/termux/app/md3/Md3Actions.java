package com.termux.app.md3;

import android.widget.Toast;

import com.termux.R;
import com.termux.app.TermuxActivity;
import com.termux.terminal.TerminalSession;

public final class Md3Actions {

    private Md3Actions() {
    }

    /** Extra keys with these names are handled here: HISTORY, COPYOUT, SETUP. */
    public static boolean handleExtraKey(TermuxActivity activity, String key) {
        if ("HISTORY".equals(key)) {
            Md3History.show(activity);
            return true;
        }
        if ("COPYOUT".equals(key)) {
            copyLastOutput(activity);
            return true;
        }
        if ("SETUP".equals(key)) {
            Md3SetupSheet.show(activity);
            return true;
        }
        return false;
    }

    public static void copyLastOutput(TermuxActivity activity) {
        TerminalSession session = activity.getCurrentSession();
        String text = null;
        if (session != null && session.getEmulator() != null) text = session.getEmulator().getLastOutputText();
        if (text == null || text.isEmpty()) {
            Toast.makeText(activity, R.string.md3_no_output, Toast.LENGTH_SHORT).show();
            return;
        }
        Md3History.copy(activity, text, activity.getString(R.string.md3_output_copied));
    }
}

package com.termux.app.md3;

import android.content.Intent;
import android.widget.Toast;

import com.termux.R;
import com.termux.app.TermuxActivity;
import com.termux.terminal.TerminalSession;

public final class Md3Actions {

    private Md3Actions() {
    }

    /** Extra keys with these names are handled here: HISTORY, COPYOUT, SETUP, STOP, CLEAR, RERUN, PASTE, DRAWER. */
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
        if ("STOP".equals(key)) {
            send(activity, "\u0003");
            return true;
        }
        if ("CLEAR".equals(key)) {
            send(activity, "\f");
            return true;
        }
        if ("RERUN".equals(key)) {
            rerunLast(activity);
            return true;
        }
        if ("PASTE".equals(key)) {
            TerminalSession session = activity.getCurrentSession();
            if (session != null) session.onPasteTextFromClipboard();
            return true;
        }
        if ("DRAWER".equals(key)) {
            activity.getDrawer().openDrawer(android.view.Gravity.START);
            return true;
        }
        return false;
    }

    private static void send(TermuxActivity activity, String data) {
        TerminalSession session = activity.getCurrentSession();
        if (session != null) session.write(data);
    }

    public static void rerunLast(TermuxActivity activity) {
        TerminalSession session = activity.getCurrentSession();
        if (session == null || session.getEmulator() == null) return;
        if (!session.getEmulator().areBlocksEnabled()) {
            // No shell integration: use the shell's own history (Up, Enter).
            session.write("\033[A\r");
            return;
        }
        String last = Md3History.last();
        if (last == null) {
            Toast.makeText(activity, R.string.md3_no_command, Toast.LENGTH_SHORT).show();
            return;
        }
        Md3History.fill(activity, last, true);
    }

    public static void shareLastOutput(TermuxActivity activity) {
        TerminalSession session = activity.getCurrentSession();
        String text = null;
        if (session != null && session.getEmulator() != null) text = session.getEmulator().getLastOutputText();
        if (text == null || text.isEmpty()) {
            Toast.makeText(activity, R.string.md3_no_output, Toast.LENGTH_SHORT).show();
            return;
        }
        Intent send = new Intent(Intent.ACTION_SEND);
        send.setType("text/plain");
        send.putExtra(Intent.EXTRA_TEXT, text);
        activity.startActivity(Intent.createChooser(send, null));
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

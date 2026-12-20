package com.termux.app.md3;

import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.drawable.Drawable;
import android.os.Handler;
import android.os.Looper;
import android.text.Editable;
import android.text.TextWatcher;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.KeyCharacterMap;
import android.view.KeyEvent;
import android.view.Menu;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.ImageButton;
import android.widget.LinearLayout;
import android.widget.PopupMenu;
import android.widget.TextView;
import android.widget.Toast;

import androidx.core.content.ContextCompat;
import androidx.viewpager.widget.ViewPager;

import com.termux.R;
import com.termux.app.TermuxActivity;
import com.termux.shared.termux.TermuxConstants;
import com.termux.shared.view.KeyboardUtils;
import com.termux.terminal.TerminalEmulator;
import com.termux.terminal.TerminalSession;
import com.termux.view.TerminalRenderer;
import com.termux.view.TerminalView;

import java.io.File;
import java.util.ArrayList;
import java.util.List;

/**
 * Chat-style input box at the bottom of the screen.
 *
 * Type or paste, edit freely, then press Send. The terminal itself only shows cards (command, output).
 * Above the box: one scrolling strip with Tab completion, cursor keys and symbols. The keyboard button opens a
 * second strip with control keys (Ctrl+C / D / Z), text editing and quick actions.
 * Full-screen programs (vim, nano, htop) and "Direct input" hand the keyboard back to the terminal view,
 * which then shows the terminal key panel.
 */
public final class Md3Composer {

    private static final String[] SYMBOLS = {
        "/", "~", "-", "|", ">", "$", "&", "*", ".", "_", "\"", "'", "\\", ";", "=",
        "(", ")", "[", "]", "{", "}", "<", "#", "@", "!", "%", "^", "`", "?", ":", ","
    };

    private static final int MENU_HISTORY = 1;
    private static final int MENU_COPY_OUTPUT = 2;
    private static final int MENU_RERUN = 3;
    private static final int MENU_CLEAR = 4;
    private static final int MENU_DIRECT = 5;
    private static final int MENU_SETUP = 6;

    private static Md3Composer sCurrent;
    /** True while the composer (not the terminal view) receives typed text. */
    private static boolean sOwnsInput = false;

    private final TermuxActivity mActivity;
    private final View mRoot;
    private final View mActionsScroll;
    private final View mRunningScroll;
    private final SharedPreferences mPrefs;
    private final EditText mEdit;
    private final View mStop;
    private final ImageButton mKeysButton;
    private final Handler mHandler = new Handler(Looper.getMainLooper());
    private final float mDp;

    private boolean mDirect = false;
    private boolean mKeysWanted = false;
    private static final String PREFS = "md3_composer";
    private static final String PREF_KEYS = "keys_strip";
    private boolean mRefreshPending = false;
    private boolean mSettingText = false;
    private boolean mFirstRefresh = true;
    private int mHistPos = -1;
    private String mDraft = "";

    private final Runnable mRefreshRunnable = new Runnable() {
        @Override
        public void run() {
            refresh();
        }
    };

    private Md3Composer(TermuxActivity activity, View root, EditText edit) {
        mActivity = activity;
        mRoot = root;
        mEdit = edit;
        mDp = activity.getResources().getDisplayMetrics().density;
        mActionsScroll = root.findViewById(R.id.md3_actions_scroll);
        mRunningScroll = root.findViewById(R.id.md3_running_scroll);
        mPrefs = activity.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        mKeysWanted = mPrefs.getBoolean(PREF_KEYS, false);
        mStop = root.findViewById(R.id.md3_btn_stop);
        mKeysButton = root.findViewById(R.id.md3_btn_keys);

        mEdit.setTypeface(Md3Fonts.regular(activity));
        mEdit.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15f);

        buildTypingStrip((LinearLayout) root.findViewById(R.id.md3_symbol_row));
        buildActionStrip((LinearLayout) root.findViewById(R.id.md3_actions_row));
        buildRunningStrip((LinearLayout) root.findViewById(R.id.md3_running_row));
        bindButtons();

        mEdit.addTextChangedListener(new TextWatcher() {
            @Override
            public void beforeTextChanged(CharSequence s, int start, int count, int after) {
            }

            @Override
            public void onTextChanged(CharSequence s, int start, int before, int count) {
            }

            @Override
            public void afterTextChanged(Editable s) {
                if (!mSettingText) mHistPos = -1;
            }
        });
        // Hardware keyboard: Enter sends, Shift+Enter inserts a new line. Soft keyboards keep Enter = new line.
        mEdit.setOnKeyListener(new View.OnKeyListener() {
            @Override
            public boolean onKey(View v, int keyCode, KeyEvent event) {
                if (keyCode != KeyEvent.KEYCODE_ENTER) return false;
                if (event.getDeviceId() == KeyCharacterMap.VIRTUAL_KEYBOARD || event.isShiftPressed()) return false;
                if (event.getAction() == KeyEvent.ACTION_DOWN) send();
                return true;
            }
        });
    }

    // ------------------------------------------------------------------------------------------
    // Static entry points (called from patched Termux classes)
    // ------------------------------------------------------------------------------------------

    public static void attach(TermuxActivity activity) {
        View root = activity.findViewById(R.id.md3_composer_root);
        View edit = activity.findViewById(R.id.terminal_toolbar_text_input);
        if (root == null || !(edit instanceof EditText)) {
            sCurrent = null;
            sOwnsInput = false;
            TerminalRenderer.sHideIdlePrompt = false;
            return;
        }
        final Md3Composer c = new Md3Composer(activity, root, (EditText) edit);
        sCurrent = c;
        sOwnsInput = true;
        TerminalRenderer.sHideIdlePrompt = true;
        TerminalEmulator.sEditListener = new TerminalEmulator.EditListener() {
            @Override
            public void onEditCommand(String command) {
                c.setTextAndFocus(command);
            }
        };
        c.scheduleRefresh();
    }

    /** True when typed text goes to the composer. */
    public static boolean isActive() {
        return sOwnsInput && sCurrent != null;
    }

    /** True when the composer of this activity owns typing (terminal focus must not open or close the keyboard). */
    public static boolean ownsInput(TermuxActivity activity) {
        Md3Composer c = sCurrent;
        return c != null && c.mActivity == activity && sOwnsInput;
    }

    /**
     * Tap on the terminal output. With the composer active this only closes the keyboard (like tapping the chat
     * in a messaging app) and keeps typing routed to the box. Returns false when the composer is not active.
     */
    public static boolean onTerminalTap(TermuxActivity activity) {
        if (!ownsInput(activity)) return false;
        Md3Composer c = sCurrent;
        c.mEdit.requestFocus();
        KeyboardUtils.hideSoftKeyboard(activity, c.mEdit);
        return true;
    }

    /** Text selection started / ended in the terminal. */
    public static void onCopyMode(TermuxActivity activity, boolean copyMode) {
        if (copyMode || !ownsInput(activity)) return;
        // Selection is over: typing goes to the box again. The keyboard stays as it was.
        sCurrent.mEdit.requestFocus();
    }

    /** Terminal state changed (output, session switch). Cheap; the UI update is debounced. */
    public static void onTerminalChanged() {
        Md3Composer c = sCurrent;
        if (c != null) c.scheduleRefresh();
    }

    /** Replacement for KeyboardUtils.showSoftKeyboard(activity, terminalView). */
    public static void showSoftKeyboard(TermuxActivity activity) {
        Md3Composer c = sCurrent;
        if (c != null && c.mActivity == activity && sOwnsInput) {
            c.focusAndShowKeyboard();
        } else {
            KeyboardUtils.showSoftKeyboard(activity, activity.getTerminalView());
        }
    }

    /** Put a command into the box for editing (card long-press, history). */
    public static void edit(String command) {
        Md3Composer c = sCurrent;
        if (c != null) c.setTextAndFocus(command);
    }

    // ------------------------------------------------------------------------------------------
    // UI state
    // ------------------------------------------------------------------------------------------

    private void scheduleRefresh() {
        if (mRefreshPending) return;
        mRefreshPending = true;
        mHandler.postDelayed(mRefreshRunnable, 60);
    }

    private void refresh() {
        mRefreshPending = false;
        TerminalSession session = mActivity.getCurrentSession();
        TerminalEmulator emulator = session == null ? null : session.getEmulator();
        boolean tui = emulator != null && emulator.isAlternateBufferActive();
        boolean running = emulator != null && emulator.areBlocksEnabled() && !emulator.isAtPrompt();
        boolean showComposer = !mDirect && !tui;
        boolean ownedBefore = sOwnsInput;

        sOwnsInput = showComposer;
        TerminalRenderer.sHideIdlePrompt = showComposer;
        mRoot.setVisibility(showComposer ? View.VISIBLE : View.GONE);
        mStop.setVisibility(showComposer && running ? View.VISIBLE : View.GONE);
        mKeysButton.setActivated(mKeysWanted);
        mActionsScroll.setVisibility(showComposer && mKeysWanted ? View.VISIBLE : View.GONE);
        mRunningScroll.setVisibility(showComposer && running ? View.VISIBLE : View.GONE);

        // The terminal key panel (Esc, Ctrl, arrows ...) only makes sense when the terminal itself takes the keys.
        ViewPager pager = mActivity.getTerminalToolbarViewPager();
        if (pager != null) {
            pager.setVisibility(tui || mDirect ? View.VISIBLE : View.GONE);
        }

        TerminalView terminalView = mActivity.getTerminalView();
        if (ownedBefore != showComposer && !mFirstRefresh) {
            if (showComposer) {
                focusAndShowKeyboard();
            } else {
                terminalView.requestFocus();
                showTerminalKeyboard(terminalView);
            }
        }
        mFirstRefresh = false;
        terminalView.invalidate();
    }

    private void showTerminalKeyboard(final TerminalView terminalView) {
        terminalView.post(new Runnable() {
            @Override
            public void run() {
                KeyboardUtils.showSoftKeyboard(mActivity, terminalView);
            }
        });
    }

    private void focusAndShowKeyboard() {
        mEdit.requestFocus();
        mEdit.post(new Runnable() {
            @Override
            public void run() {
                KeyboardUtils.showSoftKeyboard(mActivity, mEdit);
            }
        });
    }

    // ------------------------------------------------------------------------------------------
    // Text handling
    // ------------------------------------------------------------------------------------------

    private void setText(String text) {
        mSettingText = true;
        mEdit.setText(text);
        mEdit.setSelection(mEdit.getText().length());
        mSettingText = false;
    }

    private void setTextAndFocus(String text) {
        mHistPos = -1;
        setText(text == null ? "" : text);
        focusAndShowKeyboard();
    }

    private void insert(String s) {
        int a = Math.max(0, mEdit.getSelectionStart());
        int b = Math.max(0, mEdit.getSelectionEnd());
        int from = Math.min(a, b);
        int to = Math.max(a, b);
        mEdit.getText().replace(from, to, s);
        mEdit.setSelection(from + s.length());
    }

    private void moveCaret(int delta) {
        int len = mEdit.getText().length();
        int pos = Math.max(0, mEdit.getSelectionEnd()) + delta;
        mEdit.setSelection(Math.max(0, Math.min(len, pos)));
    }

    private void caretTo(boolean end) {
        mEdit.setSelection(end ? mEdit.getText().length() : 0);
    }

    private void pasteFromClipboard() {
        ClipboardManager cm = (ClipboardManager) mActivity.getSystemService(Context.CLIPBOARD_SERVICE);
        ClipData data = cm == null ? null : cm.getPrimaryClip();
        if (data == null || data.getItemCount() == 0) {
            Toast.makeText(mActivity, R.string.md3_clipboard_empty, Toast.LENGTH_SHORT).show();
            return;
        }
        CharSequence text = data.getItemAt(0).coerceToText(mActivity);
        if (text == null || text.length() == 0) {
            Toast.makeText(mActivity, R.string.md3_clipboard_empty, Toast.LENGTH_SHORT).show();
            return;
        }
        insert(text.toString());
        mEdit.requestFocus();
    }

    private void history(boolean older) {
        ArrayList<String> items = Md3History.items();
        if (items.isEmpty()) {
            Toast.makeText(mActivity, R.string.md3_no_command, Toast.LENGTH_SHORT).show();
            return;
        }
        if (older) {
            if (mHistPos == -1) mDraft = mEdit.getText().toString();
            if (mHistPos < items.size() - 1) mHistPos++;
        } else {
            if (mHistPos == -1) return;
            mHistPos--;
        }
        setText(mHistPos == -1 ? mDraft : items.get(mHistPos));
    }

    // ------------------------------------------------------------------------------------------
    // Tab completion (commands, files, folders)
    // ------------------------------------------------------------------------------------------

    private File shellCwd() {
        try {
            TerminalSession s = mActivity.getCurrentSession();
            if (s != null && s.getPid() > 0) {
                File f = new File("/proc/" + s.getPid() + "/cwd").getCanonicalFile();
                if (f.isDirectory()) return f;
            }
        } catch (Throwable ignored) {
        }
        return new File(TermuxConstants.TERMUX_HOME_DIR_PATH);
    }

    private void complete(View anchor) {
        try {
            Editable ed = mEdit.getText();
            int caret = mEdit.getSelectionEnd();
            if (caret < 0 || caret > ed.length()) caret = ed.length();
            String text = ed.toString();
            final int start = Md3Complete.wordStart(text, caret);
            final int end = caret;
            String word = Md3Complete.unescape(text.substring(start, end));
            List<String> list = Md3Complete.candidates(shellCwd(), word, Md3Complete.isCommandPosition(text, start));
            if (list.isEmpty()) {
                Toast.makeText(mActivity, R.string.md3_no_matches, Toast.LENGTH_SHORT).show();
                return;
            }
            if (list.size() == 1) {
                String only = list.get(0);
                replaceWord(start, end, only, !only.endsWith("/"));
                return;
            }
            String common = Md3Complete.commonPrefix(list);
            int newEnd = end;
            if (common.length() > word.length()) newEnd = replaceWord(start, end, common, false);
            showCandidates(anchor, list, start, newEnd);
        } catch (Throwable t) {
            Toast.makeText(mActivity, R.string.md3_no_matches, Toast.LENGTH_SHORT).show();
        }
    }

    /** Replaces [start, end) with the escaped {@code plain}; returns the new end of the word. */
    private int replaceWord(int start, int end, String plain, boolean addSpace) {
        String ins = Md3Complete.escape(plain) + (addSpace ? " " : "");
        mEdit.getText().replace(start, end, ins);
        int pos = start + ins.length();
        mEdit.setSelection(pos);
        return start + Md3Complete.escape(plain).length();
    }

    private void showCandidates(View anchor, final List<String> list, final int start, final int end) {
        PopupMenu menu = new PopupMenu(mActivity, anchor, Gravity.START);
        Menu m = menu.getMenu();
        int n = Math.min(list.size(), 40);
        for (int i = 0; i < n; i++) {
            String c = list.get(i);
            boolean dir = c.endsWith("/");
            String body = dir ? c.substring(0, c.length() - 1) : c;
            int cut = body.lastIndexOf('/');
            String shown = (cut >= 0 ? body.substring(cut + 1) : body) + (dir ? "/" : "");
            m.add(Menu.NONE, i, i, shown);
        }
        menu.setOnMenuItemClickListener(new PopupMenu.OnMenuItemClickListener() {
            @Override
            public boolean onMenuItemClick(android.view.MenuItem item) {
                try {
                    int s = Math.min(start, mEdit.getText().length());
                    int e = Math.min(end, mEdit.getText().length());
                    String pick = list.get(item.getItemId());
                    replaceWord(s, e, pick, !pick.endsWith("/"));
                } catch (Throwable ignored) {
                }
                return true;
            }
        });
        menu.show();
    }

    // ------------------------------------------------------------------------------------------
    // Sending
    // ------------------------------------------------------------------------------------------

    private void send() {
        TerminalSession session = mActivity.getCurrentSession();
        if (session == null) return;
        if (!session.isRunning()) {
            // Finished session: same as the stock input box, close it.
            mActivity.getTermuxTerminalSessionClient().removeFinishedSession(session);
            return;
        }
        String text = mEdit.getText().toString();
        int end = text.length();
        while (end > 0 && (text.charAt(end - 1) == '\n' || text.charAt(end - 1) == '\r')) end--;
        String command = text.substring(0, end);

        TerminalEmulator emulator = session.getEmulator();
        boolean atPrompt = emulator != null && emulator.areBlocksEnabled() && emulator.isAtPrompt();

        if (command.trim().isEmpty()) {
            // Bare Enter is useful for running programs ("Press Enter to continue"), pointless at an idle prompt.
            if (!atPrompt) session.write("\r");
            setText("");
            return;
        }

        if (atPrompt) session.write("\001\013"); // drop anything half-typed on the shell line
        if (emulator != null) emulator.paste(command);
        else session.write(command);
        session.write("\r");

        if (emulator == null || !emulator.areBlocksEnabled()) Md3History.record(mActivity, command);

        mHistPos = -1;
        setText("");
        mActivity.getTerminalView().onScreenUpdated();
    }

    private void sendKey(String data) {
        TerminalSession session = mActivity.getCurrentSession();
        if (session != null) session.write(data);
    }

    private void stop() {
        sendKey("\u0003");
    }

    // ------------------------------------------------------------------------------------------
    // Wiring
    // ------------------------------------------------------------------------------------------

    private void bindButtons() {
        mRoot.findViewById(R.id.md3_btn_send).setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                send();
            }
        });
        mStop.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                stop();
            }
        });
        mRoot.findViewById(R.id.md3_btn_paste).setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                pasteFromClipboard();
            }
        });
        mRoot.findViewById(R.id.md3_btn_copy).setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                Md3Actions.copyLastOutput(mActivity);
            }
        });
        mRoot.findViewById(R.id.md3_btn_up).setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                history(true);
            }
        });
        mRoot.findViewById(R.id.md3_btn_down).setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                history(false);
            }
        });
        mKeysButton.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                mKeysWanted = !mKeysWanted;
                mPrefs.edit().putBoolean(PREF_KEYS, mKeysWanted).apply();
                refresh();
            }
        });
        mRoot.findViewById(R.id.md3_btn_more).setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                showMore(v);
            }
        });
    }

    private void showMore(View anchor) {
        Md3Popup menu = Md3Popup.with(mActivity);
        menu.add(R.drawable.ic_md3m_history, R.string.md3_menu_history, new Runnable() {
            @Override
            public void run() {
                Md3History.show(mActivity);
            }
        });
        menu.add(R.drawable.ic_md3m_copy, R.string.md3_menu_copy_output, new Runnable() {
            @Override
            public void run() {
                Md3Actions.copyLastOutput(mActivity);
            }
        });
        menu.add(R.drawable.ic_md3m_replay, R.string.md3_menu_rerun, new Runnable() {
            @Override
            public void run() {
                Md3Actions.rerunLast(mActivity);
            }
        });
        menu.add(R.drawable.ic_md3m_sweep, R.string.md3_menu_clear, new Runnable() {
            @Override
            public void run() {
                sendKey("\f");
            }
        });
        menu.divider();
        menu.add(R.drawable.ic_md3m_file, R.string.md3_menu_select_file, new Runnable() {
            @Override
            public void run() {
                Md3Picker.pickFile(mActivity);
            }
        });
        menu.add(R.drawable.ic_md3m_folder, R.string.md3_menu_select_folder, new Runnable() {
            @Override
            public void run() {
                Md3Picker.pickFolder(mActivity);
            }
        });
        menu.divider();
        menu.addToggle(R.drawable.ic_md3m_keyboard, R.string.md3_menu_direct, mDirect, new Runnable() {
            @Override
            public void run() {
                mDirect = !mDirect;
                if (mDirect) Toast.makeText(mActivity, R.string.md3_direct_on, Toast.LENGTH_LONG).show();
                refresh();
            }
        });
        menu.add(R.drawable.ic_md3m_shield, R.string.md3_menu_setup, new Runnable() {
            @Override
            public void run() {
                Md3SetupSheet.show(mActivity);
            }
        });
        menu.show(anchor);
    }

    /** A file or folder was chosen in the system file explorer: its path goes into the command box. */
    public static void onPicked(String path) {
        Md3Composer c = sCurrent;
        if (c != null) c.insertPath(path);
    }

    private void insertPath(String path) {
        String text = Md3Picker.shellQuote(path);
        if (!sOwnsInput) {
            // Direct input / full-screen program: the terminal itself takes the text.
            sendKey(text);
            return;
        }
        android.text.Editable ed = mEdit.getText();
        int caret = Math.max(0, mEdit.getSelectionStart());
        if (caret > 0 && caret <= ed.length() && !Character.isWhitespace(ed.charAt(caret - 1))) text = " " + text;
        mEdit.requestFocus();
        insert(text);
    }

    // ------------------------------------------------------------------------------------------
    // Strips
    // ------------------------------------------------------------------------------------------

    private int dp(float v) {
        return Math.round(v * mDp);
    }

    /** Repeats the action while the chip is held (cursor keys). */
    private final class Repeater implements View.OnTouchListener {
        private final Runnable mAction;
        private View mView;
        private final Runnable mTick = new Runnable() {
            @Override
            public void run() {
                if (mView == null) return;
                mAction.run();
                mHandler.postDelayed(this, 55);
            }
        };

        Repeater(Runnable action) {
            mAction = action;
        }

        @Override
        public boolean onTouch(View v, MotionEvent e) {
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    mView = v;
                    v.setPressed(true);
                    mAction.run();
                    mHandler.postDelayed(mTick, 380);
                    return true;
                case MotionEvent.ACTION_UP:
                case MotionEvent.ACTION_CANCEL:
                    v.setPressed(false);
                    mHandler.removeCallbacks(mTick);
                    mView = null;
                    return true;
                default:
                    return true;
            }
        }
    }

    private TextView chip(LinearLayout row, CharSequence label, int iconRes, float textSp, boolean mono) {
        TextView chip = new TextView(mActivity);
        chip.setText(label == null ? "" : label);
        if (mono) chip.setTypeface(Md3Fonts.regular(mActivity));
        chip.setTextSize(TypedValue.COMPLEX_UNIT_SP, textSp);
        chip.setTextColor(Md3Theme.color(mActivity, com.google.android.material.R.attr.colorOnSurface));
        chip.setGravity(Gravity.CENTER);
        chip.setBackgroundResource(R.drawable.md3_chip_bg);
        chip.setMinWidth(dp(40));
        chip.setMinHeight(dp(34));
        chip.setClickable(true);
        chip.setFocusable(false);
        if (label != null) chip.setContentDescription(label);
        if (iconRes != 0) {
            Drawable d = ContextCompat.getDrawable(mActivity, iconRes);
            if (d != null) {
                d = d.mutate();
                d.setTint(Md3Theme.color(mActivity, com.google.android.material.R.attr.colorOnSurfaceVariant));
                d.setBounds(0, 0, dp(18), dp(18));
                chip.setCompoundDrawablesRelative(d, null, null, null);
                if (label != null && label.length() > 0) chip.setCompoundDrawablePadding(dp(6));
            }
        }
        int ph = dp(label != null && label.length() > 1 || iconRes != 0 && label != null && label.length() > 0 ? 12 : 6);
        chip.setPadding(ph, 0, ph, 0);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.setMargins(dp(3), 0, dp(3), 0);
        row.addView(chip, lp);
        return chip;
    }

    private void divider(LinearLayout row) {
        View v = new View(mActivity);
        v.setBackgroundColor(Md3Theme.color(mActivity, com.google.android.material.R.attr.colorOutlineVariant));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(dp(1), dp(20));
        lp.setMargins(dp(6), 0, dp(6), 0);
        row.addView(v, lp);
    }

    private void onClick(View v, final Runnable r) {
        v.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                r.run();
            }
        });
    }

    /** Typing strip above the box: Tab completion, cursor keys, symbols. */
    private void buildTypingStrip(LinearLayout row) {
        final TextView tab = chip(row, mActivity.getString(R.string.md3_key_tab), 0, 14f, false);
        tab.setMinWidth(dp(52));
        onClick(tab, new Runnable() {
            @Override
            public void run() {
                complete(tab);
            }
        });

        TextView left = chip(row, null, com.termux.shared.R.drawable.ic_md3_key_left, 14f, false);
        left.setContentDescription(mActivity.getString(R.string.md3_key_left));
        left.setOnTouchListener(new Repeater(new Runnable() {
            @Override
            public void run() {
                moveCaret(-1);
            }
        }));
        TextView right = chip(row, null, com.termux.shared.R.drawable.ic_md3_key_right, 14f, false);
        right.setContentDescription(mActivity.getString(R.string.md3_key_right));
        right.setOnTouchListener(new Repeater(new Runnable() {
            @Override
            public void run() {
                moveCaret(1);
            }
        }));
        divider(row);

        for (final String symbol : SYMBOLS) {
            TextView c = chip(row, symbol, 0, 16f, true);
            onClick(c, new Runnable() {
                @Override
                public void run() {
                    insert(symbol);
                }
            });
        }
    }

    /** Second strip (keyboard button): shortcuts for typing on a phone, folders, editing and quick actions. */
    private void buildActionStrip(LinearLayout row) {
        snippet(row, "ls -la", "ls -la");
        snippet(row, "cd ..", "cd ..");
        snippet(row, "pwd", "pwd");
        snippet(row, "pkg install", "pkg install ");
        snippet(row, "pkg upgrade", "pkg update && pkg upgrade -y");
        snippet(row, "git clone", "git clone ");
        snippet(row, "nano", "nano ");
        snippet(row, "python", "python ");
        snippet(row, "storage access", "termux-setup-storage");
        divider(row);
        snippet(row, "~/", "~/");
        snippet(row, "../", "../");
        snippet(row, "./", "./");
        snippet(row, "Shared storage", "cd ~/storage/shared");
        snippet(row, "Downloads", "cd ~/storage/downloads");
        divider(row);
        action(row, mActivity.getString(R.string.md3_key_select_all), 0, new Runnable() {
            @Override
            public void run() {
                mEdit.requestFocus();
                mEdit.selectAll();
            }
        });
        action(row, mActivity.getString(R.string.md3_key_clear_text), com.termux.shared.R.drawable.ic_md3_key_clear, new Runnable() {
            @Override
            public void run() {
                setText("");
            }
        });
        divider(row);
        action(row, mActivity.getString(R.string.md3_key_history), com.termux.shared.R.drawable.ic_md3_key_history, new Runnable() {
            @Override
            public void run() {
                Md3History.show(mActivity);
            }
        });
        action(row, mActivity.getString(R.string.md3_key_rerun), com.termux.shared.R.drawable.ic_md3_key_rerun, new Runnable() {
            @Override
            public void run() {
                Md3Actions.rerunLast(mActivity);
            }
        });
        action(row, mActivity.getString(R.string.md3_key_copy_output), com.termux.shared.R.drawable.ic_md3_key_copy, new Runnable() {
            @Override
            public void run() {
                Md3Actions.copyLastOutput(mActivity);
            }
        });
        action(row, mActivity.getString(R.string.md3_key_share_output), 0, new Runnable() {
            @Override
            public void run() {
                Md3Actions.shareLastOutput(mActivity);
            }
        });
        action(row, mActivity.getString(R.string.md3_key_clear_screen), 0, new Runnable() {
            @Override
            public void run() {
                sendKey("\f");
            }
        });
        action(row, mActivity.getString(R.string.md3_key_sessions), 0, new Runnable() {
            @Override
            public void run() {
                mActivity.getDrawer().openDrawer(Gravity.START);
            }
        });
    }

    /** Shown only while a command runs: answers for prompts (y / n / Enter), menus (Up / Down) and Ctrl keys. */
    private void buildRunningStrip(LinearLayout row) {
        action(row, mActivity.getString(R.string.md3_key_enter), 0, new Runnable() {
            @Override
            public void run() {
                sendKey("\r");
            }
        });
        action(row, "y", 0, new Runnable() {
            @Override
            public void run() {
                sendKey("y\r");
            }
        });
        action(row, "n", 0, new Runnable() {
            @Override
            public void run() {
                sendKey("n\r");
            }
        });
        action(row, mActivity.getString(R.string.md3_key_up), com.termux.shared.R.drawable.ic_md3_key_up, new Runnable() {
            @Override
            public void run() {
                sendArrow('A');
            }
        });
        action(row, mActivity.getString(R.string.md3_key_down), com.termux.shared.R.drawable.ic_md3_key_down, new Runnable() {
            @Override
            public void run() {
                sendArrow('B');
            }
        });
        divider(row);
        action(row, "Ctrl+C", 0, new Runnable() {
            @Override
            public void run() {
                sendKey("\u0003");
            }
        });
        action(row, "Ctrl+D", 0, new Runnable() {
            @Override
            public void run() {
                sendKey("\u0004");
            }
        });
        action(row, "Ctrl+Z", 0, new Runnable() {
            @Override
            public void run() {
                sendKey("\u001a");
            }
        });
    }

    private void sendArrow(char code) {
        TerminalSession session = mActivity.getCurrentSession();
        if (session == null) return;
        TerminalEmulator emulator = session.getEmulator();
        boolean app = emulator != null && emulator.isCursorKeysApplicationMode();
        session.write((app ? "\u001bO" : "\u001b[") + code);
    }

    /** Chip that puts text into the box (does not run it). */
    private void snippet(LinearLayout row, String label, final String text) {
        TextView c = chip(row, label, 0, 13f, false);
        c.setMinHeight(dp(38));
        c.setContentDescription(text);
        onClick(c, new Runnable() {
            @Override
            public void run() {
                insertSnippet(text);
            }
        });
    }

    /** Inserts at the caret; a command gets a leading space when it would stick to the previous word. */
    private void insertSnippet(String text) {
        mEdit.requestFocus();
        int caret = Math.max(0, mEdit.getSelectionStart());
        Editable ed = mEdit.getText();
        boolean path = text.startsWith("~") || text.startsWith(".") || text.startsWith("/");
        if (!path && caret > 0 && caret <= ed.length() && !Character.isWhitespace(ed.charAt(caret - 1))) text = " " + text;
        insert(text);
    }

    private void action(LinearLayout row, CharSequence label, int icon, Runnable r) {
        TextView c = chip(row, label, icon, 13f, false);
        c.setMinHeight(dp(38));
        onClick(c, r);
    }
}

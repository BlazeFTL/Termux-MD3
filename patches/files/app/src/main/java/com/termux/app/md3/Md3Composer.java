package com.termux.app.md3;

import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.os.Handler;
import android.os.Looper;
import android.text.Editable;
import android.text.TextWatcher;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.KeyCharacterMap;
import android.view.KeyEvent;
import android.view.Menu;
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
import com.termux.shared.view.KeyboardUtils;
import com.termux.terminal.TerminalEmulator;
import com.termux.terminal.TerminalSession;
import com.termux.view.TerminalRenderer;
import com.termux.view.TerminalView;

import java.util.ArrayList;

/**
 * Chat-style input box at the bottom of the screen.
 *
 * Type or paste, edit freely, then press Send. The terminal itself only shows cards (command, output).
 * Full-screen programs (vim, nano, htop) and "Direct input" hand the keyboard back to the terminal view.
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
    private final View mSymbolScroll;
    private final EditText mEdit;
    private final View mStop;
    private final ImageButton mKeysButton;
    private final Handler mHandler = new Handler(Looper.getMainLooper());

    private boolean mDirect = false;
    private boolean mKeysWanted = false;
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
        mSymbolScroll = root.findViewById(R.id.md3_symbol_scroll);
        mStop = root.findViewById(R.id.md3_btn_stop);
        mKeysButton = root.findViewById(R.id.md3_btn_keys);

        mEdit.setTypeface(Md3Fonts.regular(activity));
        mEdit.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15f);

        buildSymbolStrip((LinearLayout) root.findViewById(R.id.md3_symbol_row));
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
        mEdit.setOnFocusChangeListener(new View.OnFocusChangeListener() {
            @Override
            public void onFocusChange(View v, boolean hasFocus) {
                mSymbolScroll.setVisibility(hasFocus ? View.VISIBLE : View.GONE);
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

        ViewPager pager = mActivity.getTerminalToolbarViewPager();
        if (pager != null) {
            pager.setVisibility(tui || mDirect || mKeysWanted ? View.VISIBLE : View.GONE);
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

    private void stop() {
        TerminalSession session = mActivity.getCurrentSession();
        if (session != null) session.write("\u0003");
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
        PopupMenu menu = new PopupMenu(mActivity, anchor, Gravity.START);
        Menu m = menu.getMenu();
        m.add(Menu.NONE, MENU_HISTORY, 1, R.string.md3_menu_history);
        m.add(Menu.NONE, MENU_COPY_OUTPUT, 2, R.string.md3_menu_copy_output);
        m.add(Menu.NONE, MENU_RERUN, 3, R.string.md3_menu_rerun);
        m.add(Menu.NONE, MENU_CLEAR, 4, R.string.md3_menu_clear);
        m.add(Menu.NONE, MENU_DIRECT, 5, R.string.md3_menu_direct).setCheckable(true).setChecked(mDirect);
        m.add(Menu.NONE, MENU_SETUP, 6, R.string.md3_menu_setup);
        menu.setOnMenuItemClickListener(new PopupMenu.OnMenuItemClickListener() {
            @Override
            public boolean onMenuItemClick(android.view.MenuItem item) {
                switch (item.getItemId()) {
                    case MENU_HISTORY:
                        Md3History.show(mActivity);
                        return true;
                    case MENU_COPY_OUTPUT:
                        Md3Actions.copyLastOutput(mActivity);
                        return true;
                    case MENU_RERUN:
                        Md3Actions.rerunLast(mActivity);
                        return true;
                    case MENU_CLEAR: {
                        TerminalSession s = mActivity.getCurrentSession();
                        if (s != null) s.write("\f");
                        return true;
                    }
                    case MENU_DIRECT:
                        mDirect = !mDirect;
                        if (mDirect) Toast.makeText(mActivity, R.string.md3_direct_on, Toast.LENGTH_LONG).show();
                        refresh();
                        return true;
                    case MENU_SETUP:
                        Md3SetupSheet.show(mActivity);
                        return true;
                    default:
                        return false;
                }
            }
        });
        menu.show();
    }

    private void buildSymbolStrip(LinearLayout row) {
        final float dp = mActivity.getResources().getDisplayMetrics().density;
        for (final String symbol : SYMBOLS) {
            TextView chip = new TextView(mActivity);
            chip.setText(symbol);
            chip.setTypeface(Md3Fonts.regular(mActivity));
            chip.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16f);
            chip.setTextColor(ContextCompat.getColor(mActivity, R.color.md3_on_surface));
            chip.setGravity(Gravity.CENTER);
            chip.setBackgroundResource(R.drawable.md3_chip_bg);
            chip.setMinWidth(Math.round(40 * dp));
            chip.setMinHeight(Math.round(32 * dp));
            chip.setClickable(true);
            chip.setContentDescription(symbol);
            chip.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View v) {
                    insert(symbol);
                }
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            int m = Math.round(3 * dp);
            lp.setMargins(m, 0, m, 0);
            row.addView(chip, lp);
        }
    }
}

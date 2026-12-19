package com.termux.app.md3;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.SharedPreferences;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.ArrayAdapter;
import android.widget.EditText;
import android.widget.ImageButton;
import android.widget.ListView;
import android.widget.TextView;
import android.widget.Toast;

import com.google.android.material.bottomsheet.BottomSheetDialog;
import com.termux.R;
import com.termux.app.TermuxActivity;
import com.termux.terminal.TerminalEmulator;
import com.termux.terminal.TerminalSession;

import org.json.JSONArray;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/** Persistent command history (needs shell integration) with copy / edit / run actions. */
public final class Md3History {

    private static final String PREFS = "md3_history";
    private static final String KEY = "items";
    private static final int MAX = 300;

    private static final ArrayList<String> sItems = new ArrayList<>();
    private static boolean sLoaded = false;

    private Md3History() {
    }

    public static synchronized void install(Context context) {
        final Context app = context.getApplicationContext();
        load(app);
        TerminalEmulator.sCommandListener = new TerminalEmulator.CommandListener() {
            @Override
            public void onCommandCaptured(String command) {
                add(app, command);
            }
        };
    }

    private static void load(Context app) {
        if (sLoaded) return;
        sLoaded = true;
        try {
            String json = app.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString(KEY, "[]");
            JSONArray arr = new JSONArray(json);
            for (int i = 0; i < arr.length(); i++) sItems.add(arr.getString(i));
        } catch (Throwable ignored) {
        }
    }

    private static synchronized void add(Context app, String command) {
        sItems.remove(command);
        sItems.add(command);
        while (sItems.size() > MAX) sItems.remove(0);
        try {
            JSONArray arr = new JSONArray();
            for (String s : sItems) arr.put(s);
            app.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putString(KEY, arr.toString()).apply();
        } catch (Throwable ignored) {
        }
    }

    public static synchronized String last() {
        return sItems.isEmpty() ? null : sItems.get(sItems.size() - 1);
    }

    /** Newest first. */
    public static synchronized ArrayList<String> items() {
        return snapshotNewestFirst();
    }

    /** Remember a command that shell integration did not capture. */
    public static void record(Context context, String command) {
        if (command == null || command.trim().isEmpty()) return;
        load(context.getApplicationContext());
        add(context.getApplicationContext(), command);
    }

    private static synchronized ArrayList<String> snapshotNewestFirst() {
        ArrayList<String> out = new ArrayList<>(sItems.size());
        for (int i = sItems.size() - 1; i >= 0; i--) out.add(sItems.get(i));
        return out;
    }

    private static synchronized void clear(Context app) {
        sItems.clear();
        app.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().remove(KEY).apply();
    }

    public static void copy(Context context, String text, String toast) {
        ClipboardManager cm = (ClipboardManager) context.getSystemService(Context.CLIPBOARD_SERVICE);
        if (cm == null) return;
        cm.setPrimaryClip(ClipData.newPlainText("termux", text));
        Toast.makeText(context, toast, Toast.LENGTH_SHORT).show();
    }

    /** Put a command on the prompt (edit) or run it. Works with and without shell integration. */
    public static boolean fill(TermuxActivity activity, String command, boolean run) {
        if (!run && Md3Composer.isActive()) {
            Md3Composer.edit(command);
            return true;
        }
        TerminalSession session = activity.getCurrentSession();
        if (session == null || session.getEmulator() == null) return false;
        TerminalEmulator emulator = session.getEmulator();
        if (emulator.areBlocksEnabled()) {
            if (!emulator.md3FillPrompt(command, run)) {
                Toast.makeText(activity, R.string.md3_command_running, Toast.LENGTH_SHORT).show();
                return false;
            }
        } else {
            session.write("\001\013");
            emulator.paste(command);
            if (run) session.write("\r");
        }
        return true;
    }

    public static void show(final TermuxActivity activity) {
        final BottomSheetDialog dialog = new BottomSheetDialog(activity);
        View root = LayoutInflater.from(activity).inflate(R.layout.md3_sheet_history, null, false);
        dialog.setContentView(root);

        final EditText search = root.findViewById(R.id.md3_history_search);
        final ListView list = root.findViewById(R.id.md3_history_list);
        final TextView empty = root.findViewById(R.id.md3_history_empty);
        final View clearButton = root.findViewById(R.id.md3_history_clear);

        final ArrayList<String> all = snapshotNewestFirst();
        final ArrayList<String> shown = new ArrayList<>(all);
        final ArrayAdapter<String> adapter = new ArrayAdapter<String>(activity, R.layout.md3_item_history, R.id.md3_history_command, shown) {
            @Override
            public View getView(int position, View convertView, ViewGroup parent) {
                View v = super.getView(position, convertView, parent);
                final String cmd = getItem(position);
                ((TextView) v.findViewById(R.id.md3_history_command)).setText(cmd);
                ImageButton copy = v.findViewById(R.id.md3_history_copy);
                ImageButton edit = v.findViewById(R.id.md3_history_edit);
                ImageButton run = v.findViewById(R.id.md3_history_run);
                copy.setOnClickListener(new View.OnClickListener() {
                    @Override
                    public void onClick(View view) {
                        copy(activity, cmd, activity.getString(R.string.md3_copied));
                    }
                });
                edit.setOnClickListener(new View.OnClickListener() {
                    @Override
                    public void onClick(View view) {
                        if (fill(activity, cmd, false)) {
                            dialog.dismiss();
                            Md3Composer.showSoftKeyboard(activity);
                        }
                    }
                });
                run.setOnClickListener(new View.OnClickListener() {
                    @Override
                    public void onClick(View view) {
                        if (fill(activity, cmd, true)) dialog.dismiss();
                    }
                });
                return v;
            }
        };
        list.setAdapter(adapter);
        list.setNestedScrollingEnabled(true);
        empty.setVisibility(shown.isEmpty() ? View.VISIBLE : View.GONE);

        search.addTextChangedListener(new TextWatcher() {
            @Override
            public void beforeTextChanged(CharSequence s, int start, int count, int after) {
            }

            @Override
            public void onTextChanged(CharSequence s, int start, int before, int count) {
            }

            @Override
            public void afterTextChanged(Editable s) {
                String q = s.toString().trim().toLowerCase(Locale.ROOT);
                List<String> next = new ArrayList<>();
                for (String c : all) {
                    if (q.isEmpty() || c.toLowerCase(Locale.ROOT).contains(q)) next.add(c);
                }
                shown.clear();
                shown.addAll(next);
                adapter.notifyDataSetChanged();
                empty.setVisibility(shown.isEmpty() ? View.VISIBLE : View.GONE);
            }
        });

        clearButton.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                clear(activity.getApplicationContext());
                all.clear();
                shown.clear();
                adapter.notifyDataSetChanged();
                empty.setVisibility(View.VISIBLE);
            }
        });

        dialog.show();
        dialog.getBehavior().setState(com.google.android.material.bottomsheet.BottomSheetBehavior.STATE_EXPANDED);
    }
}

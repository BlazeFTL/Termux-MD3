package com.termux.app.md3;

import android.Manifest;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.provider.Settings;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.LinearLayout;
import android.widget.TextView;

import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;

import com.google.android.material.bottomsheet.BottomSheetDialog;
import com.google.android.material.button.MaterialButton;
import com.termux.R;
import com.termux.app.TermuxActivity;
import com.termux.shared.android.PermissionUtils;

import java.util.ArrayList;

/** First-run permission sheet: storage, notifications, background running. */
public final class Md3SetupSheet {

    private static final String PREFS = "md3";
    private static final String KEY_DONE = "setup_done";
    private static final String KEY_STORAGE_ASKED = "storage_asked";
    private static final int REQ_NOTIFICATIONS = 4242;

    private Md3SetupSheet() {
    }

    private interface Check {
        boolean granted();
    }

    private interface Grant {
        void request();
    }

    private static final class Row {
        final int title;
        final int desc;
        final Check check;
        final Grant grant;
        MaterialButton button;

        Row(int title, int desc, Check check, Grant grant) {
            this.title = title;
            this.desc = desc;
            this.check = check;
            this.grant = grant;
        }
    }

    public static void showIfNeeded(final TermuxActivity activity) {
        SharedPreferences sp = activity.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        if (sp.getBoolean(KEY_DONE, false)) return;
        new Handler(Looper.getMainLooper()).postDelayed(new Runnable() {
            @Override
            public void run() {
                if (!activity.isFinishing()) show(activity);
            }
        }, 600);
    }

    public static void show(final TermuxActivity activity) {
        final ArrayList<Row> rows = new ArrayList<>();

        rows.add(new Row(R.string.md3_setup_storage, R.string.md3_setup_storage_desc,
            new Check() {
                @Override
                public boolean granted() {
                    // Termux targets SDK 28, so Android asks for the legacy READ/WRITE permission even on 11+.
                    // Accept either that or "all files access" (what checkStoragePermission(ctx, false) tests alone).
                    if (PermissionUtils.checkStoragePermission(activity, true)) return true;
                    return Build.VERSION.SDK_INT >= 30 && Environment.isExternalStorageManager();
                }
            },
            new Grant() {
                @Override
                public void request() {
                    SharedPreferences p = activity.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
                    if (p.getBoolean(KEY_STORAGE_ASKED, false) && !ActivityCompat.shouldShowRequestPermissionRationale(activity, Manifest.permission.WRITE_EXTERNAL_STORAGE)) {
                        // Denied with "don't ask again": the system dialog no longer appears, send the user to app settings.
                        openAppSettings(activity);
                        return;
                    }
                    p.edit().putBoolean(KEY_STORAGE_ASKED, true).apply();
                    activity.requestStoragePermission(false);
                }
            }));

        if (Build.VERSION.SDK_INT >= 33) {
            rows.add(new Row(R.string.md3_setup_notifications, R.string.md3_setup_notifications_desc,
                new Check() {
                    @Override
                    public boolean granted() {
                        return ContextCompat.checkSelfPermission(activity, Manifest.permission.POST_NOTIFICATIONS)
                            == android.content.pm.PackageManager.PERMISSION_GRANTED;
                    }
                },
                new Grant() {
                    @Override
                    public void request() {
                        ActivityCompat.requestPermissions(activity, new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_NOTIFICATIONS);
                    }
                }));
        }

        if (Build.VERSION.SDK_INT >= 23) {
            rows.add(new Row(R.string.md3_setup_battery, R.string.md3_setup_battery_desc,
                new Check() {
                    @Override
                    public boolean granted() {
                        PowerManager pm = (PowerManager) activity.getSystemService(Context.POWER_SERVICE);
                        return pm != null && pm.isIgnoringBatteryOptimizations(activity.getPackageName());
                    }
                },
                new Grant() {
                    @Override
                    public void request() {
                        try {
                            activity.startActivity(new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS,
                                Uri.parse("package:" + activity.getPackageName())));
                        } catch (Throwable t) {
                            activity.startActivity(new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS));
                        }
                    }
                }));
        }

        final BottomSheetDialog dialog = new BottomSheetDialog(activity) {
            @Override
            public void onWindowFocusChanged(boolean hasFocus) {
                super.onWindowFocusChanged(hasFocus);
                if (!hasFocus) return;
                refresh(rows, activity);
                // The permission result can land a moment after the dialog closes.
                new Handler(Looper.getMainLooper()).postDelayed(new Runnable() {
                    @Override
                    public void run() {
                        refresh(rows, activity);
                    }
                }, 500);
            }
        };
        View root = LayoutInflater.from(activity).inflate(R.layout.md3_sheet_setup, null, false);
        LinearLayout container = root.findViewById(R.id.md3_setup_rows);
        for (final Row row : rows) {
            View item = LayoutInflater.from(activity).inflate(R.layout.md3_item_setup, container, false);
            ((TextView) item.findViewById(R.id.md3_setup_title)).setText(row.title);
            ((TextView) item.findViewById(R.id.md3_setup_desc)).setText(row.desc);
            row.button = item.findViewById(R.id.md3_setup_action);
            row.button.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View view) {
                    row.grant.request();
                }
            });
            container.addView(item, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        }
        root.findViewById(R.id.md3_setup_done).setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                dialog.dismiss();
            }
        });
        dialog.setOnDismissListener(new android.content.DialogInterface.OnDismissListener() {
            @Override
            public void onDismiss(android.content.DialogInterface d) {
                activity.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putBoolean(KEY_DONE, true).apply();
            }
        });
        dialog.setContentView(root);
        refresh(rows, activity);
        dialog.show();
        dialog.getBehavior().setState(com.google.android.material.bottomsheet.BottomSheetBehavior.STATE_EXPANDED);
    }

    private static void openAppSettings(Context context) {
        Intent i = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + context.getPackageName()));
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        context.startActivity(i);
    }

    private static void refresh(ArrayList<Row> rows, Context context) {
        for (Row row : rows) {
            if (row.button == null) continue;
            boolean ok;
            try {
                ok = row.check.granted();
            } catch (Throwable t) {
                ok = false;
            }
            row.button.setText(ok ? R.string.md3_setup_allowed : R.string.md3_setup_allow);
            row.button.setEnabled(!ok);
        }
    }
}

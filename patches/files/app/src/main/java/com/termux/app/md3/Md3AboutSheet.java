package com.termux.app.md3;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.pm.PackageInfo;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import com.google.android.material.bottomsheet.BottomSheetBehavior;
import com.google.android.material.bottomsheet.BottomSheetDialog;
import com.termux.R;
import com.termux.shared.android.AndroidUtils;
import com.termux.shared.interact.ShareUtils;
import com.termux.shared.termux.TermuxUtils;

/** About screen: who made the app, where the source lives, credit for upstream Termux. */
public final class Md3AboutSheet {

    public static final String GITHUB = "https://github.com/BlazeFTL";
    public static final String REPO = "https://github.com/BlazeFTL/Termux-MD3";
    public static final String UPSTREAM = "https://github.com/termux/termux-app";

    private Md3AboutSheet() {
    }

    public static void show(final Activity activity) {
        final BottomSheetDialog dialog = new BottomSheetDialog(activity);
        View root = LayoutInflater.from(activity).inflate(R.layout.md3_sheet_about, null, false);
        LinearLayout links = root.findViewById(R.id.md3_about_links);

        String version = "";
        try {
            PackageInfo pi = activity.getPackageManager().getPackageInfo(activity.getPackageName(), 0);
            version = pi.versionName == null ? "" : pi.versionName;
        } catch (Throwable ignored) {
        }
        ((TextView) root.findViewById(R.id.md3_about_version)).setText(
            activity.getString(R.string.md3_about_version, version));

        link(activity, links, R.drawable.ic_md3m_person, R.string.md3_about_github, R.string.md3_about_github_desc, GITHUB);
        link(activity, links, R.drawable.ic_md3m_code, R.string.md3_about_source, R.string.md3_about_source_desc, REPO);
        link(activity, links, R.drawable.ic_md3m_open, R.string.md3_about_releases, R.string.md3_about_releases_desc, REPO + "/releases");
        link(activity, links, R.drawable.ic_md3m_info, R.string.md3_about_issues, R.string.md3_about_issues_desc, REPO + "/issues");
        link(activity, links, R.drawable.ic_md3m_open, R.string.md3_about_upstream, R.string.md3_about_upstream_desc, UPSTREAM);

        View copy = row(activity, links, R.drawable.ic_md3m_copy, R.string.md3_about_debug, R.string.md3_about_debug_desc);
        copy.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                copyDebugInfo(activity);
            }
        });

        dialog.setContentView(root);
        dialog.show();
        dialog.getBehavior().setState(BottomSheetBehavior.STATE_EXPANDED);
    }

    private static void link(final Activity activity, LinearLayout parent, int icon, int title, int desc, final String url) {
        View row = row(activity, parent, icon, title, desc);
        row.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                ShareUtils.openUrl(activity, url);
            }
        });
    }

    private static View row(Activity activity, LinearLayout parent, int icon, int title, int desc) {
        View row = LayoutInflater.from(activity).inflate(R.layout.md3_item_link, parent, false);
        ((ImageView) row.findViewById(R.id.md3_link_icon)).setImageResource(icon);
        ((TextView) row.findViewById(R.id.md3_link_title)).setText(title);
        ((TextView) row.findViewById(R.id.md3_link_desc)).setText(desc);
        parent.addView(row, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        return row;
    }

    /** App and device details for bug reports (same content as the stock About screen). */
    private static void copyDebugInfo(final Activity activity) {
        new Thread() {
            @Override
            public void run() {
                final StringBuilder sb = new StringBuilder();
                try {
                    sb.append(TermuxUtils.getAppInfoMarkdownString(activity, TermuxUtils.AppInfoMode.TERMUX_AND_PLUGIN_PACKAGES));
                    sb.append("\n\n").append(AndroidUtils.getDeviceInfoMarkdownString(activity, true));
                } catch (Throwable t) {
                    sb.append(String.valueOf(t));
                }
                activity.runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        ClipboardManager cm = (ClipboardManager) activity.getSystemService(Context.CLIPBOARD_SERVICE);
                        if (cm != null) cm.setPrimaryClip(ClipData.newPlainText("Termux MD3", sb.toString()));
                        Toast.makeText(activity, R.string.md3_copied, Toast.LENGTH_SHORT).show();
                    }
                });
            }
        }.start();
    }
}

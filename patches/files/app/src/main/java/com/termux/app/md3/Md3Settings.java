package com.termux.app.md3;

import android.app.Activity;
import android.content.Context;
import android.graphics.Color;
import android.graphics.drawable.ColorDrawable;

import androidx.preference.Preference;
import androidx.preference.PreferenceFragmentCompat;
import androidx.recyclerview.widget.RecyclerView;

import com.termux.shared.interact.ShareUtils;

/** MD3 rows of the settings screen: theme picker, BlazeFTL about, source link. */
public final class Md3Settings {

    private Md3Settings() {
    }

    /** Called right after the root preferences are inflated (UI thread). */
    public static void configure(final PreferenceFragmentCompat fragment) {
        final Context context = fragment.getContext();
        if (context == null) return;

        Preference theme = fragment.findPreference("md3_theme");
        if (theme != null) {
            theme.setSummary(Md3Theme.currentName(context));
            theme.setOnPreferenceClickListener(new Preference.OnPreferenceClickListener() {
                @Override
                public boolean onPreferenceClick(Preference preference) {
                    Activity a = fragment.getActivity();
                    if (a != null) Md3ThemeSheet.show(a);
                    return true;
                }
            });
        }

        Preference about = fragment.findPreference("about");
        if (about != null) {
            about.setSummary("BlazeFTL");
            about.setOnPreferenceClickListener(new Preference.OnPreferenceClickListener() {
                @Override
                public boolean onPreferenceClick(Preference preference) {
                    Activity a = fragment.getActivity();
                    if (a != null) Md3AboutSheet.show(a);
                    return true;
                }
            });
        }

        Preference source = fragment.findPreference("source");
        if (source != null) {
            source.setOnPreferenceClickListener(new Preference.OnPreferenceClickListener() {
                @Override
                public boolean onPreferenceClick(Preference preference) {
                    ShareUtils.openUrl(context, Md3AboutSheet.REPO);
                    return true;
                }
            });
        }
    }

    /** Card rows need no divider lines and a little breathing room around the list. */
    public static void style(PreferenceFragmentCompat fragment) {
        fragment.setDivider(new ColorDrawable(Color.TRANSPARENT));
        fragment.setDividerHeight(0);
        RecyclerView list = fragment.getListView();
        if (list == null) return;
        float dp = fragment.getResources().getDisplayMetrics().density;
        list.setPadding(Math.round(12 * dp), Math.round(8 * dp), Math.round(12 * dp), Math.round(24 * dp));
        list.setClipToPadding(false);
    }
}

"""Settings screen: MD3 toolbar and card rows, Theme row, BlazeFTL About, source link (Donate row removed)."""
import lib
from lib import sub

SET = "app/src/main/java/com/termux/app/activities/SettingsActivity.java"

ROOT_PREFS = '''<PreferenceScreen xmlns:app="http://schemas.android.com/apk/res-auto">

    <Preference
        app:key="md3_theme"
        app:icon="@drawable/ic_md3m_palette"
        app:iconSpaceReserved="false"
        app:layout="@layout/md3_preference"
        app:persistent="false"
        app:title="@string/md3_pref_theme_title" />

    <Preference
        app:key="termux"
        app:fragment="com.termux.app.fragments.settings.TermuxPreferencesFragment"
        app:icon="@drawable/ic_md3m_settings"
        app:iconSpaceReserved="false"
        app:layout="@layout/md3_preference"
        app:summary="@string/termux_preferences_summary"
        app:title="@string/termux_preferences_title" />

    <Preference
        app:key="termux_api"
        app:fragment="com.termux.app.fragments.settings.TermuxAPIPreferencesFragment"
        app:icon="@drawable/ic_md3m_settings"
        app:iconSpaceReserved="false"
        app:isPreferenceVisible="false"
        app:layout="@layout/md3_preference"
        app:summary="@string/termux_api_preferences_summary"
        app:title="@string/termux_api_preferences_title" />

    <Preference
        app:key="termux_float"
        app:fragment="com.termux.app.fragments.settings.TermuxFloatPreferencesFragment"
        app:icon="@drawable/ic_md3m_settings"
        app:iconSpaceReserved="false"
        app:isPreferenceVisible="false"
        app:layout="@layout/md3_preference"
        app:summary="@string/termux_float_preferences_summary"
        app:title="@string/termux_float_preferences_title" />

    <Preference
        app:key="termux_tasker"
        app:fragment="com.termux.app.fragments.settings.TermuxTaskerPreferencesFragment"
        app:icon="@drawable/ic_md3m_settings"
        app:iconSpaceReserved="false"
        app:isPreferenceVisible="false"
        app:layout="@layout/md3_preference"
        app:summary="@string/termux_tasker_preferences_summary"
        app:title="@string/termux_tasker_preferences_title" />

    <Preference
        app:key="termux_widget"
        app:fragment="com.termux.app.fragments.settings.TermuxWidgetPreferencesFragment"
        app:icon="@drawable/ic_md3m_settings"
        app:iconSpaceReserved="false"
        app:isPreferenceVisible="false"
        app:layout="@layout/md3_preference"
        app:summary="@string/termux_widget_preferences_summary"
        app:title="@string/termux_widget_preferences_title" />

    <Preference
        app:key="about"
        app:icon="@drawable/ic_md3m_info"
        app:iconSpaceReserved="false"
        app:layout="@layout/md3_preference"
        app:persistent="false"
        app:title="@string/about_preference_title" />

    <Preference
        app:key="source"
        app:icon="@drawable/ic_md3m_code"
        app:iconSpaceReserved="false"
        app:layout="@layout/md3_preference"
        app:persistent="false"
        app:summary="@string/md3_pref_source_summary"
        app:title="@string/md3_pref_source_title" />

</PreferenceScreen>
'''

TOOLBAR = '''<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:app="http://schemas.android.com/apk/res-auto"
    android:id="@+id/toolbar_container"
    android:layout_width="match_parent"
    android:layout_height="wrap_content"
    android:orientation="vertical">

    <androidx.appcompat.widget.Toolbar
        android:id="@+id/toolbar"
        android:layout_width="match_parent"
        android:layout_height="?attr/actionBarSize"
        android:background="?attr/colorSurface"
        android:gravity="center_vertical"
        android:minHeight="?attr/actionBarSize"
        app:titleTextAppearance="@style/TextAppearance.Widget.BaseToolbar.Title"
        app:titleTextColor="?attr/colorOnSurface"
        app:subtitleTextAppearance="@style/TextAppearance.Widget.BaseToolbar.Subtitle"
        app:subtitleTextColor="?attr/colorOnSurfaceVariant">
    </androidx.appcompat.widget.Toolbar>

    <View
        android:layout_width="match_parent"
        android:layout_height="1dp"
        android:background="?attr/colorOutlineVariant" />

</LinearLayout>
'''


def run():
    lib.write("app/src/main/res/xml/root_preferences.xml", ROOT_PREFS)
    lib.write("termux-shared/src/main/res/layout/partial_primary_toolbar.xml", TOOLBAR)

    # theme / about / source rows are wired by Md3Settings; the stock About report and Donate link are dropped
    sub(SET, "            setPreferencesFromResource(R.xml.root_preferences, rootKey);\n",
        "            setPreferencesFromResource(R.xml.root_preferences, rootKey);\n"
        "            com.termux.app.md3.Md3Settings.configure(this);\n")
    sub(SET, "                    configureAboutPreference(context);\n",
        "                    // MD3: About is opened by Md3Settings (BlazeFTL sheet)\n")
    sub(SET, "                    configureDonatePreference(context);\n",
        "                    // MD3: no Donate row\n")
    sub(SET, "        private void configureTermuxAPIPreference(@NonNull Context context) {\n",
        "        @Override\n"
        "        public void onViewCreated(@NonNull android.view.View view, Bundle savedInstanceState) {\n"
        "            super.onViewCreated(view, savedInstanceState);\n"
        "            com.termux.app.md3.Md3Settings.style(this);\n"
        "        }\n\n"
        "        private void configureTermuxAPIPreference(@NonNull Context context) {\n")

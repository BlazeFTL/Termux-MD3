import lib
from lib import sub, rsub

ACT = "app/src/main/java/com/termux/app/TermuxActivity.java"
LIST = "app/src/main/java/com/termux/app/terminal/TermuxSessionsListViewController.java"
ROOT = "app/src/main/java/com/termux/app/terminal/TermuxActivityRootView.java"


def run():
    sub(ACT, "        setContentView(R.layout.activity_termux);\n",
        "        com.termux.app.md3.Md3Ui.init(this);\n"
        "        com.termux.app.md3.Md3History.install(this);\n"
        "        com.termux.app.md3.Md3ShellIntegration.install();\n\n"
        "        setContentView(R.layout.activity_termux);\n")
    sub(ACT, "                    if (mTermuxService == null) return; // Activity might have been destroyed.\n",
        "                    if (mTermuxService == null) return; // Activity might have been destroyed.\n"
        "                    com.termux.app.md3.Md3ShellIntegration.install();\n"
        "                    com.termux.app.md3.Md3SetupSheet.showIfNeeded(TermuxActivity.this);\n")

    # notch / punch-hole: pad content away from the display cutout (runs after the default fitsSystemWindows padding)
    sub(ROOT, "            return v.onApplyWindowInsets(insets);\n",
        "            WindowInsets md3Result = v.onApplyWindowInsets(insets);\n"
        "            com.termux.app.md3.Md3Ui.applyCutout(v, insets);\n"
        "            return md3Result;\n")

    sub("app/src/main/java/com/termux/app/terminal/io/TermuxTerminalExtraKeys.java",
        "    public void onTerminalExtraKeyButtonClick(View view, String key, boolean ctrlDown, boolean altDown, boolean shiftDown, boolean fnDown) {\n",
        "    public void onTerminalExtraKeyButtonClick(View view, String key, boolean ctrlDown, boolean altDown, boolean shiftDown, boolean fnDown) {\n"
        "        if (com.termux.app.md3.Md3Actions.handleExtraKey(mActivity, key)) return;\n")

    sub("app/src/main/java/com/termux/app/terminal/TermuxTerminalSessionActivityClient.java",
        ": Typeface.MONOSPACE;", ": com.termux.app.md3.Md3Fonts.regular(mActivity);")

    # sidebar: MD3 rows (selected row = primary container), no hard-coded black/white/dark branch
    sub(LIST,
        "        if (shouldEnableDarkTheme) {\n"
        "            sessionTitleView.setBackground(\n"
        "                ContextCompat.getDrawable(mActivity, R.drawable.session_background_black_selected)\n"
        "            );\n"
        "        }\n",
        "        // MD3: row background comes from the layout (md3_session_bg); no dark-theme override.\n")
    sub(LIST,
        "        int defaultColor = shouldEnableDarkTheme ? Color.WHITE : Color.BLACK;\n"
        "        int color = sessionRunning || sessionAtRow.getExitStatus() == 0 ? defaultColor : Color.RED;\n"
        "        sessionTitleView.setTextColor(color);\n",
        "        if (sessionRunning || sessionAtRow.getExitStatus() == 0) {\n"
        "            sessionTitleView.setTextColor(ContextCompat.getColorStateList(mActivity, R.color.md3_session_text));\n"
        "        } else {\n"
        "            sessionTitleView.setTextColor(com.termux.app.md3.Md3Theme.color(mActivity, com.google.android.material.R.attr.colorError));\n"
        "        }\n")
    sub(LIST, 'String numberPart = "[" + (position + 1) + "] ";',
        'String numberPart = "Session " + (position + 1) + (TextUtils.isEmpty(name) ? "" : " \\u00b7 ");')
    sub(LIST, '((sessionNamePart.isEmpty() ? "" : "\\n") + sessionTitle)', '("\\n" + sessionTitle)')

import lib
from lib import sub

ACT = "app/src/main/java/com/termux/app/TermuxActivity.java"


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

    sub("app/src/main/java/com/termux/app/terminal/io/TermuxTerminalExtraKeys.java",
        "    public void onTerminalExtraKeyButtonClick(View view, String key, boolean ctrlDown, boolean altDown, boolean shiftDown, boolean fnDown) {\n",
        "    public void onTerminalExtraKeyButtonClick(View view, String key, boolean ctrlDown, boolean altDown, boolean shiftDown, boolean fnDown) {\n"
        "        if (com.termux.app.md3.Md3Actions.handleExtraKey(mActivity, key)) return;\n")

    sub("app/src/main/java/com/termux/app/terminal/TermuxTerminalSessionActivityClient.java",
        ": Typeface.MONOSPACE;", ": com.termux.app.md3.Md3Fonts.regular(mActivity);")

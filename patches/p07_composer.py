"""Chat-style input box: wiring into Termux activity, keyboard handling and session callbacks.

The box itself is files/.../md3/Md3Composer.java + layout md3_composer.xml (its EditText reuses the
stock id terminal_toolbar_text_input, so Termux's own focus / keyboard logic keeps working).
"""
from lib import sub

ACT = "app/src/main/java/com/termux/app/TermuxActivity.java"
VC = "app/src/main/java/com/termux/app/terminal/TermuxTerminalViewClient.java"
SC = "app/src/main/java/com/termux/app/terminal/TermuxTerminalSessionActivityClient.java"
TB = "app/src/main/java/com/termux/app/terminal/io/TerminalToolbarViewPager.java"


def run():
    # bind the box after the toolbar exists
    sub(ACT, "        setTerminalToolbarView(savedInstanceState);\n",
        "        setTerminalToolbarView(savedInstanceState);\n"
        "        com.termux.app.md3.Md3Composer.attach(this);\n")

    # toolbar pager: only the key panel page; the old swipe-over text page is replaced by the box
    sub(TB, "            return 2;\n", "            return 1;\n")

    # every 'show keyboard' goes through the box (falls back to the terminal view for vim/nano/direct input)
    sub(VC, "KeyboardUtils.showSoftKeyboard(mActivity, mActivity.getTerminalView());",
        "com.termux.app.md3.Md3Composer.showSoftKeyboard(mActivity);", count=0)

    # keep the box state (running -> Stop button, full-screen program -> key panel) in sync with the terminal
    sub(SC, "        if (mActivity.getCurrentSession() == changedSession) mActivity.getTerminalView().onScreenUpdated();\n",
        "        if (mActivity.getCurrentSession() == changedSession) mActivity.getTerminalView().onScreenUpdated();\n"
        "        com.termux.app.md3.Md3Composer.onTerminalChanged();\n")
    sub(SC, "        checkAndScrollToSession(session);\n        updateBackgroundColor();\n    }\n",
        "        checkAndScrollToSession(session);\n        updateBackgroundColor();\n"
        "        com.termux.app.md3.Md3Composer.onTerminalChanged();\n    }\n")

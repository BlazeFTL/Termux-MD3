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

    # tap on the output: with the box active it only closes the keyboard (never steals typing from the box)
    sub(VC, "            if (!KeyboardUtils.areDisableSoftKeyboardFlagsSet(mActivity))\n"
            "                KeyboardUtils.showSoftKeyboard(mActivity, mActivity.getTerminalView());\n"
            "            else\n",
        "            if (com.termux.app.md3.Md3Composer.onTerminalTap(mActivity)) {\n"
        "                // the input box owns typing\n"
        "            } else if (!KeyboardUtils.areDisableSoftKeyboardFlagsSet(mActivity))\n"
        "                KeyboardUtils.showSoftKeyboard(mActivity, mActivity.getTerminalView());\n"
        "            else\n")

    # terminal focus (long-press selection, taps) must never open or close the keyboard while the box owns typing:
    # that resized the screen and threw the selection away
    sub(VC, "            public void onFocusChange(View view, boolean hasFocus) {\n",
        "            public void onFocusChange(View view, boolean hasFocus) {\n"
        "                if (com.termux.app.md3.Md3Composer.ownsInput(mActivity)) return;\n")

    # selection start / end: typing goes back to the box when the selection is over
    sub(VC, "    public void copyModeChanged(boolean copyMode) {\n",
        "    public void copyModeChanged(boolean copyMode) {\n"
        "        com.termux.app.md3.Md3Composer.onCopyMode(mActivity, copyMode);\n")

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

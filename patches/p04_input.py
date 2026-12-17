import lib
from lib import sub, insert_before

V = "terminal-view/src/main/java/com/termux/view/TerminalView.java"

IME_METHODS = '''    /**
     * Gboard (text editing panel) and other IMEs deliver navigation keys through InputConnection.sendKeyEvent().
     * Route them straight to the terminal key handler so they never fall back to text input, whatever
     * meta flags (Fn, Shift from the panel's "Select" toggle) the IME attaches.
     */
    private boolean md3HandleImeKey(KeyEvent event) {
        if (mEmulator == null || mTermSession == null) return false;
        final int code = event.getKeyCode();
        switch (code) {
            case KeyEvent.KEYCODE_DPAD_UP:
            case KeyEvent.KEYCODE_DPAD_DOWN:
            case KeyEvent.KEYCODE_DPAD_LEFT:
            case KeyEvent.KEYCODE_DPAD_RIGHT:
            case KeyEvent.KEYCODE_MOVE_HOME:
            case KeyEvent.KEYCODE_MOVE_END:
            case KeyEvent.KEYCODE_PAGE_UP:
            case KeyEvent.KEYCODE_PAGE_DOWN:
            case KeyEvent.KEYCODE_FORWARD_DEL:
            case KeyEvent.KEYCODE_INSERT:
                break;
            default:
                return false;
        }
        if (event.getAction() != KeyEvent.ACTION_DOWN) return true;
        int keyMod = 0;
        if (event.isCtrlPressed() || mClient.readControlKey()) keyMod |= KeyHandler.KEYMOD_CTRL;
        if (event.isAltPressed() || mClient.readAltKey()) keyMod |= KeyHandler.KEYMOD_ALT;
        if (mClient.readShiftKey()) keyMod |= KeyHandler.KEYMOD_SHIFT;
        if (isSelectingText()) stopTextSelectionMode();
        return handleKeyCode(code, keyMod);
    }

    /** Gboard text editing panel: Copy / Cut / Paste / Select all buttons. */
    private boolean md3HandleImeAction(int id) {
        if (mTermSession == null) return false;
        if (id == android.R.id.paste) {
            mTermSession.onPasteTextFromClipboard();
            return true;
        }
        if (id == android.R.id.copy || id == android.R.id.cut) {
            String text = null;
            if (isSelectingText() && mTextSelectionCursorController != null) {
                text = mTextSelectionCursorController.getSelectedText();
            } else if (mEmulator != null) {
                text = mEmulator.getLastOutputText();
            }
            if (text != null && !text.isEmpty()) mTermSession.onCopyTextToClipboard(text);
            if (isSelectingText()) stopTextSelectionMode();
            return true;
        }
        if (id == android.R.id.selectAll || id == android.R.id.startSelectingText || id == android.R.id.stopSelectingText) {
            return true;
        }
        return false;
    }

'''


def run():
    sub(V, "        return new BaseInputConnection(this, true) {\n",
        "        return new BaseInputConnection(this, true) {\n\n"
        "            @Override\n"
        "            public boolean sendKeyEvent(KeyEvent event) {\n"
        "                if (md3HandleImeKey(event)) return true;\n"
        "                return super.sendKeyEvent(event);\n"
        "            }\n\n"
        "            @Override\n"
        "            public boolean performContextMenuAction(int id) {\n"
        "                if (md3HandleImeAction(id)) return true;\n"
        "                return super.performContextMenuAction(id);\n"
        "            }\n")
    insert_before(V, "    @Override\n    protected int computeVerticalScrollRange() {", IME_METHODS)
    sub(V, "        outAttrs.imeOptions = EditorInfo.IME_FLAG_NO_FULLSCREEN;",
        "        outAttrs.imeOptions = EditorInfo.IME_FLAG_NO_FULLSCREEN | EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING;")

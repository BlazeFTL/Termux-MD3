"""Text selection: no selection on empty rows, one card at a time, MD3 highlight, small left/right handles."""
import re
import lib
from lib import sub, rsub, insert_before, insert_after

EMU = "terminal-emulator/src/main/java/com/termux/terminal/TerminalEmulator.java"
VIEW = "terminal-view/src/main/java/com/termux/view/"
TV = VIEW + "TerminalView.java"
TR = VIEW + "TerminalRenderer.java"
CTRL = VIEW + "textselection/TextSelectionCursorController.java"
HANDLE = VIEW + "textselection/TextSelectionHandleView.java"

BOUNDS = '''    /**
     * Selection limits {x1, y1, x2, y2} for the card (or the plain-text run) at {@code row}, so a selection can
     * never cross into the next card. x2 is the last text column of the last line. Null when cards are not
     * active (full-screen programs, no shell integration).
     */
    public int[] getSelectionBounds(int row) {
        if (!mBlocksEnabled || mScreen != mMainBuffer) return null;
        byte k = mScreen.getBlockKind(row);
        int id = mScreen.getBlockId(row);
        int min = -mScreen.getActiveTranscriptRows();
        int top = row;
        int bottom = row;
        while (top - 1 >= min && mScreen.getBlockKind(top - 1) == k && mScreen.getBlockId(top - 1) == id) top--;
        while (bottom + 1 < mRows && mScreen.getBlockKind(bottom + 1) == k && mScreen.getBlockId(bottom + 1) == id) bottom++;
        int x1 = 0;
        int y1 = top;
        if (k == BLOCK_COMMAND) {
            for (int r = top; r <= bottom; r++) {
                int pe = mScreen.getPromptEndCol(r);
                if (pe >= 0) {
                    y1 = r;
                    x1 = Math.min(pe, mColumns - 1);
                    break;
                }
            }
        }
        int y2 = bottom;
        while (y2 > y1 && mScreen.getSelectedText(0, y2, mColumns - 1, y2).isEmpty()) y2--;
        return new int[]{x1, y1, Math.max(x1, getLastTextColumn(y2)), y2};
    }

'''

VIEW_GUARD = '''    /** Cards mode: a long press selects only on a row that has text (nearest word); blank rows do nothing. */
    private boolean md3CanSelectAt(MotionEvent event) {
        if (mEmulator == null || !mEmulator.areBlocksEnabled() || mEmulator.isAlternateBufferActive()) return true;
        int[] cr = getColumnAndRow(event, true);
        if (cr[1] < -mEmulator.getScreen().getActiveTranscriptRows() || cr[1] >= mEmulator.mRows) return false;
        return mEmulator.snapToText(cr[1], cr[0]) >= 0;
    }

'''

INIT_METHOD = '''    public void setInitialTextSelectionPosition(MotionEvent event) {
        int[] columnAndRow = terminalView.getColumnAndRow(event, true);
        mSelX1 = mSelX2 = columnAndRow[0];
        mSelY1 = mSelY2 = columnAndRow[1];
        mSelBlock = false;
        mBounds = terminalView.mEmulator.getSelectionBounds(mSelY1);
        if (mBounds != null) {
            // Blank spot on a line with text: pick the nearest printing character.
            int snapped = terminalView.mEmulator.snapToText(mSelY1, mSelX1);
            if (snapped >= 0) mSelX1 = mSelX2 = snapped;
        }

        TerminalBuffer screen = terminalView.mEmulator.getScreen();
        if (!"".equals(screen.getSelectedText(mSelX1, mSelY1, mSelX1, mSelY1))) {
            // Selecting a printing character. Expand to the word (blank cells end it).
            while (mSelX1 > 0 && !"".equals(screen.getSelectedText(mSelX1 - 1, mSelY1, mSelX1 - 1, mSelY1))) {
                mSelX1--;
            }
            while (mSelX2 < terminalView.mEmulator.mColumns - 1 && !"".equals(screen.getSelectedText(mSelX2 + 1, mSelY1, mSelX2 + 1, mSelY1))) {
                mSelX2++;
            }
        }
        if (mBounds != null && mSelY1 == mBounds[1] && mSelX1 < mBounds[0]) mSelX1 = Math.min(mBounds[0], mSelX2);
    }

'''


def clamp(y, x):
    return f'''            if (mBounds != null) {{
                if (mSel{y} < mBounds[1]) {{
                    mSel{y} = mBounds[1];
                    mSel{x} = mBounds[0];
                }} else if (mSel{y} > mBounds[3]) {{
                    mSel{y} = mBounds[3];
                    mSel{x} = mBounds[2];
                }} else if (mSel{y} == mBounds[1] && mSel{x} < mBounds[0]) {{
                    mSel{x} = mBounds[0];
                }}
                int md3Last = terminalView.mEmulator.getLastTextColumn(mSel{y});
                if (mSel{x} > md3Last) mSel{x} = Math.max(md3Last, 0);
            }}
'''


VISIBLE = '''    private boolean isPositionVisible() {
        // Always show a dragging handle.
        if (mIsDragging) {
            return true;
        }
        if (!terminalView.isShown()) return false;
        // Both values are in the terminal view's own coordinates.
        final int posX = mPointX + (int) mHotspotX;
        final int posY = mPointY + (int) mHotspotY;
        return posX >= 0 && posX <= terminalView.getWidth() && posY >= 0 && posY <= terminalView.getHeight();
    }

'''

SHOW_RETRY = '''        mShowStartTime = System.currentTimeMillis();
        mIsSelectingText = true;
        // Re-place the handles once layout (keyboard, focus change) has settled.
        Runnable md3Again = new Runnable() {
            @Override
            public void run() {
                render();
            }
        };
        terminalView.post(md3Again);
        terminalView.postDelayed(md3Again, 200);
'''


def run():
    # ---- emulator: selection bounds ----
    insert_before(EMU, "    public String getBlockText(int row) {", BOUNDS)

    # ---- view: long press on a row without text does nothing ----
    sub(TV, "    public void startTextSelectionMode(MotionEvent event) {\n        if (!requestFocus()) {\n",
        "    public void startTextSelectionMode(MotionEvent event) {\n        if (!md3CanSelectAt(event)) return;\n        if (!requestFocus()) {\n")
    insert_before(TV, "    public void stopTextSelectionMode() {", VIEW_GUARD)

    # ---- controller: one card at a time, handles stop at the end of the text ----
    sub(CTRL, "    private boolean mSelBlock = false;\n",
        "    private boolean mSelBlock = false;\n    /** Selection limits {x1, y1, x2, y2} of the card the selection started in; null = unlimited. */\n    private int[] mBounds = null;\n")
    rsub(CTRL, r"    public void setInitialTextSelectionPosition\(MotionEvent event\) \{.*?(?=    public void setActionModeCallBacks\(\) \{)",
         INIT_METHOD, flags=re.S)
    sub(CTRL, "            if (mSelY1 > mSelY2) {\n                mSelY1 = mSelY2;\n            }\n",
        clamp("Y1", "X1") + "            if (mSelY1 > mSelY2) {\n                mSelY1 = mSelY2;\n            }\n")
    sub(CTRL, "            if (mSelY1 > mSelY2) {\n                mSelY2 = mSelY1;\n            }\n",
        clamp("Y2", "X2") + "            if (mSelY1 > mSelY2) {\n                mSelY2 = mSelY1;\n            }\n")
    sub(CTRL, "    public void decrementYTextSelectionCursors(int decrement) {\n        mSelY1 -= decrement;\n        mSelY2 -= decrement;\n",
        "    public void decrementYTextSelectionCursors(int decrement) {\n        mSelY1 -= decrement;\n        mSelY2 -= decrement;\n"
        "        if (mBounds != null) {\n            mBounds[1] -= decrement;\n            mBounds[3] -= decrement;\n        }\n")
    sub(CTRL, "        mShowStartTime = System.currentTimeMillis();\n        mIsSelectingText = true;\n", SHOW_RETRY)

    # ---- renderer: tonal highlight instead of inverted (black) video ----
    insert_after(TR, "    public static boolean sCardsEnabled = false;\n",
                 "    /** Selection highlight (set by the app): tonal fill, dark text, no video inversion. */\n"
                 "    public static int sSelFill = 0xFFF2B8C6;\n    public static int sSelText = 0xFF3F0013;\n")
    sub(TR, "long textStyle, boolean reverseVideo) {", "long textStyle, boolean reverseVideo, boolean selected) {")
    sub(TR, "            foreColor = backColor;\n            backColor = tmp;\n        }\n",
        "            foreColor = backColor;\n            backColor = tmp;\n        }\n"
        "        if (selected) {\n            backColor = sSelFill;\n            foreColor = sSelText;\n        }\n")
    sub(TR, "reverseVideo || invertCursorTextColor || lastRunInsideSelection);",
        "reverseVideo || invertCursorTextColor, lastRunInsideSelection);", count=0)
    # highlight only the text of a row, not the empty tail
    sub(TR, "            final int charsUsedInLine = lineObject.getSpaceUsed();\n\n            long lastRunStyle = 0;",
        "            final int charsUsedInLine = lineObject.getSpaceUsed();\n"
        "            if (sCardsEnabled && selx2 >= 0) selx2 = Math.min(selx2, mEmulator.getLastTextColumn(row));\n\n"
        "            long lastRunStyle = 0;")

    # ---- handles: small left/right drops (corner = exact edge), visibility in the view's own coordinates ----
    sub(HANDLE, "mHotspotX = (handleWidth * 3) / (float) 4;", "mHotspotX = handleWidth;")
    sub(HANDLE, "mHotspotX = handleWidth / (float) 4;", "mHotspotX = 0f;")
    rsub(HANDLE, r"    private boolean isPositionVisible\(\) \{.*?(?=    @Override\n    public void onDraw\(Canvas c\))",
         VISIBLE, flags=re.S)

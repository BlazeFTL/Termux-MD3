"""Text selection: no selection on empty space, one card at a time, MD3 highlight, centred drop handles."""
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
     * never cross into the next card. Null when cards are not active (full-screen programs, no shell integration).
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
        return new int[]{x1, y1, mColumns - 1, y2};
    }

'''

VIEW_GUARD = '''    /** Cards mode: a long press on empty space (margins, blank cells, below the last line) must not select anything. */
    private boolean md3CanSelectAt(MotionEvent event) {
        if (mEmulator == null || !mEmulator.areBlocksEnabled() || mEmulator.isAlternateBufferActive()) return true;
        if (event.getX() < TerminalRenderer.sPadLeft || event.getX() > getWidth() - TerminalRenderer.sPadRight) return false;
        int[] cr = getColumnAndRow(event, true);
        if (cr[1] < -mEmulator.getScreen().getActiveTranscriptRows() || cr[1] >= mEmulator.mRows) return false;
        String cell = mEmulator.getScreen().getSelectedText(cr[0], cr[1], cr[0], cr[1]);
        return cell != null && !cell.trim().isEmpty();
    }

'''

TEXT_END = '''    /** Last column (inclusive) that holds a printing character, or -1 for a blank row. */
    private static int md3LastTextColumn(char[] line, int used) {
        int col = 0;
        int last = -1;
        for (int i = 0; i < used; ) {
            char ch = line[i];
            int cp = ch;
            int n = 1;
            if (Character.isHighSurrogate(ch) && i + 1 < used) {
                cp = Character.toCodePoint(ch, line[i + 1]);
                n = 2;
            }
            int w = WcWidth.width(cp);
            if (w > 0 && cp != ' ') last = col + w - 1;
            col += w;
            i += n;
        }
        return last;
    }

'''

INIT_METHOD = '''    public void setInitialTextSelectionPosition(MotionEvent event) {
        int[] columnAndRow = terminalView.getColumnAndRow(event, true);
        mSelX1 = mSelX2 = columnAndRow[0];
        mSelY1 = mSelY2 = columnAndRow[1];
        mSelBlock = false;
        mBounds = terminalView.mEmulator.getSelectionBounds(mSelY1);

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

CLAMP_START = '''            if (mBounds != null) {
                if (mSelY1 < mBounds[1]) {
                    mSelY1 = mBounds[1];
                    mSelX1 = mBounds[0];
                } else if (mSelY1 > mBounds[3]) {
                    mSelY1 = mBounds[3];
                    mSelX1 = mBounds[2];
                } else if (mSelY1 == mBounds[1] && mSelX1 < mBounds[0]) {
                    mSelX1 = mBounds[0];
                }
            }
'''

CLAMP_END = '''            if (mBounds != null) {
                if (mSelY2 < mBounds[1]) {
                    mSelY2 = mBounds[1];
                    mSelX2 = mBounds[0];
                } else if (mSelY2 > mBounds[3]) {
                    mSelY2 = mBounds[3];
                    mSelX2 = mBounds[2];
                } else if (mSelY2 == mBounds[1] && mSelX2 < mBounds[0]) {
                    mSelX2 = mBounds[0];
                }
            }
'''


def run():
    # ---- emulator: selection bounds ----
    insert_before(EMU, "    public String getBlockText(int row) {", BOUNDS)

    # ---- view: long press on empty space does nothing ----
    sub(TV, "    public void startTextSelectionMode(MotionEvent event) {\n        if (!requestFocus()) {\n",
        "    public void startTextSelectionMode(MotionEvent event) {\n        if (!md3CanSelectAt(event)) return;\n        if (!requestFocus()) {\n")
    insert_before(TV, "    public void stopTextSelectionMode() {", VIEW_GUARD)

    # ---- controller: one card at a time ----
    sub(CTRL, "    private boolean mSelBlock = false;\n",
        "    private boolean mSelBlock = false;\n    /** Selection limits {x1, y1, x2, y2} of the card the selection started in; null = unlimited. */\n    private int[] mBounds = null;\n")
    rsub(CTRL, r"    public void setInitialTextSelectionPosition\(MotionEvent event\) \{.*?(?=    public void setActionModeCallBacks\(\) \{)",
         INIT_METHOD, flags=re.S)
    sub(CTRL, "            if (mSelY1 > mSelY2) {\n                mSelY1 = mSelY2;\n            }\n",
        CLAMP_START + "            if (mSelY1 > mSelY2) {\n                mSelY1 = mSelY2;\n            }\n")
    sub(CTRL, "            if (mSelY1 > mSelY2) {\n                mSelY2 = mSelY1;\n            }\n",
        CLAMP_END + "            if (mSelY1 > mSelY2) {\n                mSelY2 = mSelY1;\n            }\n")
    sub(CTRL, "    public void decrementYTextSelectionCursors(int decrement) {\n        mSelY1 -= decrement;\n        mSelY2 -= decrement;\n",
        "    public void decrementYTextSelectionCursors(int decrement) {\n        mSelY1 -= decrement;\n        mSelY2 -= decrement;\n"
        "        if (mBounds != null) {\n            mBounds[1] -= decrement;\n            mBounds[3] -= decrement;\n        }\n")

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
        "            if (sCardsEnabled && selx2 >= 0) selx2 = Math.min(selx2, md3LastTextColumn(line, charsUsedInLine));\n\n"
        "            long lastRunStyle = 0;")
    insert_before(TR, "    private void drawTextRun(", TEXT_END)

    # ---- handles: centred drop, no left/right flipping at the screen edge ----
    sub(HANDLE, "mHotspotX = (handleWidth * 3) / (float) 4;", "mHotspotX = handleWidth / 2f;")
    sub(HANDLE, "mHotspotX = handleWidth / (float) 4;", "mHotspotX = handleWidth * 0.5f;")

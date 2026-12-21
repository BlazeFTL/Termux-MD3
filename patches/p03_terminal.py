import re
import lib
from lib import sub, rsub, insert_before

EMU = "terminal-emulator/src/main/java/com/termux/terminal/"
VIEW = "terminal-view/src/main/java/com/termux/view/"

EMU_BLOCK = r'''    // ===================== MD3 blocks: OSC 133 shell integration =====================
    public static final byte BLOCK_NONE = 0;
    public static final byte BLOCK_COMMAND = 1;
    public static final byte BLOCK_OUTPUT = 2;

    /** Receives every command the user ran (needs shell integration). */
    public interface CommandListener {
        void onCommandCaptured(String command);
    }

    public static volatile CommandListener sCommandListener;

    /** Receives a command the user wants to edit (card long-press, history); the app puts it in its input box. */
    public interface EditListener {
        void onEditCommand(String command);
    }

    public static volatile EditListener sEditListener;

    private byte mBlockMode = BLOCK_NONE;
    private int mBlockSeq = 0;
    private boolean mBlocksEnabled = false;
    private boolean mAtPrompt = false;
    private String mLastCommand;
    /** True between "command started" and the first output: the row under the command stays an empty gap. */
    private boolean mSpacerPending = false;

    public boolean areBlocksEnabled() {
        return mBlocksEnabled;
    }

    public boolean isAtPrompt() {
        return mAtPrompt;
    }

    public int getBlockSeq() {
        return mBlockSeq;
    }

    public String getLastCommand() {
        return mLastCommand;
    }

    private void md3TagCursorRow() {
        if (!mBlocksEnabled || mBlockMode == BLOCK_NONE || mScreen != mMainBuffer) return;
        mScreen.setBlock(mCursorRow, mBlockMode, mBlockSeq);
    }

    /** First output after a command: move one row down so the empty row stays as the gap above the output card. */
    private void md3ResolveSpacer() {
        if (!mSpacerPending) return;
        mSpacerPending = false;
        if (!mBlocksEnabled || mBlockMode != BLOCK_OUTPUT || mScreen != mMainBuffer) return;
        mAboutToAutoWrap = false;
        mCursorCol = 0;
        md3DoLinefeed();
        md3TagCursorRow();
    }

    private void md3HandleShellMark(String param) {
        if (param == null || param.isEmpty() || mScreen != mMainBuffer) return;
        switch (param.charAt(0)) {
            case 'A':
                mSpacerPending = false;
                mBlocksEnabled = true;
                mBlockSeq++;
                mBlockMode = BLOCK_COMMAND;
                mAtPrompt = true;
                md3TagCursorRow();
                break;
            case 'B':
                if (!mBlocksEnabled) break;
                mBlockMode = BLOCK_COMMAND;
                mAtPrompt = true;
                md3TagCursorRow();
                mScreen.setPromptEndCol(mCursorRow, mCursorCol);
                break;
            case 'C':
                if (!mBlocksEnabled) break;
                // Multi-line input: every further C carries the previous command's exit status.
                if (mBlockMode == BLOCK_OUTPUT && !mSpacerPending && md3ExitCode(param) != 0) md3MarkOutputFailed();
                md3CaptureCommand();
                mAtPrompt = false;
                mBlockMode = BLOCK_OUTPUT;
                if (mCursorCol == 0) {
                    // Keep the row under the typed command empty: it is the gap between the command card and the
                    // output card. The output card starts one row lower, when the first output arrives.
                    mScreen.setBlock(mCursorRow, BLOCK_NONE, 0);
                    mSpacerPending = true;
                } else {
                    md3TagCursorRow();
                }
                break;
            case 'D': {
                if (!mBlocksEnabled) break;
                // Spacer still pending = the last command printed nothing, so it has no card to mark.
                boolean silent = mSpacerPending;
                mSpacerPending = false;
                int code = md3ExitCode(param);
                if (mBlockMode == BLOCK_OUTPUT && mCursorCol != 0) {
                    mAboutToAutoWrap = false;
                    mCursorCol = 0;
                    doLinefeed();
                }
                if (mBlockMode == BLOCK_OUTPUT && mCursorCol == 0 && mScreen.getBlockKind(mCursorRow) == BLOCK_OUTPUT
                    && mScreen.getSelectedText(0, mCursorRow, mColumns - 1, mCursorRow).isEmpty()) {
                    // Trailing blank row (after the final newline) is the gap between cards, not part of the output.
                    mScreen.setBlock(mCursorRow, BLOCK_NONE, 0);
                }
                if (code != 0 && !silent && mBlockMode == BLOCK_OUTPUT) md3MarkOutputFailed();
                mAtPrompt = false;
                mBlockMode = BLOCK_NONE;
                break;
            }
            default:
                break;
        }
    }

    private static int md3ExitCode(String mark) {
        int semi = mark.indexOf(';');
        if (semi < 0) return 0;
        try {
            return Integer.parseInt(mark.substring(semi + 1).trim());
        } catch (NumberFormatException e) {
            return 0;
        }
    }

    /** Marks only the card right above the cursor, not earlier cards of the same input. */
    private void md3MarkOutputFailed() {
        int min = -mScreen.getActiveTranscriptRows();
        boolean marked = false;
        for (int r = mCursorRow, n = 0; r >= min && n < 20000; r--, n++) {
            byte k = mScreen.getBlockKind(r);
            int id = mScreen.getBlockId(r);
            if (k == BLOCK_OUTPUT && id == mBlockSeq) {
                mScreen.setBlockFailed(r, true);
                marked = true;
            } else if (marked || (id != mBlockSeq && k != BLOCK_NONE)) {
                break;
            }
        }
    }

    private void md3CaptureCommand() {
        try {
            int endRow = (mCursorCol == 0) ? mCursorRow - 1 : mCursorRow;
            int min = -mScreen.getActiveTranscriptRows();
            int startRow = Integer.MIN_VALUE;
            int startCol = 0;
            for (int r = endRow; r >= min && endRow - r < 200; r--) {
                if (mScreen.getBlockKind(r) == BLOCK_COMMAND && mScreen.getBlockId(r) == mBlockSeq) {
                    int pe = mScreen.getPromptEndCol(r);
                    if (pe >= 0) {
                        startRow = r;
                        startCol = pe;
                        break;
                    }
                } else if (r < endRow) {
                    break;
                }
            }
            if (startRow == Integer.MIN_VALUE || endRow < startRow) return;
            String text = mScreen.getSelectedText(startCol, startRow, mColumns - 1, endRow, true, true).trim();
            if (text.isEmpty()) return;
            mLastCommand = text;
            CommandListener l = sCommandListener;
            if (l != null) l.onCommandCaptured(text);
        } catch (RuntimeException ignored) {
        }
    }

    /** Contiguous rows {first, last} of the card at {@code row}, or null. */
    public int[] getBlockRange(int row) {
        if (!mBlocksEnabled || mScreen != mMainBuffer) return null;
        byte k = mScreen.getBlockKind(row);
        if (k == BLOCK_NONE) return null;
        int id = mScreen.getBlockId(row);
        int top = row;
        int bottom = row;
        int min = -mScreen.getActiveTranscriptRows();
        while (top - 1 >= min && mScreen.getBlockKind(top - 1) == k && mScreen.getBlockId(top - 1) == id) top--;
        while (bottom + 1 < mRows && mScreen.getBlockKind(bottom + 1) == k && mScreen.getBlockId(bottom + 1) == id) bottom++;
        return new int[]{top, bottom};
    }

    /** Last column (inclusive) holding a printing character on {@code row}, or -1 for a blank row. */
    public int getLastTextColumn(int row) {
        TerminalRow r = mScreen.mLines[mScreen.externalToInternalRow(row)];
        if (r == null) return -1;
        char[] line = r.mText;
        int used = r.getSpaceUsed();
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

    /** Printing column on {@code row} nearest to {@code col}, or -1 when the row has no text. */
    public int snapToText(int row, int col) {
        TerminalRow r = mScreen.mLines[mScreen.externalToInternalRow(row)];
        if (r == null) return -1;
        col = Math.max(0, Math.min(col, mColumns - 1));
        char[] line = r.mText;
        int used = r.getSpaceUsed();
        int c = 0;
        int best = -1;
        int bestDist = Integer.MAX_VALUE;
        for (int i = 0; i < used; ) {
            char ch = line[i];
            int cp = ch;
            int n = 1;
            if (Character.isHighSurrogate(ch) && i + 1 < used) {
                cp = Character.toCodePoint(ch, line[i + 1]);
                n = 2;
            }
            int w = WcWidth.width(cp);
            if (w > 0 && cp != ' ') {
                int d = col < c ? c - col : (col > c + w - 1 ? col - (c + w - 1) : 0);
                if (d < bestDist) {
                    bestDist = d;
                    best = d == 0 ? col : (col < c ? c : c + w - 1);
                }
            }
            c += w;
            i += n;
        }
        return best;
    }

    /** Selection {x1, y1, x2, y2} covering the card at {@code row}: typed command (no prompt) or whole output. */
    public int[] getBlockSelection(int row) {
        int[] range = getBlockRange(row);
        if (range == null) return null;
        byte k = mScreen.getBlockKind(row);
        int x1 = 0;
        int y1 = range[0];
        if (k == BLOCK_COMMAND) {
            for (int r = range[0]; r <= range[1]; r++) {
                int pe = mScreen.getPromptEndCol(r);
                if (pe >= 0) {
                    y1 = r;
                    x1 = Math.min(pe, mColumns - 1);
                    break;
                }
            }
        }
        int y2 = range[1];
        while (y2 > y1 && mScreen.getSelectedText(0, y2, mColumns - 1, y2).isEmpty()) y2--;
        return new int[]{x1, y1, Math.max(x1, getLastTextColumn(y2)), y2};
    }

    public String getBlockText(int row) {
        int[] s = getBlockSelection(row);
        if (s == null) return null;
        String t = mScreen.getSelectedText(s[0], s[1], s[2], s[3], true, true);
        int end = t.length();
        while (end > 0 && Character.isWhitespace(t.charAt(end - 1))) end--;
        return t.substring(0, end);
    }

    /** The typed command of a finished command card, else null. */
    public String getCommandAtRow(int row) {
        if (!mBlocksEnabled || mScreen != mMainBuffer) return null;
        if (mScreen.getBlockKind(row) != BLOCK_COMMAND) return null;
        if (mAtPrompt && mScreen.getBlockId(row) == mBlockSeq) return null;
        String t = getBlockText(row);
        return (t == null || t.trim().isEmpty()) ? null : t.trim();
    }

    public String getLastOutputText() {
        if (!mBlocksEnabled || mScreen != mMainBuffer) return null;
        int min = -mScreen.getActiveTranscriptRows();
        for (int r = mRows - 1; r >= min; r--) {
            if (mScreen.getBlockKind(r) == BLOCK_OUTPUT) return getBlockText(r);
        }
        return null;
    }

    /** Replace the current prompt input with {@code command}; optionally run it. */
    public boolean md3FillPrompt(String command, boolean run) {
        if (!run && command != null) {
            EditListener l = sEditListener;
            if (l != null) {
                l.onEditCommand(command);
                return true;
            }
        }
        if (!mAtPrompt || command == null) return false;
        mSession.write("\001\013");
        paste(command);
        if (run) mSession.write("\r");
        return true;
    }
    // ================================================================================

    private void doLinefeed() {
        md3ResolveSpacer();
        md3DoLinefeed();
        md3TagCursorRow();
    }

'''

RENDER_FIELDS = '''    // ---- MD3 cards (configured by the app at startup) ----
    public static boolean sCardsEnabled = false;
    public static int sPadLeft = 0;
    public static int sPadRight = 0;
    public static int sPadTop = 0;
    /** Extra pixels added to every row; the text is centred in the row so cards get breathing room. */
    public static int sLineExtra = 0;
    /** True while the app's input box owns typing: the idle prompt row gets no card and no cursor. */
    public static boolean sHideIdlePrompt = false;
    public static int sPageColor = 0xFFF8F5F2;
    public static int sCmdFill = 0xFFE2E0FF;
    public static int sCmdStroke = 0;
    public static int sOutFill = 0xFFFFFFFF;
    public static int sOutStroke = 0xFFC7C5D0;
    public static int sErrStroke = 0xFFBA1A1A;
    public static float sCardMargin = 12f;
    public static float sCardRadius = 30f;
    public static float sCardGap = 8f;
    public static float sCardExt = 10f;
    public static float sCardStroke = 2f;
    private final Paint mCardPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF mCardRect = new RectF();

'''

RENDER_METHOD = '''    private void drawCards(TerminalEmulator emulator, Canvas canvas, int topRow, int endRow) {
        if (!sCardsEnabled || !emulator.areBlocksEnabled() || emulator.isAlternateBufferActive()) return;
        final TerminalBuffer screen = emulator.getScreen();
        final float width = canvas.getWidth();
        final float height = canvas.getHeight();
        final float y0 = mFontLineSpacingAndAscent + sPadTop;
        int row = topRow;
        while (row < endRow) {
            final byte kind = screen.getBlockKind(row);
            if (kind == 0) {
                row++;
                continue;
            }
            final int id = screen.getBlockId(row);
            int last = row;
            while (last + 1 < endRow && screen.getBlockKind(last + 1) == kind && screen.getBlockId(last + 1) == id) last++;
            if (sHideIdlePrompt && kind == TerminalEmulator.BLOCK_COMMAND && emulator.isAtPrompt() && id == emulator.getBlockSeq()) {
                row = last + 1;
                continue;
            }
            final boolean openTop = row == topRow && screen.getBlockKind(row - 1) == kind && screen.getBlockId(row - 1) == id;
            final boolean openBottom = last == endRow - 1 && screen.getBlockKind(last + 1) == kind && screen.getBlockId(last + 1) == id;
            float top = y0 + (row - topRow) * mFontLineSpacing;
            float bottom = y0 + (last - topRow + 1) * mFontLineSpacing;
            if (openTop) top = -sCardRadius * 2f;
            else if (screen.getBlockKind(row - 1) == 0) top -= sCardExt;
            else top += sCardGap / 2f;
            if (openBottom) bottom = height + sCardRadius * 2f;
            else if (screen.getBlockKind(last + 1) == 0) bottom += sCardExt;
            else bottom -= sCardGap / 2f;

            final boolean isCommand = kind == TerminalEmulator.BLOCK_COMMAND;
            mCardRect.set(sCardMargin, top, width - sCardMargin, bottom);
            mCardPaint.setStyle(Paint.Style.FILL);
            mCardPaint.setColor(isCommand ? sCmdFill : sOutFill);
            canvas.drawRoundRect(mCardRect, sCardRadius, sCardRadius, mCardPaint);
            final boolean failed = !isCommand && screen.isBlockFailed(row);
            final int stroke = isCommand ? sCmdStroke : (failed ? sErrStroke : sOutStroke);
            if (stroke != 0) {
                mCardPaint.setStyle(Paint.Style.STROKE);
                mCardPaint.setStrokeWidth(failed ? sCardStroke * 1.5f : sCardStroke);
                mCardPaint.setColor(stroke);
                mCardRect.inset(sCardStroke / 2f, sCardStroke / 2f);
                canvas.drawRoundRect(mCardRect, sCardRadius, sCardRadius, mCardPaint);
            }
            row = last + 1;
        }
    }

'''

BUFFER_METHODS = '''    public byte getBlockKind(int externalRow) {
        if (externalRow < -mActiveTranscriptRows || externalRow >= mScreenRows) return 0;
        TerminalRow r = mLines[externalToInternalRow(externalRow)];
        return r == null ? 0 : r.mBlockKind;
    }

    public int getBlockId(int externalRow) {
        if (externalRow < -mActiveTranscriptRows || externalRow >= mScreenRows) return 0;
        TerminalRow r = mLines[externalToInternalRow(externalRow)];
        return r == null ? 0 : r.mBlockId;
    }

    public boolean isBlockFailed(int externalRow) {
        if (externalRow < -mActiveTranscriptRows || externalRow >= mScreenRows) return false;
        TerminalRow r = mLines[externalToInternalRow(externalRow)];
        return r != null && r.mBlockFailed;
    }

    public int getPromptEndCol(int externalRow) {
        if (externalRow < -mActiveTranscriptRows || externalRow >= mScreenRows) return -1;
        TerminalRow r = mLines[externalToInternalRow(externalRow)];
        return r == null ? -1 : r.mPromptEndCol;
    }

    public void setBlock(int externalRow, byte kind, int id) {
        if (externalRow < 0 || externalRow >= mScreenRows) return;
        TerminalRow r = allocateFullLineIfNecessary(externalToInternalRow(externalRow));
        r.mBlockKind = kind;
        r.mBlockId = id;
    }

    public void setBlockFailed(int externalRow, boolean failed) {
        if (externalRow < -mActiveTranscriptRows || externalRow >= mScreenRows) return;
        TerminalRow r = mLines[externalToInternalRow(externalRow)];
        if (r != null) r.mBlockFailed = failed;
    }

    public void setPromptEndCol(int externalRow, int col) {
        if (externalRow < 0 || externalRow >= mScreenRows) return;
        allocateFullLineIfNecessary(externalToInternalRow(externalRow)).mPromptEndCol = col;
    }

'''


def run():
    # ---- TerminalRow ----
    sub(EMU + "TerminalRow.java",
        "    public boolean mHasTerminalBitmap;\n",
        "    public boolean mHasTerminalBitmap;\n"
        "    /** MD3 block metadata: 0 none, 1 prompt/command, 2 output. */\n"
        "    public byte mBlockKind;\n"
        "    public int mBlockId;\n"
        "    public boolean mBlockFailed;\n"
        "    /** Column where user input starts on the row where the prompt ended, else -1. */\n"
        "    public int mPromptEndCol = -1;\n")
    sub(EMU + "TerminalRow.java",
        "        mHasTerminalBitmap = false;\n        mLineWrap = false;\n    }",
        "        mHasTerminalBitmap = false;\n        mLineWrap = false;\n"
        "        mBlockKind = 0;\n        mBlockId = 0;\n        mBlockFailed = false;\n        mPromptEndCol = -1;\n    }")

    # ---- TerminalBuffer ----
    insert_before(EMU + "TerminalBuffer.java", "    public TerminalRow allocateFullLineIfNecessary(int row) {", BUFFER_METHODS)
    sub(EMU + "TerminalBuffer.java",
        "            if (sx + w == mColumns && val == ' ') {\n                clearLineWrap(sy + y);\n            }",
        "            if (sx + w == mColumns && val == ' ') {\n                clearLineWrap(sy + y);\n"
        "                if (sx == 0) {\n"
        "                    TerminalRow md3Row = mLines[externalToInternalRow(sy + y)];\n"
        "                    if (md3Row != null) {\n"
        "                        md3Row.mBlockKind = 0;\n                        md3Row.mBlockId = 0;\n"
        "                        md3Row.mBlockFailed = false;\n                        md3Row.mPromptEndCol = -1;\n"
        "                    }\n                }\n            }")

    # ---- TerminalEmulator ----
    e = EMU + "TerminalEmulator.java"
    sub(e, "    private void doLinefeed() {\n        boolean belowScrollingRegion",
        EMU_BLOCK + "    private void md3DoLinefeed() {\n        boolean belowScrollingRegion")
    sub(e, "        mScreen.setChar(column, mCursorRow, codePoint, getStyle());\n",
        "        md3ResolveSpacer();\n        md3TagCursorRow();\n        mScreen.setChar(column, mCursorRow, codePoint, getStyle());\n")
    sub(e, "            case 0: // Change icon name and window title to T.\n",
        "            case 133: // Shell integration marks (prompt/command/output), used for MD3 cards.\n"
        "                md3HandleShellMark(textParameter);\n"
        "                break;\n"
        "            case 0: // Change icon name and window title to T.\n")

    # ---- TerminalRenderer ----
    r = VIEW + "TerminalRenderer.java"
    sub(r, "    private final float[] asciiMeasures = new float[127];\n",
        "    private final float[] asciiMeasures = new float[127];\n\n" + RENDER_FIELDS)
    sub(r, "        float heightOffset = mFontLineSpacingAndAscent;\n        for (int row = topRow; row < endRow; row++) {",
        "        drawCards(mEmulator, canvas, topRow, endRow);\n"
        "        canvas.save();\n"
        "        canvas.translate(sPadLeft, sPadTop);\n\n"
        "        float heightOffset = mFontLineSpacingAndAscent;\n        for (int row = topRow; row < endRow; row++) {")
    sub(r, "        }\n    }\n\n    private void drawTextRun(",
        "        }\n        canvas.restore();\n    }\n\n" + RENDER_METHOD + "    private void drawTextRun(")

    sub(r, "        final boolean cursorVisible = mEmulator.shouldCursorBeVisible();\n",
        "        final boolean cursorVisible = mEmulator.shouldCursorBeVisible()\n"
        "            && !(sHideIdlePrompt && mEmulator.isAtPrompt() && !mEmulator.isAlternateBufferActive());\n")

    sub(r, "        mFontLineSpacing = (int) Math.ceil(mTextPaint.getFontSpacing());\n",
        "        mFontLineSpacing = (int) Math.ceil(mTextPaint.getFontSpacing()) + sLineExtra;\n")
    sub(r, "canvas.drawTextRun(text, startCharIndex, runWidthChars, startCharIndex, runWidthChars, left, y - mFontLineSpacingAndAscent, false, mTextPaint);",
        "canvas.drawTextRun(text, startCharIndex, runWidthChars, startCharIndex, runWidthChars, left, y - mFontLineSpacingAndAscent + sLineExtra / 2f, false, mTextPaint);")
    sub(r, "canvas.drawText(text, startCharIndex, runWidthChars, left, y - mFontLineSpacingAndAscent, mTextPaint);",
        "canvas.drawText(text, startCharIndex, runWidthChars, left, y - mFontLineSpacingAndAscent + sLineExtra / 2f, mTextPaint);")

    # ---- TerminalView: horizontal padding ----
    v = VIEW + "TerminalView.java"
    sub(v, "canvas.drawColor(0XFF000000);", "canvas.drawColor(TerminalRenderer.sPageColor);")
    sub(v, "int newColumns = Math.max(4, (int) (viewWidth / mRenderer.mFontWidth));",
        "int newColumns = Math.max(4, (int) ((viewWidth - TerminalRenderer.sPadLeft - TerminalRenderer.sPadRight) / mRenderer.mFontWidth));")
    sub(v, "int newRows = Math.max(4, (viewHeight - mRenderer.mFontLineSpacingAndAscent) / mRenderer.mFontLineSpacing);",
        "int newRows = Math.max(4, (viewHeight - TerminalRenderer.sPadTop - mRenderer.mFontLineSpacingAndAscent) / mRenderer.mFontLineSpacing);")
    sub(v, "int row = (int) ((event.getY() - mRenderer.mFontLineSpacingAndAscent) / mRenderer.mFontLineSpacing);",
        "int row = (int) ((event.getY() - TerminalRenderer.sPadTop - mRenderer.mFontLineSpacingAndAscent) / mRenderer.mFontLineSpacing);")
    sub(v, "        return Math.round((cy - mTopRow) * mRenderer.mFontLineSpacing);",
        "        return Math.round((cy - mTopRow) * mRenderer.mFontLineSpacing) + TerminalRenderer.sPadTop;")
    sub(v, "        return (int) (((y - 40) / mRenderer.mFontLineSpacing) + mTopRow);",
        "        return (int) (((y - 40 - TerminalRenderer.sPadTop) / mRenderer.mFontLineSpacing) + mTopRow);")
    sub(v, "int column = (int) (event.getX() / mRenderer.mFontWidth);",
        "int column = Math.max(0, (int) ((event.getX() - TerminalRenderer.sPadLeft) / mRenderer.mFontWidth));")
    sub(v, "        return (int) (x / mRenderer.mFontWidth);",
        "        return Math.max(0, (int) ((x - TerminalRenderer.sPadLeft) / mRenderer.mFontWidth));")
    sub(v, "        return Math.round(cx * mRenderer.mFontWidth);",
        "        return Math.round(cx * mRenderer.mFontWidth) + TerminalRenderer.sPadLeft;")

    # ---- Selection controller ----
    c = VIEW + "textselection/TextSelectionCursorController.java"
    sub(c, "import com.termux.view.R;\n", "import com.termux.view.R;\nimport com.termux.view.TerminalRenderer;\n")
    sub(c, "    private ActionMode mActionMode;\n    public final int ACTION_COPY = 1;",
        "    private ActionMode mActionMode;\n    private boolean mSelBlock = false;\n    public final int ACTION_COPY = 1;")
    sub(c, "    public final int ACTION_MORE = 3;\n",
        "    public final int ACTION_MORE = 3;\n    public final int ACTION_BLOCK = 4;\n    public final int ACTION_SHARE = 5;\n"
        "    public final int ACTION_EDIT = 6;\n    public final int ACTION_RUN = 7;\n")
    sub(c, "        TerminalBuffer screen = terminalView.mEmulator.getScreen();\n        if (!\" \".equals(",
        "        TerminalBuffer screen = terminalView.mEmulator.getScreen();\n"
        "        mSelBlock = false;\n"
        "        if (!\" \".equals(")
    sub(c, "                menu.add(Menu.NONE, ACTION_PASTE, Menu.NONE, R.string.paste_text).setEnabled(clipboard != null && clipboard.hasPrimaryClip()).setShowAsAction(show);\n"
           "                menu.add(Menu.NONE, ACTION_MORE, Menu.NONE, R.string.text_selection_more);\n",
        "                if (terminalView.mEmulator.getCommandAtRow(mSelY1) != null) {\n"
        "                    menu.add(Menu.NONE, ACTION_EDIT, Menu.NONE, R.string.md3_edit).setShowAsAction(show);\n"
        "                    menu.add(Menu.NONE, ACTION_RUN, Menu.NONE, R.string.md3_run).setShowAsAction(show);\n"
        "                }\n"
        "                if (!mSelBlock && terminalView.mEmulator.getBlockSelection(mSelY1) != null) {\n"
        "                    menu.add(Menu.NONE, ACTION_BLOCK, Menu.NONE, R.string.md3_select_block).setShowAsAction(show);\n"
        "                }\n"
        "                menu.add(Menu.NONE, ACTION_SHARE, Menu.NONE, R.string.md3_share);\n"
        "                menu.add(Menu.NONE, ACTION_PASTE, Menu.NONE, R.string.paste_text).setEnabled(clipboard != null && clipboard.hasPrimaryClip()).setShowAsAction(show);\n"
        "                menu.add(Menu.NONE, ACTION_MORE, Menu.NONE, R.string.text_selection_more);\n")
    sub(c, "                    case ACTION_MORE:\n                        // We first store",
        "                    case ACTION_BLOCK: {\n"
        "                        int[] bs = terminalView.mEmulator.getBlockSelection(mSelY1);\n"
        "                        if (bs != null) {\n"
        "                            mSelX1 = bs[0];\n                            mSelY1 = bs[1];\n                            mSelX2 = bs[2];\n                            mSelY2 = bs[3];\n"
        "                            mSelBlock = true;\n"
        "                            mStartHandle.positionAtCursor(mSelX1, mSelY1, true);\n"
        "                            mEndHandle.positionAtCursor(mSelX2 + 1, mSelY2, true);\n"
        "                            terminalView.invalidate();\n"
        "                            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M && mActionMode != null) mActionMode.invalidateContentRect();\n"
        "                        }\n"
        "                        break;\n                    }\n"
        "                    case ACTION_SHARE: {\n"
        "                        String shareText = getSelectedText();\n"
        "                        terminalView.stopTextSelectionMode();\n"
        "                        android.content.Intent send = new android.content.Intent(android.content.Intent.ACTION_SEND);\n"
        "                        send.setType(\"text/plain\");\n"
        "                        send.putExtra(android.content.Intent.EXTRA_TEXT, shareText);\n"
        "                        android.content.Intent chooser = android.content.Intent.createChooser(send, null);\n"
        "                        chooser.addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK);\n"
        "                        terminalView.getContext().startActivity(chooser);\n"
        "                        break;\n                    }\n"
        "                    case ACTION_EDIT:\n"
        "                    case ACTION_RUN: {\n"
        "                        String cmd = terminalView.mEmulator.getCommandAtRow(mSelY1);\n"
        "                        boolean runIt = item.getItemId() == ACTION_RUN;\n"
        "                        terminalView.stopTextSelectionMode();\n"
        "                        if (cmd != null) terminalView.mEmulator.md3FillPrompt(cmd, runIt);\n"
        "                        break;\n                    }\n"
        "                    case ACTION_MORE:\n                        // We first store")
    rsub(c, r"                int x1 = Math\.round\(mSelX1 \* terminalView\.mRenderer\.getFontWidth\(\)\);.*?outRect\.set\(x1, top, x2, bottom\);",
         "                float fw = terminalView.mRenderer.getFontWidth();\n"
         "                int ls = terminalView.mRenderer.getFontLineSpacing();\n"
         "                int x1 = Math.round(mSelX1 * fw) + TerminalRenderer.sPadLeft;\n"
         "                int x2 = Math.round((mSelX2 + 1) * fw) + TerminalRenderer.sPadLeft;\n"
         "                int y1 = (mSelY1 - terminalView.getTopRow()) * ls + TerminalRenderer.sPadTop;\n"
         "                int y2 = (mSelY2 + 1 - terminalView.getTopRow()) * ls + TerminalRenderer.sPadTop + mHandleHeight;\n"
         "                int viewH = terminalView.getHeight();\n"
         "                if (x2 <= x1) x2 = x1 + 1;\n"
         "                if (y1 < 0) y1 = 0;\n"
         "                if (y2 > viewH) y2 = viewH;\n"
         "                if (y2 <= y1) y2 = Math.min(viewH, y1 + ls);\n"
         "                outRect.set(x1, y1, x2, y2);",
         flags=re.S)

    sub("terminal-view/src/main/res/values/strings.xml",
        '  <string name="text_selection_more">More…</string>\n',
        '  <string name="text_selection_more">More…</string>\n'
        '  <string name="md3_select_block">Block</string>\n'
        '  <string name="md3_edit">Edit</string>\n'
        '  <string name="md3_run">Run</string>\n'
        '  <string name="md3_share">Share</string>\n')

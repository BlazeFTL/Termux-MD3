from lib import sub, insert_before

VIEW = "terminal-view/src/main/java/com/termux/view/"
TV = VIEW + "TerminalView.java"
TR = VIEW + "TerminalRenderer.java"

FIELDS = '''\
    public static float sCopySize = 0f;
    public static int sCopyIcon = 0xFF4F4539;
    public static int sCopyTint = 0xFF231F1C;

    float mScrollOffset = 0f;
    Object mPressedKey;
    Object mCopiedKey;
    private static final int MAX_BUTTONS = 96;
    private final float[] mButtonX = new float[MAX_BUTTONS];
    private final float[] mButtonY = new float[MAX_BUTTONS];
    private final int[] mButtonRow = new int[MAX_BUTTONS];
    private final Object[] mButtonKey = new Object[MAX_BUTTONS];
    private int mButtonCount = 0;
    private final Paint mIconPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final android.graphics.Path mIconPath = new android.graphics.Path();

'''

BUTTONS = '''    int copyButtonAt(float x, float y) {
        final float slop = sCopySize * 0.25f;
        for (int i = 0; i < mButtonCount; i++) {
            if (x >= mButtonX[i] - slop && x <= mButtonX[i] + sCopySize + slop
                && y >= mButtonY[i] - slop && y <= mButtonY[i] + sCopySize + slop) return i;
        }
        return -1;
    }

    int copyButtonRow(int i) {
        return mButtonRow[i];
    }

    Object copyButtonKey(int i) {
        return mButtonKey[i];
    }

    private Object cardKey(TerminalBuffer screen, int row) {
        final byte kind = screen.getBlockKind(row);
        final int id = screen.getBlockId(row);
        final int min = -screen.getActiveTranscriptRows();
        while (row - 1 >= min && screen.getBlockKind(row - 1) == kind && screen.getBlockId(row - 1) == id) row--;
        return screen.allocateFullLineIfNecessary(screen.externalToInternalRow(row));
    }

    private void drawCopyButton(Canvas canvas, float top, float bottom, float width, float height, int row, Object key) {
        if (sCopySize <= 0 || mButtonCount >= MAX_BUTTONS) return;
        final float size = Math.min(sCopySize, bottom - top);
        final float inset = sCopySize * 0.12f;
        final float pad = Math.min(inset, (bottom - top - size) / 2f);
        final float x = width - sCardMargin - inset - size;
        final float y = Math.min(Math.max(top + pad, inset), bottom - pad - size);
        if (size <= 0 || y + size <= 0 || y >= height) return;

        mButtonX[mButtonCount] = x;
        mButtonY[mButtonCount] = y;
        mButtonRow[mButtonCount] = row;
        mButtonKey[mButtonCount] = key;
        mButtonCount++;

        mIconPaint.setStyle(Paint.Style.FILL);
        mIconPaint.setColor((sCopyTint & 0x00FFFFFF) | (key == mPressedKey ? 0x2E000000 : 0x0F000000));
        mCardRect.set(x, y, x + size, y + size);
        canvas.drawRoundRect(mCardRect, size * 0.32f, size * 0.32f, mIconPaint);

        final float glyph = size * 0.66f;
        canvas.save();
        canvas.translate(x + (size - glyph) / 2f, y + (size - glyph) / 2f);
        canvas.scale(glyph / 24f, glyph / 24f);
        mIconPaint.setStyle(Paint.Style.STROKE);
        mIconPaint.setStrokeWidth(2f);
        mIconPaint.setStrokeCap(Paint.Cap.ROUND);
        mIconPaint.setStrokeJoin(Paint.Join.ROUND);
        mIconPaint.setColor(sCopyIcon);
        mIconPath.rewind();
        if (key == mCopiedKey) {
            mIconPath.moveTo(5f, 12.5f);
            mIconPath.lineTo(10f, 17.5f);
            mIconPath.lineTo(19f, 7f);
        } else {
            mCardRect.set(8.5f, 8.5f, 20f, 20f);
            mIconPath.addRoundRect(mCardRect, 2.5f, 2.5f, android.graphics.Path.Direction.CW);
            mIconPath.moveTo(15.5f, 4f);
            mIconPath.lineTo(6f, 4f);
            mIconPath.quadTo(4f, 4f, 4f, 6f);
            mIconPath.lineTo(4f, 15.5f);
        }
        canvas.drawPath(mIconPath, mIconPaint);
        canvas.restore();
    }

'''

VIEW_FIELDS = '''\
    float mScrollOffsetPx = 0f;
    private boolean mCopyArmed = false;
    private boolean mStoppedFling = false;
    private String mCopyText;
    private Object mCopyKey;
    private float mCopyDownX;
    private float mCopyDownY;
    private int mCarryVelocity = 0;

    private final Runnable mMd3Fling = new Runnable() {
        @Override
        public void run() {
            if (!md3CanSmoothScroll() || !mScroller.computeScrollOffset()) return;
            final int y = mScroller.getCurrY();
            md3ScrollToPx(y);
            final boolean atEnd = mScroller.getFinalY() > mScroller.getStartY()
                ? y >= 0
                : y <= -mEmulator.getScreen().getActiveTranscriptRows() * mRenderer.mFontLineSpacing;
            if (atEnd) mScroller.forceFinished(true);
            else if (!mScroller.isFinished()) postOnAnimation(this);
        }
    };

    private final Runnable mMd3ClearCopied = new Runnable() {
        @Override
        public void run() {
            if (mRenderer != null) mRenderer.mCopiedKey = null;
            invalidate();
        }
    };

'''

VIEW_METHODS = '''    private boolean md3CanSmoothScroll() {
        return mEmulator != null && mRenderer != null && !mEmulator.isMouseTrackingActive()
            && !mEmulator.isAlternateBufferActive();
    }

    private float md3ScrollPx() {
        return mTopRow * mRenderer.mFontLineSpacing + mScrollOffsetPx;
    }

    private void md3ScrollToPx(float position) {
        final int line = mRenderer.mFontLineSpacing;
        final float min = -mEmulator.getScreen().getActiveTranscriptRows() * (float) line;
        position = Math.max(min, Math.min(0f, position));
        final int top = (int) Math.floor(position / line);
        setTopRow(top);
        mScrollOffsetPx = top < 0 ? position - top * (float) line : 0f;
        awakenScrollBars();
        invalidate();
    }

    private void md3Fling(float velocityY, boolean quick) {
        final float scale = 0.25f * (float) Math.pow(mRenderer.mFontLineSpacing, 0.576);
        int velocity = -Math.round(velocityY * scale);
        if (quick && (long) velocity * mCarryVelocity > 0) velocity += mCarryVelocity;
        velocity = Math.max(-60000, Math.min(60000, velocity));
        mCarryVelocity = 0;
        removeCallbacks(mMd3Fling);
        mScroller.fling(0, Math.round(md3ScrollPx()), 0, velocity, 0, 0, Integer.MIN_VALUE, Integer.MAX_VALUE);
        postOnAnimation(mMd3Fling);
    }

    private void md3DisarmCopy() {
        mCopyArmed = false;
        mCopyText = null;
        if (mRenderer != null && mRenderer.mPressedKey != null) {
            mRenderer.mPressedKey = null;
            invalidate();
        }
    }

    private boolean md3HandleTouch(MotionEvent event) {
        switch (event.getActionMasked()) {
            case MotionEvent.ACTION_DOWN: {
                md3DisarmCopy();
                mStoppedFling = false;
                mCarryVelocity = 0;
                if (!mScroller.isFinished()) {
                    final float speed = mScroller.getCurrVelocity();
                    mCarryVelocity = (int) (speed * Math.signum(mScroller.getFinalY() - mScroller.getStartY()));
                    mStoppedFling = mRenderer != null && speed > mRenderer.mFontLineSpacing * 5;
                    mScroller.forceFinished(true);
                    removeCallbacks(mMd3Fling);
                    if (mStoppedFling) return false;
                }
                if (isSelectingText() || mRenderer == null || mEmulator.isAlternateBufferActive()) return false;
                int i = mRenderer.copyButtonAt(event.getX(), event.getY());
                if (i < 0) return false;
                mCopyText = mEmulator.getBlockText(mRenderer.copyButtonRow(i));
                mCopyKey = mRenderer.copyButtonKey(i);
                mCopyArmed = true;
                mCopyDownX = event.getX();
                mCopyDownY = event.getY();
                mRenderer.mPressedKey = mCopyKey;
                invalidate();
                return false;
            }
            case MotionEvent.ACTION_MOVE: {
                if (mCopyArmed) {
                    int slop = android.view.ViewConfiguration.get(getContext()).getScaledTouchSlop();
                    if (Math.abs(event.getX() - mCopyDownX) > slop || Math.abs(event.getY() - mCopyDownY) > slop)
                        md3DisarmCopy();
                }
                return false;
            }
            case MotionEvent.ACTION_UP: {
                if (!mCopyArmed) return false;
                String text = mCopyText;
                md3DisarmCopy();
                int slop = android.view.ViewConfiguration.get(getContext()).getScaledTouchSlop();
                if (isSelectingText()
                    || Math.abs(event.getX() - mCopyDownX) > slop || Math.abs(event.getY() - mCopyDownY) > slop
                    || event.getEventTime() - event.getDownTime() >= android.view.ViewConfiguration.getLongPressTimeout())
                    return false;
                MotionEvent cancel = MotionEvent.obtain(event);
                cancel.setAction(MotionEvent.ACTION_CANCEL);
                mGestureRecognizer.onTouchEvent(cancel);
                cancel.recycle();
                if (text != null && !text.isEmpty() && mTermSession != null) {
                    mTermSession.onCopyTextToClipboard(text);
                    performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP);
                    mRenderer.mCopiedKey = mCopyKey;
                    removeCallbacks(mMd3ClearCopied);
                    postDelayed(mMd3ClearCopied, 1200);
                    invalidate();
                }
                return true;
            }
            case MotionEvent.ACTION_POINTER_DOWN:
            case MotionEvent.ACTION_CANCEL:
                md3DisarmCopy();
                return false;
            default:
                return false;
        }
    }

'''


def run():
    insert_before(TR, "    private final Paint mCardPaint = new Paint(Paint.ANTI_ALIAS_FLAG);\n", FIELDS)
    insert_before(TR, "    private void drawCards(", BUTTONS)

    sub(TR, "        drawCards(mEmulator, canvas, topRow, endRow);\n"
            "        canvas.save();\n"
            "        canvas.translate(sPadLeft, sPadTop);\n",
            "        final float offset = mScrollOffset;\n"
            "        final int firstRow = offset > 0 ? Math.max(topRow - 1, -screen.getActiveTranscriptRows()) : topRow;\n"
            "        final int lastRow = offset > 0 ? Math.min(endRow + 2, mEmulator.mRows) : endRow;\n"
            "        mButtonCount = 0;\n"
            "        drawCards(mEmulator, canvas, topRow, firstRow, lastRow);\n"
            "        canvas.save();\n"
            "        canvas.translate(sPadLeft, sPadTop - offset);\n")
    sub(TR, "        float heightOffset = mFontLineSpacingAndAscent;\n"
            "        for (int row = topRow; row < endRow; row++) {",
            "        float heightOffset = mFontLineSpacingAndAscent + (firstRow - topRow) * mFontLineSpacing;\n"
            "        for (int row = firstRow; row < lastRow; row++) {")
    sub(TR, "private void drawCards(TerminalEmulator emulator, Canvas canvas, int topRow, int endRow) {",
            "private void drawCards(TerminalEmulator emulator, Canvas canvas, int topRow, int firstRow, int endRow) {")
    sub(TR, "final float y0 = mFontLineSpacingAndAscent + sPadTop;\n",
            "final float y0 = mFontLineSpacingAndAscent + sPadTop - mScrollOffset;\n")
    sub(TR, "        int row = topRow;\n        while (row < endRow) {",
            "        int row = firstRow;\n        while (row < endRow) {")
    sub(TR, "final boolean openTop = row == topRow && ", "final boolean openTop = row == firstRow && ")
    sub(TR, "            row = last + 1;\n        }\n    }\n\n    private void drawTextRun(",
            "            drawCopyButton(canvas, top, bottom, width, height, row, cardKey(screen, row));\n"
            "            row = last + 1;\n        }\n    }\n\n    private void drawTextRun(")

    sub(TV, "    float mScrollRemainder;\n", "    float mScrollRemainder;\n\n" + VIEW_FIELDS)
    insert_before(TV, "    /** Perform a scroll, either from dragging the screen or by scrolling a mouse wheel. */",
                  VIEW_METHODS)

    sub(TV, "                } else {\n"
            "                    scrolledWithFinger = true;\n"
            "                    distanceY += mScrollRemainder;\n",
            "                } else if (md3CanSmoothScroll()) {\n"
            "                    scrolledWithFinger = true;\n"
            "                    md3ScrollToPx(md3ScrollPx() + distanceY);\n"
            "                } else {\n"
            "                    scrolledWithFinger = true;\n"
            "                    distanceY += mScrollRemainder;\n")
    sub(TV, "                if (!mScroller.isFinished()) return true;\n",
            "                if (!mScroller.isFinished()) return true;\n"
            "                if (md3CanSmoothScroll()) {\n"
            "                    md3Fling(velocityY, e2.getEventTime() - e2.getDownTime() < 300);\n"
            "                    return true;\n"
            "                }\n")
    sub(TV, "                if (mEmulator == null) return true;\n\n                if (isSelectingText()) {",
            "                if (mEmulator == null || mStoppedFling) return true;\n\n                if (isSelectingText()) {")
    sub(TV, "        final int action = event.getAction();\n\n        if (isSelectingText()) {",
            "        final int action = event.getAction();\n\n"
            "        if (md3HandleTouch(event)) return true;\n\n"
            "        if (isSelectingText()) {")

    sub(TV, "        setTopRow(0, false);\n",
            "        mScroller.forceFinished(true);\n        setTopRow(0, false);\n")
    sub(TV, "        mTopRow = topRow;\n",
            "        mTopRow = topRow;\n        if (topRow >= 0) mScrollOffsetPx = 0f;\n")
    sub(TV, "            mRenderer.render(mEmulator, canvas, mTopRow,",
            "            mRenderer.mScrollOffset = mTopRow < 0 && mScrollOffsetPx < mRenderer.mFontLineSpacing ? mScrollOffsetPx : 0f;\n"
            "            mRenderer.render(mEmulator, canvas, mTopRow,")

    sub(TV, "int row = (int) ((event.getY() - TerminalRenderer.sPadTop - mRenderer.mFontLineSpacingAndAscent) / mRenderer.mFontLineSpacing);",
            "int row = (int) ((event.getY() + (relativeToScroll ? mScrollOffsetPx : 0f) - TerminalRenderer.sPadTop - mRenderer.mFontLineSpacingAndAscent) / mRenderer.mFontLineSpacing);")
    sub(TV, "return (int) (((y - 40 - TerminalRenderer.sPadTop) / mRenderer.mFontLineSpacing) + mTopRow);",
            "return (int) (((y - 40 - TerminalRenderer.sPadTop + mScrollOffsetPx) / mRenderer.mFontLineSpacing) + mTopRow);")
    sub(TV, "return Math.round((cy - mTopRow) * mRenderer.mFontLineSpacing) + TerminalRenderer.sPadTop;",
            "return Math.round((cy - mTopRow) * mRenderer.mFontLineSpacing - mScrollOffsetPx) + TerminalRenderer.sPadTop;")

    sub(TV, "return mEmulator == null ? 1 : mEmulator.getScreen().getActiveRows();",
            "return mEmulator == null ? 1 : mEmulator.getScreen().getActiveRows() * mRenderer.mFontLineSpacing;")
    sub(TV, "return mEmulator == null ? 1 : mEmulator.mRows;\n    }",
            "return mEmulator == null ? 1 : mEmulator.mRows * mRenderer.mFontLineSpacing;\n    }")
    sub(TV, "return mEmulator == null ? 1 : mEmulator.getScreen().getActiveRows() + mTopRow - mEmulator.mRows;",
            "return mEmulator == null ? 1 : (mEmulator.getScreen().getActiveRows() + mTopRow - mEmulator.mRows)\n"
            "            * mRenderer.mFontLineSpacing + (int) mScrollOffsetPx;")

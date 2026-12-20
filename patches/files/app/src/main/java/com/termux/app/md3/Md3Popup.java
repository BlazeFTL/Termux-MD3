package com.termux.app.md3;

import android.app.Activity;
import android.graphics.Color;
import android.graphics.drawable.ColorDrawable;
import android.util.DisplayMetrics;
import android.view.Gravity;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.PopupWindow;
import android.widget.TextView;

import com.google.android.material.materialswitch.MaterialSwitch;
import com.termux.R;

import java.util.ArrayList;

/** Themed popup menu with an icon per row, optional switch rows and dividers. Opens above its anchor when there is no room below. */
public final class Md3Popup {

    private static final class Item {
        int icon;
        int label;
        boolean toggle;
        boolean checked;
        boolean divider;
        Runnable action;
    }

    private final Activity mActivity;
    private final ArrayList<Item> mItems = new ArrayList<>();
    private PopupWindow mWindow;

    private Md3Popup(Activity activity) {
        mActivity = activity;
    }

    public static Md3Popup with(Activity activity) {
        return new Md3Popup(activity);
    }

    public Md3Popup add(int icon, int label, Runnable action) {
        Item i = new Item();
        i.icon = icon;
        i.label = label;
        i.action = action;
        mItems.add(i);
        return this;
    }

    public Md3Popup addToggle(int icon, int label, boolean checked, Runnable action) {
        Item i = new Item();
        i.icon = icon;
        i.label = label;
        i.toggle = true;
        i.checked = checked;
        i.action = action;
        mItems.add(i);
        return this;
    }

    public Md3Popup divider() {
        Item i = new Item();
        i.divider = true;
        mItems.add(i);
        return this;
    }

    public void show(View anchor) {
        final float dp = mActivity.getResources().getDisplayMetrics().density;
        LayoutInflater inflater = LayoutInflater.from(mActivity);
        View content = inflater.inflate(R.layout.md3_popup_menu, null, false);
        LinearLayout list = content.findViewById(R.id.md3_popup_list);

        for (final Item item : mItems) {
            if (item.divider) {
                View line = new View(mActivity);
                line.setBackgroundColor(Md3Theme.color(mActivity, com.google.android.material.R.attr.colorOutlineVariant));
                LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, Math.round(dp));
                lp.setMargins(Math.round(16 * dp), Math.round(4 * dp), Math.round(16 * dp), Math.round(4 * dp));
                list.addView(line, lp);
                continue;
            }
            View row = inflater.inflate(R.layout.md3_item_menu, list, false);
            ((ImageView) row.findViewById(R.id.md3_menu_icon)).setImageResource(item.icon);
            ((TextView) row.findViewById(R.id.md3_menu_label)).setText(item.label);
            final MaterialSwitch sw = row.findViewById(R.id.md3_menu_switch);
            if (item.toggle) {
                sw.setVisibility(View.VISIBLE);
                sw.setChecked(item.checked);
            }
            row.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View v) {
                    if (item.toggle) sw.setChecked(!sw.isChecked());
                    dismiss();
                    if (item.action != null) item.action.run();
                }
            });
            list.addView(row);
        }

        DisplayMetrics dm = mActivity.getResources().getDisplayMetrics();
        int maxW = dm.widthPixels - Math.round(16 * dp);
        int maxH = Math.round(dm.heightPixels * 0.72f);
        content.measure(View.MeasureSpec.makeMeasureSpec(maxW, View.MeasureSpec.AT_MOST),
            View.MeasureSpec.makeMeasureSpec(maxH, View.MeasureSpec.AT_MOST));
        int w = content.getMeasuredWidth();
        int h = content.getMeasuredHeight();

        mWindow = new PopupWindow(content, w, h, true);
        mWindow.setBackgroundDrawable(new ColorDrawable(Color.TRANSPARENT));
        mWindow.setOutsideTouchable(true);
        mWindow.setInputMethodMode(PopupWindow.INPUT_METHOD_NOT_NEEDED);

        int[] loc = new int[2];
        anchor.getLocationInWindow(loc);
        int shadow = Math.round(12 * dp); // transparent margin around the card for its shadow
        int x = loc[0] + anchor.getWidth() - w + shadow;
        x = Math.max(0, Math.min(x, dm.widthPixels - w));
        int y = loc[1] - h + shadow - Math.round(4 * dp);
        if (y < 0) y = loc[1] + anchor.getHeight() - shadow + Math.round(4 * dp);
        mWindow.showAtLocation(anchor.getRootView(), Gravity.NO_GRAVITY, x, y);
    }

    private void dismiss() {
        if (mWindow != null) mWindow.dismiss();
    }
}

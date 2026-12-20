package com.termux.app.md3;

import android.app.Activity;
import android.content.ContentUris;
import android.content.Context;
import android.content.Intent;
import android.database.Cursor;
import android.net.Uri;
import android.os.Environment;
import android.provider.DocumentsContract;
import android.provider.MediaStore;
import android.widget.Toast;

import com.termux.R;

import java.io.File;

/** System file explorer (document picker) that puts the chosen file or folder path into the command box. */
public final class Md3Picker {

    public static final int REQ_FILE = 7431;
    public static final int REQ_FOLDER = 7432;

    private Md3Picker() {
    }

    public static void pickFile(Activity activity) {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("*/*");
        i.putExtra(Intent.EXTRA_LOCAL_ONLY, true);
        start(activity, i, REQ_FILE);
    }

    public static void pickFolder(Activity activity) {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);
        i.putExtra(Intent.EXTRA_LOCAL_ONLY, true);
        start(activity, i, REQ_FOLDER);
    }

    private static void start(Activity activity, Intent intent, int request) {
        try {
            activity.startActivityForResult(intent, request);
        } catch (Throwable t) {
            Toast.makeText(activity, R.string.md3_picker_missing, Toast.LENGTH_LONG).show();
        }
    }

    /** From TermuxActivity.onActivityResult(). Returns true when the result belonged to the picker. */
    public static boolean onResult(Activity activity, int request, int result, Intent data) {
        if (request != REQ_FILE && request != REQ_FOLDER) return false;
        if (result != Activity.RESULT_OK || data == null || data.getData() == null) return true;
        String path = resolve(activity, data.getData(), request == REQ_FOLDER);
        if (path == null || path.isEmpty()) {
            Toast.makeText(activity, R.string.md3_path_unresolved, Toast.LENGTH_LONG).show();
            return true;
        }
        if (!new File(path).canRead()) {
            Toast.makeText(activity, R.string.md3_path_no_access, Toast.LENGTH_LONG).show();
        }
        Md3Composer.onPicked(path);
        return true;
    }

    /** Quote a path for the shell only when it needs it. */
    public static String shellQuote(String path) {
        if (path.matches("[A-Za-z0-9_@%+=:,./~-]+")) return path;
        return "'" + path.replace("'", "'\\''") + "'";
    }

    private static String resolve(Context c, Uri uri, boolean folder) {
        try {
            if ("file".equals(uri.getScheme())) return uri.getPath();
            String authority = uri.getAuthority();
            if ("com.android.externalstorage.documents".equals(authority)) {
                String id = folder ? DocumentsContract.getTreeDocumentId(uri) : DocumentsContract.getDocumentId(uri);
                int colon = id.indexOf(':');
                String volume = colon < 0 ? id : id.substring(0, colon);
                String rel = colon < 0 ? "" : id.substring(colon + 1);
                File root;
                if ("primary".equalsIgnoreCase(volume)) {
                    root = Environment.getExternalStorageDirectory();
                } else if ("home".equalsIgnoreCase(volume)) {
                    root = new File(Environment.getExternalStorageDirectory(), "Documents");
                } else {
                    root = new File("/storage/" + volume);
                }
                return rel.isEmpty() ? root.getAbsolutePath() : new File(root, rel).getAbsolutePath();
            }
            if (folder) return null;
            if ("com.android.providers.downloads.documents".equals(authority)) {
                String id = DocumentsContract.getDocumentId(uri);
                if (id.startsWith("raw:")) return id.substring(4);
                String num = id.substring(id.indexOf(':') + 1);
                try {
                    long n = Long.parseLong(num);
                    String p = queryData(c, ContentUris.withAppendedId(Uri.parse("content://downloads/public_downloads"), n));
                    if (p == null) p = queryData(c, ContentUris.withAppendedId(MediaStore.Files.getContentUri("external"), n));
                    return p;
                } catch (NumberFormatException e) {
                    return null;
                }
            }
            if ("com.android.providers.media.documents".equals(authority)) {
                String id = DocumentsContract.getDocumentId(uri);
                int colon = id.indexOf(':');
                if (colon < 0) return null;
                String type = id.substring(0, colon);
                long n = Long.parseLong(id.substring(colon + 1));
                Uri base;
                if ("image".equals(type)) base = MediaStore.Images.Media.EXTERNAL_CONTENT_URI;
                else if ("video".equals(type)) base = MediaStore.Video.Media.EXTERNAL_CONTENT_URI;
                else if ("audio".equals(type)) base = MediaStore.Audio.Media.EXTERNAL_CONTENT_URI;
                else base = MediaStore.Files.getContentUri("external");
                return queryData(c, ContentUris.withAppendedId(base, n));
            }
            return queryData(c, uri);
        } catch (Throwable t) {
            return null;
        }
    }

    private static String queryData(Context c, Uri uri) {
        Cursor cursor = null;
        try {
            cursor = c.getContentResolver().query(uri, new String[]{"_data"}, null, null, null);
            if (cursor != null && cursor.moveToFirst()) {
                String p = cursor.getString(0);
                if (p != null && !p.isEmpty() && new File(p).exists()) return p;
            }
        } catch (Throwable ignored) {
        } finally {
            if (cursor != null) cursor.close();
        }
        return null;
    }
}

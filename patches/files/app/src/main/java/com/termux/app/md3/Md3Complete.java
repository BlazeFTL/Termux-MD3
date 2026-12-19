package com.termux.app.md3;

import com.termux.shared.termux.TermuxConstants;

import java.io.File;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/** Tab completion for the input box: commands (first word) and files / folders. */
final class Md3Complete {

    private static final int MAX = 300;

    private Md3Complete() {
    }

    /** Characters that must be escaped with a backslash when a completed name is put on the command line. */
    private static final String SPECIAL = " \t!\"#$&'()*;<>?[\\]^`{|}";

    static String escape(String s) {
        StringBuilder sb = new StringBuilder(s.length() + 4);
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (SPECIAL.indexOf(c) >= 0) sb.append('\\');
            sb.append(c);
        }
        return sb.toString();
    }

    static String unescape(String s) {
        StringBuilder sb = new StringBuilder(s.length());
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c == '\\' && i + 1 < s.length()) c = s.charAt(++i);
            sb.append(c);
        }
        return sb.toString();
    }

    /** Index where the word that ends at {@code end} starts (unescaped space or shell operator is the boundary). */
    static int wordStart(String text, int end) {
        for (int i = end - 1; i >= 0; i--) {
            char c = text.charAt(i);
            boolean escaped = i > 0 && text.charAt(i - 1) == '\\';
            if (escaped) continue;
            if (Character.isWhitespace(c) || c == ';' || c == '|' || c == '&' || c == '(' || c == '<' || c == '>') return i + 1;
        }
        return 0;
    }

    /** True when the word at {@code start} is the first word of a command. */
    static boolean isCommandPosition(String text, int start) {
        int i = start - 1;
        while (i >= 0 && Character.isWhitespace(text.charAt(i))) i--;
        if (i < 0) return true;
        char c = text.charAt(i);
        return c == ';' || c == '|' || c == '&' || c == '(';
    }

    /**
     * Candidate replacements (plain text, not escaped) for {@code word}. Folders end with "/".
     * {@code cwd} is the shell's current folder.
     */
    static List<String> candidates(File cwd, String word, boolean commandPosition) {
        ArrayList<String> out = new ArrayList<>();
        if (word.equals("~")) {
            out.add("~/");
            return out;
        }
        int slash = word.lastIndexOf('/');
        if (slash < 0 && commandPosition) {
            String[] names = new File(TermuxConstants.TERMUX_BIN_PREFIX_DIR_PATH).list();
            if (names != null) {
                for (String n : names) {
                    if (n.startsWith(word) && out.size() < MAX) out.add(n);
                }
            }
            Collections.sort(out);
            return out;
        }
        String dirPart = slash < 0 ? "" : word.substring(0, slash + 1);
        String prefix = word.substring(slash + 1);
        File base;
        if (dirPart.isEmpty()) base = cwd;
        else if (dirPart.startsWith("~/")) base = new File(TermuxConstants.TERMUX_HOME_DIR_PATH, dirPart.substring(2));
        else if (dirPart.startsWith("/")) base = new File(dirPart);
        else base = new File(cwd, dirPart);
        String[] names = base.list();
        if (names == null) return out;
        boolean showHidden = prefix.startsWith(".");
        for (String n : names) {
            if (!n.startsWith(prefix)) continue;
            if (n.startsWith(".") && !showHidden) continue;
            if (out.size() >= MAX) break;
            out.add(dirPart + n + (new File(base, n).isDirectory() ? "/" : ""));
        }
        Collections.sort(out);
        return out;
    }

    static String commonPrefix(List<String> items) {
        if (items.isEmpty()) return "";
        String p = items.get(0);
        for (String s : items) {
            int n = Math.min(p.length(), s.length());
            int i = 0;
            while (i < n && p.charAt(i) == s.charAt(i)) i++;
            p = p.substring(0, i);
            if (p.isEmpty()) break;
        }
        return p;
    }
}

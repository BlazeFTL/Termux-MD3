package com.termux.app.md3;

import com.termux.shared.termux.TermuxConstants;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;

/**
 * Installs shell hooks that emit OSC 133 marks (prompt / command / output / exit code).
 * The terminal uses them to draw command and output cards. Bash is wired automatically;
 * zsh users can add `source $PREFIX/etc/md3/integration.zsh` to ~/.zshrc.
 */
public final class Md3ShellIntegration {

    private Md3ShellIntegration() {
    }

    private static String join(String... lines) {
        StringBuilder sb = new StringBuilder();
        for (String l : lines) sb.append(l).append('\n');
        return sb.toString();
    }

    public static void install() {
        try {
            File prefix = new File(TermuxConstants.TERMUX_PREFIX_DIR_PATH);
            if (!prefix.isDirectory()) return;
            // Only once the bootstrap is really installed: writing into a half-empty prefix would make
            // Termux believe it is already set up and skip installing it.
            if (!new File(prefix, "bin/login").exists() && !new File(prefix, "bin/bash").exists()) return;
            File etc = new File(prefix, "etc");

            String loader = join(
                "# Termux MD3 shell integration (OSC 133 marks for command/output cards). Safe to delete.",
                "case $- in",
                "  *i*)",
                "    if [ -n \"$BASH_VERSION\" ] && [ -r \"" + prefix.getPath() + "/etc/md3/integration.bash\" ]; then",
                "      . \"" + prefix.getPath() + "/etc/md3/integration.bash\"",
                "    fi",
                "    ;;",
                "esac");

            String bash = join(
                "# Termux MD3 shell integration for bash.",
                "[ -n \"$MD3_INTEGRATION\" ] && return 0",
                "MD3_INTEGRATION=1",
                "bind 'set enable-active-region off' 2>/dev/null",
                "__md3_precmd() {",
                "  local ec=$?",
                "  printf '\\033]133;D;%s\\007' \"$ec\"",
                "  case $PS1 in",
                "    *'133;A'*) ;;",
                "    *) PS1='\\n\\[\\033]133;A\\007\\]'\"$PS1\"'\\[\\033]133;B\\007\\]' ;;",
                "  esac",
                "  return $ec",
                "}",
                "case \"$(declare -p PROMPT_COMMAND 2>/dev/null)\" in",
                "  \"declare -a\"*) PROMPT_COMMAND=(__md3_precmd \"${PROMPT_COMMAND[@]}\") ;;",
                "  *) PROMPT_COMMAND=\"__md3_precmd${PROMPT_COMMAND:+;$PROMPT_COMMAND}\" ;;",
                "esac",
                "case $PS0 in",
                "  *'133;C'*) ;;",
                "  *) PS0=$'\\033]133;C;''$?'$'\\007'\"$PS0\" ;;",
                "esac");

            String zsh = join(
                "# Termux MD3 shell integration for zsh. Add to ~/.zshrc:  source $PREFIX/etc/md3/integration.zsh",
                "[[ -n $MD3_INTEGRATION ]] && return 0",
                "MD3_INTEGRATION=1",
                "__md3_precmd() {",
                "  local ec=$?",
                "  print -n -- $'\\e]133;D;'\"$ec\"$'\\a'",
                "  if [[ $PS1 != *'133;A'* ]]; then",
                "    PS1=$'\\n%{\\e]133;A\\a%}'\"$PS1\"$'%{\\e]133;B\\a%}'",
                "  fi",
                "}",
                "__md3_preexec() { print -n -- $'\\e]133;C\\a' }",
                "precmd_functions+=(__md3_precmd)",
                "preexec_functions+=(__md3_preexec)");

            writeIfChanged(new File(etc, "profile.d/99-md3-integration.sh"), loader);
            writeIfChanged(new File(etc, "md3/integration.bash"), bash);
            writeIfChanged(new File(etc, "md3/integration.zsh"), zsh);
        } catch (Throwable ignored) {
            // Best effort: without the hooks the terminal simply renders without cards.
        }
    }

    private static void writeIfChanged(File file, String content) throws IOException {
        byte[] data = content.getBytes(StandardCharsets.UTF_8);
        if (file.isFile() && file.length() == data.length) {
            // Same length is a good enough signal; contents only change with app updates.
            return;
        }
        File parent = file.getParentFile();
        if (parent != null && !parent.isDirectory() && !parent.mkdirs()) return;
        try (FileOutputStream out = new FileOutputStream(file)) {
            out.write(data);
        }
        //noinspection ResultOfMethodCallIgnored
        file.setReadable(true, false);
    }
}

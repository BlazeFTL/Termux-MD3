"""Bootstrap self-heal.

Stock Termux skips the bootstrap install whenever $PREFIX exists and is not empty. A prefix that holds stray
files but no shell (left by an older build or an interrupted install) then ends in Android's bare `sh`
(`ls: inaccessible or not found`, no cards). Treat a prefix without any shell as not installed.
"""
import lib
from lib import sub

INST = "app/src/main/java/com/termux/app/TermuxInstaller.java"


SECOND_STAGE = r'''    private static void md3RunSecondStage(Context context) {
        File fallback = new File(TERMUX_PREFIX_DIR_PATH + "/etc/profile.d/01-termux-bootstrap-second-stage-fallback.sh");
        if (!fallback.isFile()) return;
        try {
            ProcessBuilder builder = new ProcessBuilder(TERMUX_PREFIX_DIR_PATH + "/bin/bash", "-c", ". \"$1\"", "bash", fallback.getPath());
            builder.directory(TERMUX_PREFIX_DIR);
            builder.redirectErrorStream(true);
            builder.environment().clear();
            builder.environment().putAll(new TermuxShellEnvironment().getEnvironment(context, false));
            Process process = builder.start();
            process.getOutputStream().close();
            boolean completed = false;
            try (BufferedReader reader = new BufferedReader(new InputStreamReader(process.getInputStream()))) {
                String line;
                while ((line = reader.readLine()) != null) {
                    Logger.logInfo(LOG_TAG, line);
                    if (line.contains("second stage completed successfully")) completed = true;
                }
            }
            if (process.waitFor() == 0 && completed) fallback.delete();
        } catch (Exception e) {
            Logger.logStackTraceWithMessage(LOG_TAG, "Bootstrap second stage failed", e);
        }
    }

'''


def run():
    sub(INST, "            if (TermuxFileUtils.isTermuxPrefixDirectoryEmpty()) {\n",
        "            if (TermuxFileUtils.isTermuxPrefixDirectoryEmpty() || !md3PrefixHasShell()) {\n")
    lib.insert_before(INST, "    public static void showBootstrapErrorDialog(",
        "    /** A prefix without any shell is half-installed: install the bootstrap again. */\n"
        "    private static boolean md3PrefixHasShell() {\n"
        "        String bin = TERMUX_PREFIX_DIR_PATH + \"/bin/\";\n"
        "        return new File(bin + \"login\").exists() || new File(bin + \"bash\").exists() || new File(bin + \"sh\").exists();\n"
        "    }\n\n")

    lib.insert_after(INST, "                    Logger.logInfo(LOG_TAG, \"Bootstrap packages installed successfully.\");\n",
        "                    md3RunSecondStage(activity);\n")
    lib.insert_before(INST, "    public static void showBootstrapErrorDialog(", SECOND_STAGE)

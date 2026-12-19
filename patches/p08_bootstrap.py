"""Bootstrap self-heal.

Stock Termux skips the bootstrap install whenever $PREFIX exists and is not empty. A prefix that holds stray
files but no shell (left by an older build or an interrupted install) then ends in Android's bare `sh`
(`ls: inaccessible or not found`, no cards). Treat a prefix without any shell as not installed.
"""
import lib
from lib import sub

INST = "app/src/main/java/com/termux/app/TermuxInstaller.java"


def run():
    sub(INST, "            if (TermuxFileUtils.isTermuxPrefixDirectoryEmpty()) {\n",
        "            if (TermuxFileUtils.isTermuxPrefixDirectoryEmpty() || !md3PrefixHasShell()) {\n")
    lib.insert_before(INST, "    public static void showBootstrapErrorDialog(",
        "    /** A prefix without any shell is half-installed: install the bootstrap again. */\n"
        "    private static boolean md3PrefixHasShell() {\n"
        "        String bin = TERMUX_PREFIX_DIR_PATH + \"/bin/\";\n"
        "        return new File(bin + \"login\").exists() || new File(bin + \"bash\").exists() || new File(bin + \"sh\").exists();\n"
        "    }\n\n")

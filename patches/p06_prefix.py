"""Custom application id support + native build fixes.

The official bootstrap and package repo hardcode /data/data/com.termux. With another application id
(e.g. com.blazeftl.termuxmd3) the app preloads libmd3pathfix.so, which maps that prefix to the real data
directory, sets LD_LIBRARY_PATH (shared libs are found through RUNPATH inside the dynamic linker, which
the shim cannot see) and relocates text files/symlinks during bootstrap extraction.
"""
import lib
from lib import sub, insert_before

INSTALLER = "app/src/main/java/com/termux/app/TermuxInstaller.java"

INSTALLER_HELPERS = r'''    private static final String MD3_OLD_PREFIX = "/data/data/com.termux";
    private static final java.util.regex.Pattern MD3_OLD_PATTERN = java.util.regex.Pattern.compile("/data/data/com\\.termux(?![\\w.])");

    private static boolean md3IsCustom() {
        return !"com.termux".equals(TermuxConstants.TERMUX_PACKAGE_NAME);
    }

    /** Map the official prefix to this app's data dir (no-op for the default application id). */
    static String md3RelocatePath(String path) {
        if (!md3IsCustom()) return path;
        return MD3_OLD_PATTERN.matcher(path).replaceAll(
            java.util.regex.Matcher.quoteReplacement(TermuxConstants.TERMUX_INTERNAL_PRIVATE_APP_DATA_DIR_PATH));
    }

    /** Rewrite the official prefix inside text files (scripts, configs). Binaries and dpkg state stay untouched. */
    static byte[] md3Relocate(String entryName, byte[] data) {
        if (!md3IsCustom() || data.length < 4) return data;
        if (entryName.startsWith("var/lib/dpkg/")) return data;
        if (data[0] == 0x7F && data[1] == 'E' && data[2] == 'L' && data[3] == 'F') return data;
        int probe = Math.min(data.length, 4096);
        for (int i = 0; i < probe; i++) {
            if (data[i] == 0) return data;
        }
        String text = new String(data, java.nio.charset.StandardCharsets.ISO_8859_1);
        if (!text.contains(MD3_OLD_PREFIX)) return data;
        return md3RelocatePath(text).getBytes(java.nio.charset.StandardCharsets.ISO_8859_1);
    }

'''

ENV_BLOCK = '''        if (!"com.termux".equals(TermuxConstants.TERMUX_PACKAGE_NAME)) {
            // Custom application id: official binaries hardcode /data/data/com.termux, preload a path-mapping shim.
            String md3Shim = currentPackageContext.getApplicationInfo().nativeLibraryDir + "/libmd3pathfix.so";
            environment.put("MD3_DATA_DIR", TermuxConstants.TERMUX_INTERNAL_PRIVATE_APP_DATA_DIR_PATH);
            environment.put("MD3_SHIM", md3Shim);
            String md3Preload = environment.get("LD_PRELOAD");
            environment.put("LD_PRELOAD", (md3Preload == null || md3Preload.isEmpty()) ? md3Shim : md3Shim + ":" + md3Preload);
            if (!isFailSafe) environment.put(ENV_LD_LIBRARY_PATH, TermuxConstants.TERMUX_LIB_PREFIX_DIR_PATH);
        }

'''


def run():
    # native module + make sure bootstraps exist before ndk-build embeds them
    sub("app/src/main/cpp/Android.mk",
        "include $(BUILD_SHARED_LIBRARY)\n",
        "include $(BUILD_SHARED_LIBRARY)\n\n"
        "include $(CLEAR_VARS)\n"
        "LOCAL_MODULE := libmd3pathfix\n"
        "LOCAL_SRC_FILES := md3pathfix.c\n"
        "LOCAL_LDLIBS := -ldl\n"
        "include $(BUILD_SHARED_LIBRARY)\n")
    sub("app/build.gradle",
        "        variant.javaCompileProvider.get().dependsOn(downloadBootstraps)\n    }\n}\n",
        "        variant.javaCompileProvider.get().dependsOn(downloadBootstraps)\n    }\n"
        "    // ndk-build embeds the bootstrap zips (.incbin), so they must be downloaded first.\n"
        "    tasks.matching { it.name.startsWith(\"configureNdkBuild\") || it.name.startsWith(\"buildNdkBuild\") }.configureEach { t ->\n"
        "        t.dependsOn(downloadBootstraps)\n    }\n}\n")

    # session environment
    env = "termux-shared/src/main/java/com/termux/shared/termux/shell/command/environment/TermuxShellEnvironment.java"
    sub(env, "        return environment;\n    }\n\n\n    @NonNull\n    @Override\n    public String getDefaultWorkingDirectoryPath() {",
        ENV_BLOCK + "        return environment;\n    }\n\n\n    @NonNull\n    @Override\n    public String getDefaultWorkingDirectoryPath() {")

    # first process: script with #!/data/data/com.termux/... shebang is launched through the new prefix
    sub("termux-shared/src/main/java/com/termux/shared/termux/shell/TermuxShellUtils.java",
        'if (shebangExecutable.startsWith("/usr") || shebangExecutable.startsWith("/bin")) {',
        'if (shebangExecutable.startsWith("/usr") || shebangExecutable.startsWith("/bin") || shebangExecutable.startsWith("/data/data/com.termux/")) {')

    # bootstrap extraction
    sub(INSTALLER, "symlinks.add(Pair.create(oldPath, newPath));",
        "symlinks.add(Pair.create(md3RelocatePath(oldPath), newPath));")
    sub(INSTALLER,
        "                                    try (FileOutputStream outStream = new FileOutputStream(targetFile)) {\n"
        "                                        int readBytes;\n"
        "                                        while ((readBytes = zipInput.read(buffer)) != -1)\n"
        "                                            outStream.write(buffer, 0, readBytes);\n"
        "                                    }\n",
        "                                    java.io.ByteArrayOutputStream md3Bytes = new java.io.ByteArrayOutputStream();\n"
        "                                    int readBytes;\n"
        "                                    while ((readBytes = zipInput.read(buffer)) != -1)\n"
        "                                        md3Bytes.write(buffer, 0, readBytes);\n"
        "                                    try (FileOutputStream outStream = new FileOutputStream(targetFile)) {\n"
        "                                        outStream.write(md3Relocate(zipEntryName, md3Bytes.toByteArray()));\n"
        "                                    }\n")
    insert_before(INSTALLER, "    static void setupStorageSymlinks(final Context context) {", INSTALLER_HELPERS)

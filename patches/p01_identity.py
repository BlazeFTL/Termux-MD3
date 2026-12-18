import os
import lib
from lib import sub, rsub, env

APP_NAME = env("MD3_APP_NAME", "Termux MD3")
APP_ID = env("MD3_APP_ID", "com.termux")
GRADLE = "app/build.gradle"


def run():
    # ---- version / app id / name -------------------------------------------------
    sub(GRADLE, 'versionCode 118',
        'versionCode Integer.parseInt(System.getenv("MD3_VERSION_CODE") ?: "10000")')
    sub(GRADLE, 'versionName "0.118.0"',
        'versionName System.getenv("MD3_VERSION_NAME") ?: "1.0.0"')
    sub(GRADLE, '        minSdkVersion project.properties.minSdkVersion.toInteger()\n',
        '        applicationId System.getenv("MD3_APP_ID") ?: "com.termux"\n'
        '        minSdkVersion project.properties.minSdkVersion.toInteger()\n')
    sub(GRADLE, 'manifestPlaceholders.TERMUX_PACKAGE_NAME = "com.termux"',
        'manifestPlaceholders.TERMUX_PACKAGE_NAME = System.getenv("MD3_APP_ID") ?: "com.termux"')
    sub(GRADLE, 'manifestPlaceholders.TERMUX_APP_NAME = "Termux"',
        'manifestPlaceholders.TERMUX_APP_NAME = System.getenv("MD3_APP_NAME") ?: "Termux MD3"')

    # ---- ABI: one ABI by default (bootstrap zip is embedded per ABI, universal is ~4x bigger) ----
    sub(GRADLE, '        externalNativeBuild {\n            ndkBuild {\n                cFlags',
        '        def md3Abi = System.getenv("MD3_ABI") ?: "arm64-v8a"\n'
        '        if (md3Abi != "universal" && md3Abi != "all") {\n'
        '            ndk { abiFilters md3Abi }\n'
        '        }\n\n'
        '        externalNativeBuild {\n            ndkBuild {\n                cFlags')

    # ---- "all" = one APK per ABI (splits are switched on by TERMUX_SPLIT_APKS_FOR_RELEASE_BUILDS=1) ----
    sub(GRADLE, "universalApk true", "universalApk false")

    # ---- signing: one committed keystore => identical signature on every build ----
    rsub(GRADLE,
         r"signingConfigs \{\n        debug \{.*?\n        \}\n    \}",
         'signingConfigs {\n'
         '        debug {\n'
         '            storeFile file("$rootDir/signing/termux-md3.jks")\n'
         "            keyAlias 'termuxmd3'\n"
         "            storePassword 'termuxmd3'\n"
         "            keyPassword 'termuxmd3'\n"
         '        }\n'
         '        release {\n'
         '            storeFile file("$rootDir/signing/termux-md3.jks")\n'
         "            keyAlias 'termuxmd3'\n"
         "            storePassword 'termuxmd3'\n"
         "            keyPassword 'termuxmd3'\n"
         '            enableV1Signing true\n'
         '            enableV2Signing true\n'
         '            enableV3Signing true\n'
         '        }\n'
         '    }',
         flags=__import__("re").S)

    # ---- R8 / shrink toggle ----
    sub(GRADLE, '            minifyEnabled true\n            shrinkResources false // Reproducible builds\n',
        '            def md3Opt = (System.getenv("MD3_OPTIMIZE") ?: "1") != "0"\n'
        '            minifyEnabled md3Opt\n'
        '            shrinkResources md3Opt\n'
        '            signingConfig signingConfigs.release\n')

    # ---- APK file name ----
    s = lib.read(GRADLE)
    start = s.index("    applicationVariants.all { variant ->")
    end = s.index("    buildFeatures {")
    block = (
        "    applicationVariants.all { variant ->\n"
        "        variant.outputs.all { output ->\n"
        "            def abi = output.getFilter(com.android.build.OutputFile.ABI)\n"
        "            def md3Abi = System.getenv(\"MD3_ABI\") ?: \"arm64-v8a\"\n"
        "            def tag = abi ? abi : md3Abi\n"
        "            outputFileName = new File(System.getenv(\"MD3_APK_NAME\") ?: (\"Termux-MD3-v\" + variant.versionName + \"-\" + tag + \".apk\"))\n"
        "        }\n"
        "    }\n\n"
    )
    if "MD3_APK_NAME" not in s:
        lib.write(GRADLE, s[:start] + block + s[end:])
        print("  patched: " + GRADLE + " (apk name)")

    # ---- app name entities (kept in sync with applicationId when custom) ----
    for f in ("app/src/main/res/values/strings.xml", "termux-shared/src/main/res/values/strings.xml"):
        sub(f, '<!ENTITY TERMUX_APP_NAME "Termux">', '<!ENTITY TERMUX_APP_NAME "%s">' % APP_NAME)
    sub("termux-shared/src/main/java/com/termux/shared/termux/TermuxConstants.java",
        'TERMUX_APP_NAME = "Termux";', 'TERMUX_APP_NAME = "%s";' % APP_NAME)

    # ---- custom package id (only when requested; needs a bootstrap built for that prefix) ----
    if APP_ID != "com.termux":
        print("  custom application id: " + APP_ID)
        sub("termux-shared/src/main/java/com/termux/shared/termux/TermuxConstants.java",
            'TERMUX_PACKAGE_NAME = "com.termux";', 'TERMUX_PACKAGE_NAME = "%s";' % APP_ID)
        sub("app/src/main/res/xml/shortcuts.xml", 'android:targetPackage="com.termux"',
            'android:targetPackage="%s"' % APP_ID, count=0)
        for f in ("app/src/main/res/values/strings.xml", "termux-shared/src/main/res/values/strings.xml"):
            sub(f, '<!ENTITY TERMUX_PACKAGE_NAME "com.termux">', '<!ENTITY TERMUX_PACKAGE_NAME "%s">' % APP_ID)
        sub("termux-shared/src/main/res/values/strings.xml",
            '<!ENTITY TERMUX_PREFIX_DIR_PATH "/data/data/com.termux/files/usr">',
            '<!ENTITY TERMUX_PREFIX_DIR_PATH "/data/data/%s/files/usr">' % APP_ID)

    # ---- manifest: notification permission for first-run setup ----
    sub("app/src/main/AndroidManifest.xml",
        '    <uses-permission android:name="android.permission.WAKE_LOCK" />\n',
        '    <uses-permission android:name="android.permission.WAKE_LOCK" />\n'
        '    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />\n')

"""Native build ordering fix.

ndk-build embeds the bootstrap zips (.incbin), so they must be downloaded before the native build starts.
"""
from lib import sub


def run():
    sub("app/build.gradle",
        "        variant.javaCompileProvider.get().dependsOn(downloadBootstraps)\n    }\n}\n",
        "        variant.javaCompileProvider.get().dependsOn(downloadBootstraps)\n    }\n"
        "    // ndk-build embeds the bootstrap zips (.incbin), so they must be downloaded first.\n"
        "    tasks.matching { it.name.startsWith(\"configureNdkBuild\") || it.name.startsWith(\"buildNdkBuild\") }.configureEach { t ->\n"
        "        t.dependsOn(downloadBootstraps)\n    }\n}\n")

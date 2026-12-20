"""Color themes (Settings > Theme).

Generates one style overlay per theme (values/md3_theme_overlays.xml) plus the list the picker reads
(values/md3_themes.xml). Md3Theme applies the chosen overlay to every activity, and the terminal default colors
follow it. Add a theme: append a row to THEMES.
"""
import lib
from lib import sub, insert_before

# id, name, dark, colors (hex without #)
# keys: p=primary, op=onPrimary, pc=primaryContainer, opc=onPrimaryContainer, s=surface, lo=lowest, l=low,
#       c=container, h=high, hh=highest, os=onSurface, osv=onSurfaceVariant, o=outline, ov=outlineVariant
THEMES = [
    ("rose", "Rose", False, dict(p="D93D60", op="FFFFFF", pc="FFE2E8", opc="3F0013", s="F8F5F2", lo="FFFFFF", l="F4F0EC",
                                 c="EFEAE6", h="E9E3DF", hh="E3DDD8", os="231F1C", osv="51453F", o="7F756F", ov="E4DDD7")),
    ("ocean", "Ocean", False, dict(p="2563EB", op="FFFFFF", pc="DCE8FF", opc="00205E", s="F4F7FC", lo="FFFFFF", l="EFF3FA",
                                   c="E8EDF6", h="E2E7F1", hh="DCE1EB", os="191C22", osv="434A58", o="737A89", ov="D9DFEA")),
    ("emerald", "Emerald", False, dict(p="1B8A5A", op="FFFFFF", pc="D3F5E3", opc="00391F", s="F4F8F5", lo="FFFFFF", l="EEF4F0",
                                       c="E7EEE9", h="E1E8E3", hh="DBE2DD", os="191D1A", osv="404943", o="707973", ov="D8E3DB")),
    ("violet", "Violet", False, dict(p="6D4AE0", op="FFFFFF", pc="E8DEFF", opc="20005E", s="F9F6FD", lo="FFFFFF", l="F4F0FA",
                                     c="EEEAF5", h="E8E4EF", hh="E2DEE9", os="1D1A22", osv="49454F", o="7A757F", ov="E4DFEC")),
    ("amber", "Amber", False, dict(p="B45309", op="FFFFFF", pc="FFE7C2", opc="2B1700", s="FBF7F0", lo="FFFFFF", l="F7F1E7",
                                   c="F1EBE0", h="EBE5DA", hh="E5DFD4", os="211B12", osv="4E4639", o="807667", ov="E8DFCF")),
    ("teal", "Teal", False, dict(p="0F766E", op="FFFFFF", pc="CCF3EE", opc="00201D", s="F3F8F8", lo="FFFFFF", l="EDF4F4",
                                 c="E6EEEE", h="E0E8E8", hh="DAE2E2", os="191C1C", osv="3F4948", o="6F7978", ov="D4E1E0")),
    ("slate", "Slate", False, dict(p="475569", op="FFFFFF", pc="E1E7EF", opc="0F1722", s="F6F7F9", lo="FFFFFF", l="F1F3F6",
                                   c="EBEEF2", h="E5E8EC", hh="DFE2E7", os="1A1C20", osv="44474E", o="74777F", ov="DADDE3")),
    ("midnight", "Midnight", True, dict(p="BBAEFF", op="2B1A78", pc="43329A", opc="E6DEFF", s="12121A", lo="0D0D14", l="181821",
                                        c="1C1C26", h="262630", hh="31313B", os="E5E1EC", osv="C9C5D3", o="928F9C", ov="3D3C47")),
    ("ember", "Ember", True, dict(p="FFB59A", op="5A1B00", pc="7A2F10", opc="FFDBCF", s="17120F", lo="110D0B", l="1F1916",
                                  c="241D1A", h="2F2724", hh="3A322E", os="EDE0DB", osv="D7C2BA", o="A08D86", ov="4F433E")),
    ("amoled", "AMOLED", True, dict(p="5EEAD4", op="00382F", pc="00574B", opc="A6F7EA", s="000000", lo="000000", l="0A0A0A",
                                    c="111111", h="1A1A1A", hh="242424", os="E8E8E8", osv="BDBDBD", o="8A8A8A", ov="2E2E2E")),
]

ERR_LIGHT = dict(e="BA1A1A", oe="FFFFFF", ec="FFDAD6", oec="410002")
ERR_DARK = dict(e="FFB4AB", oe="690005", ec="93000A", oec="FFDAD6")


def item(name, value):
    return '        <item name="%s">#%s</item>\n' % (name, value)


REF_ATTRS = (
    ("termuxActivityDrawerBackground", "l"), ("termuxActivityDrawerImageTint", "osv"),
    ("extraKeysButtonTextColor", "os"), ("extraKeysButtonActiveTextColor", "p"),
    ("extraKeysButtonBackgroundColor", "lo"), ("extraKeysButtonActiveBackgroundColor", "pc"),
)


def ref_color_name(tid, attr):
    return "md3_theme_%s_%s" % (tid, attr)


def overlay(tid, name, dark, c):
    e = ERR_DARK if dark else ERR_LIGHT
    out = '    <style name="ThemeOverlay.Md3.%s" parent="">\n' % name.replace(" ", "")
    rows = [
        ("colorPrimary", c["p"]), ("colorOnPrimary", c["op"]), ("colorPrimaryContainer", c["pc"]),
        ("colorOnPrimaryContainer", c["opc"]),
        ("colorSecondary", c["osv"]), ("colorOnSecondary", c["s"]), ("colorSecondaryContainer", c["h"]),
        ("colorOnSecondaryContainer", c["os"]),
        ("colorTertiary", c["p"]), ("colorOnTertiary", c["op"]), ("colorTertiaryContainer", c["pc"]),
        ("colorOnTertiaryContainer", c["opc"]),
        ("colorSurface", c["s"]), ("colorOnSurface", c["os"]), ("colorSurfaceVariant", c["hh"]),
        ("colorOnSurfaceVariant", c["osv"]),
        ("colorSurfaceContainerLowest", c["lo"]), ("colorSurfaceContainerLow", c["l"]), ("colorSurfaceContainer", c["c"]),
        ("colorSurfaceContainerHigh", c["h"]), ("colorSurfaceContainerHighest", c["hh"]),
        ("colorOutline", c["o"]), ("colorOutlineVariant", c["ov"]),
        ("colorError", e["e"]), ("colorOnError", e["oe"]), ("colorErrorContainer", e["ec"]),
        ("colorOnErrorContainer", e["oec"]),
        ("android:colorBackground", c["s"]), ("android:windowBackground", c["s"]),
        ("android:statusBarColor", c["s"]), ("android:navigationBarColor", c["s"]),
        ("android:textColorPrimary", c["os"]),
    ]
    for k, v in rows:
        out += item(k, v)
    for attr, key in REF_ATTRS:
        out += '        <item name="%s">@color/%s</item>\n' % (attr, ref_color_name(tid, attr))
    out += '        <item name="android:windowLightStatusBar">%s</item>\n' % ("false" if dark else "true")
    out += '        <item name="android:windowLightNavigationBar">%s</item>\n' % ("false" if dark else "true")
    out += "    </style>\n"
    return out


def run():
    xml = '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
    xml += "    <!-- Generated by patches/p10_themes.py -->\n"
    for tid, name, dark, c in THEMES:
        for attr, key in REF_ATTRS:
            xml += '    <color name="%s">#%s</color>\n' % (ref_color_name(tid, attr), c[key])
    for tid, name, dark, c in THEMES:
        xml += overlay(tid, name, dark, c)
    xml += "</resources>\n"
    lib.write("app/src/main/res/values/md3_theme_overlays.xml", xml)

    lst = '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
    lst += "    <!-- Generated by patches/p10_themes.py -->\n"
    lst += '    <string-array name="md3_theme_ids">\n'
    for tid, _, _, _ in THEMES:
        lst += "        <item>%s</item>\n" % tid
    lst += "    </string-array>\n"
    lst += '    <string-array name="md3_theme_names" translatable="false">\n'
    for _, name, _, _ in THEMES:
        lst += "        <item>%s</item>\n" % name
    lst += "    </string-array>\n"
    lst += '    <array name="md3_theme_styles">\n'
    for _, name, _, _ in THEMES:
        lst += "        <item>@style/ThemeOverlay.Md3.%s</item>\n" % name.replace(" ", "")
    lst += "    </array>\n"
    lst += "</resources>\n"
    lib.write("app/src/main/res/values/md3_themes.xml", lst)

    # terminal defaults can be swapped at runtime
    cs = "terminal-emulator/src/main/java/com/termux/terminal/TerminalColorScheme.java"
    insert_before(cs, "    public void updateWith(Properties props) {",
        "    /** MD3 themes: replace the built-in defaults (16 ANSI colors, text, background, cursor). Call updateWith() afterwards. */\n"
        "    public static void setThemeDefaults(int foreground, int background, int cursor, int[] ansi16) {\n"
        "        for (int i = 0; i < 16 && i < ansi16.length; i++) DEFAULT_COLORSCHEME[i] = ansi16[i];\n"
        "        DEFAULT_COLORSCHEME[TextStyle.COLOR_INDEX_FOREGROUND] = foreground;\n"
        "        DEFAULT_COLORSCHEME[TextStyle.COLOR_INDEX_BACKGROUND] = background;\n"
        "        DEFAULT_COLORSCHEME[TextStyle.COLOR_INDEX_CURSOR] = cursor;\n"
        "    }\n\n")

    # theme overlay hook on every activity + terminal colors at startup
    sub("app/src/main/java/com/termux/app/TermuxApplication.java",
        "        super.onCreate();\n",
        "        super.onCreate();\n        com.termux.app.md3.Md3Theme.init(this);\n")

    # all running sessions pick up the theme colors once the service is bound
    sub("app/src/main/java/com/termux/app/TermuxActivity.java",
        "                    com.termux.app.md3.Md3SetupSheet.showIfNeeded(TermuxActivity.this);\n",
        "                    com.termux.app.md3.Md3SetupSheet.showIfNeeded(TermuxActivity.this);\n"
        "                    com.termux.app.md3.Md3Theme.refreshSessions(TermuxActivity.this);\n")

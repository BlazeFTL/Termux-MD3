"""3-dot menu extras: file / folder picker result goes to the command box."""
from lib import sub

ACT = "app/src/main/java/com/termux/app/TermuxActivity.java"


def run():
    sub(ACT, "        super.onActivityResult(requestCode, resultCode, data);\n",
        "        super.onActivityResult(requestCode, resultCode, data);\n"
        "        if (com.termux.app.md3.Md3Picker.onResult(this, requestCode, resultCode, data)) return;\n")

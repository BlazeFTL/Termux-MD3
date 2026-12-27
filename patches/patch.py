#!/usr/bin/env python3
"""Termux MD3 patch runner.

Usage (from repo root, or set TERMUX_ROOT):  python3 patches/patch.py

Env: MD3_APP_NAME, MD3_VERSION_NAME, MD3_VERSION_CODE, MD3_ABI, MD3_OPTIMIZE
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import lib  # noqa: E402

MODULES = [
    "p01_identity",   # app id/name/version/signing/abi/R8
    "p02_theme",      # MD3 light theme, palette, extra keys style
    "p03_terminal",   # emulator blocks (OSC 133), cards renderer, padding, selection
    "p04_input",      # Gboard / IME handling
    "p05_app",        # activity wiring, history, setup sheet, permissions
    "p06_build",      # native build ordering (bootstrap download before ndk-build)
    "p07_composer",   # chat-style input box (send button, history, symbols), keyboard routing
    "p08_bootstrap",  # re-install bootstrap when $PREFIX has no shell (stray files / interrupted install)
    "p09_selection",  # long-press select: no empty space, one card at a time, MD3 highlight and handles
    "p10_themes",     # color themes (overlays, terminal colors follow the theme)
    "p11_settings",   # settings: MD3 rows, Theme row, BlazeFTL About
    "p12_menu",       # 3-dot menu: file / folder picker result
    "p13_cards",      # copy button on every card, smooth scrolling
]

if __name__ == "__main__":
    print("Root: " + lib.ROOT)
    if not os.path.isfile(lib.path("app/build.gradle")):
        lib.die("run from the termux-app repo root (app/build.gradle missing)")
    print("== copy new files")
    lib.copy_files()
    for name in MODULES:
        print("== " + name)
        __import__(name).run()
    print("done")

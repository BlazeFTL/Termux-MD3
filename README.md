# Termux MD3

Light Material 3 Expressive restyle of [termux-app](https://github.com/termux/termux-app), applied on top of upstream by `patches/patch.py` (nothing in upstream is edited by hand).

## Layout

| Path | Purpose |
|---|---|
| `patches/patch.py` | Runs every patch module in order. Idempotent. |
| `patches/p01_identity.py` | App name, application id, version, signing, ABI, R8 toggle, APK name |
| `patches/p02_theme.py` | MD3 light theme, terminal palette, extra-keys style/defaults |
| `patches/p03_terminal.py` | OSC 133 command/output cards, padding, block-aware selection |
| `patches/p04_input.py` | Gboard / IME key and text-editing handling |
| `patches/p05_app.py` | Activity wiring (setup sheet, history, shell integration, font) |
| `patches/files/` | New files copied verbatim into the repo (same relative paths) |
| `signing/termux-md3.jks` | Shared signing key (same signature on every build, no secrets) |
| `version.txt` | Current version, bumped by the workflow |
| `.github/workflows/build.yml` | Build / release workflow |

Delete the upstream workflows in `.github/workflows/` (keep `build.yml`).

## Build

Actions > Build Termux MD3 > Run workflow. Inputs: release, bump version, optimize (R8 + shrink + PNG crush), ABI, package id.
The APK is attached directly (no zip) and, with release ticked, published with a generated changelog.

Local: `MD3_VERSION_NAME=1.0.0 MD3_VERSION_CODE=10000 python3 patches/patch.py && ./gradlew assembleRelease`

## Shell integration

Cards need OSC 133 marks. Bash is wired automatically (`$PREFIX/etc/profile.d/99-md3-integration.sh`).
Zsh: add `source $PREFIX/etc/md3/integration.zsh` to `~/.zshrc`. Shells without marks still work, just without cards.

## Package id

Default is `com.blazeftl.termuxmd3`, installable beside the original Termux. The official bootstrap and packages hardcode
`/data/data/com.termux`, so with a custom id the app preloads `libmd3pathfix.so` (`patches/files/app/src/main/cpp/md3pathfix.c`):
it maps that prefix to the app data dir for file, exec, `#!`, symlink and environment values. `LD_LIBRARY_PATH` is set for
library lookup, and text files and symlinks are relocated when the bootstrap is extracted.
Pick `com.termux` in the workflow to build without the shim (replaces the official app, needs an uninstall first).

## ABIs

`abi: all` builds one signed APK per ABI (arm64-v8a, armeabi-v7a, x86_64, x86) and a release attaches all of them.

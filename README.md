<div align="center">

<img src=".github/assets/banner.svg" alt="Termux MD3: your terminal, as a conversation" width="100%">

<br><br>

[![Release](https://img.shields.io/github/v/release/BlazeFTL/Termux-MD3?style=for-the-badge&color=D93D60)](https://github.com/BlazeFTL/Termux-MD3/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/BlazeFTL/Termux-MD3/total?style=for-the-badge&color=6D4AE0)](https://github.com/BlazeFTL/Termux-MD3/releases)
[![Build](https://img.shields.io/github/actions/workflow/status/BlazeFTL/Termux-MD3/build.yml?style=for-the-badge&label=build)](https://github.com/BlazeFTL/Termux-MD3/actions/workflows/build.yml)
![Android](https://img.shields.io/badge/Android-7%2B-1B8A5A?style=for-the-badge&logo=android&logoColor=white)
[![License](https://img.shields.io/badge/license-GPLv3-475569?style=for-the-badge)](LICENSE.md)

A Material 3 redesign of [Termux](https://github.com/termux/termux-app) that feels like a chat app.<br>
You send a command. The shell replies in its own bubble.

**[Download latest APK](https://github.com/BlazeFTL/Termux-MD3/releases/latest)**

</div>

## Screenshots

<table>
<tr>
<td align="center" width="33%"><img src=".github/assets/screens/terminal.png" alt="Chat-style terminal"><br><sub><b>Conversation view</b></sub></td>
<td align="center" width="33%"><img src=".github/assets/screens/menu.png" alt="Quick actions menu"><br><sub><b>Quick actions</b></sub></td>
<td align="center" width="33%"><img src=".github/assets/screens/sessions.png" alt="Sessions drawer"><br><sub><b>Sessions</b></sub></td>
</tr>
<tr>
<td align="center"><img src=".github/assets/screens/settings.png" alt="Settings"><br><sub><b>Settings</b></sub></td>
<td align="center"><img src=".github/assets/screens/themes.png" alt="Theme picker"><br><sub><b>Themes</b></sub></td>
<td></td>
</tr>
</table>

## Features

### <img src=".github/assets/icons/code.svg" width="22" align="top"> Chat-like terminal

- Commands and output appear as separate cards. Failed commands get a red border.
- Type or paste freely in the input box, edit, then send.
- Long-press a card to edit, run again, select the block, or share.

### <img src=".github/assets/icons/keyboard.svg" width="22" align="top"> Made for phone typing

- Tab completion for commands, files, and folders.
- Symbol strip, cursor keys, and one-tap snippets such as `pkg install` and `git clone`.
- Direct input for passwords and prompts. Full-screen apps such as `vim` and `htop` get a terminal key panel.

### <img src=".github/assets/icons/history.svg" width="22" align="top"> History and quick actions

- Searchable command history with copy, edit, and run.
- Copy or share the last output, rerun the last command, or clear the screen.

### <img src=".github/assets/icons/folder.svg" width="22" align="top"> Files and setup

- Pick a file or folder and its path goes into the input box.
- First-run sheet for storage, notifications, and background permissions.

### <img src=".github/assets/icons/palette.svg" width="22" align="top"> Ten themes

The whole app, including terminal colors, follows your theme.

<img src=".github/assets/themes.svg" alt="Rose, Ocean, Emerald, Violet, Amber, Teal, Slate, Midnight, Ember and AMOLED" width="100%">

## <img src=".github/assets/icons/shield.svg" width="24" align="top"> Install

1. Back up your data if you already use Termux (`termux-backup`).
2. Uninstall the other Termux build. This app uses the same package name, `com.termux`, with a different signature. **Uninstalling deletes all Termux data.**
3. Install the APK from [Releases](https://github.com/BlazeFTL/Termux-MD3/releases/latest). Most phones need `arm64-v8a`.

Official packages and repositories work unchanged. Termux plugin apps signed with the official key (API, Widget, Boot) cannot be installed alongside it.

> Cards work in Bash automatically. For Zsh, add `source $PREFIX/etc/md3/integration.zsh` to `~/.zshrc`.

## <img src=".github/assets/icons/settings.svg" width="24" align="top"> Build

Open **Actions → Build Termux MD3 → Run workflow** and choose release, version bump, optimization, and ABI.

```sh
python3 patches/patch.py && ./gradlew assembleRelease
```

## <img src=".github/assets/icons/replay.svg" width="24" align="top"> Staying up to date

Upstream files are never edited by hand. Every change is applied at build time by `patches/patch.py`.

The [Sync Upstream](.github/workflows/sync-upstream.yml) workflow runs every Monday. It applies new `termux/termux-app` changes, keeps this README and these workflows, and pushes only if all patches still apply. No secrets are needed.

<details>
<summary><b>Project layout and maintainer setup</b></summary>

| Path | Purpose |
|---|---|
| `patches/patch.py` | Runs all patch modules |
| `patches/p01` – `p12` | Identity, theme, cards, input, app wiring, composer, settings |
| `patches/files/` | New files copied into the source tree |
| `tools/` | Version bump, changelog, last synced upstream commit |
| `signing/` | Shared signing key |

Every build is signed with the key in `signing/`, so new APKs install over old ones.

</details>

## Credits

Built on [termux-app](https://github.com/termux/termux-app) by the Termux developers. Redesign by [BlazeFTL](https://github.com/BlazeFTL).
Released under [GPLv3](LICENSE.md). JetBrains Mono is under the [OFL](patches/files/app/src/main/assets/fonts/OFL.txt).

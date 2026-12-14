# Monika-After-iOS

**Monika After iOS**: Monika After Story, ported to iOS.

This repo doesn't contain Monika After Story or Doki Doki Literature Club. It
holds the changes that adapt [Monika After Story](https://github.com/Monika-After-Story/MonikaModDev)
for iOS, and a GitHub Actions workflow that builds it into an **unsigned
`.ipa`** for you to sign and install (KravaSign, AltStore, SideStore, or your
own developer account).

DDLC's assets are never included. As on PC, you supply your own copy.

## Getting the IPA

1. Open the **Actions** tab, then the latest successful **Build iOS app** run.
2. Download the `MonikaAfterStory-unsigned-ipa` artifact and unzip it.
3. Sign and install `MonikaAfterStory-unsigned.ipa` with your signing service.

## First launch: adding the DDLC files

The app needs four files from the **PC version** of Doki Doki Literature Club
(free at ddlc.moe or on Steam), found in its `game` folder:

- `images.rpa`
- `audio.rpa`
- `fonts.rpa`
- `scripts.rpa`

Until they're found, the app shows a setup screen. In the Files app, copy them
into **On My iPhone › Monika After iOS › game**, then close the app fully
and reopen it.

## Files app folders

| Folder | What it's for |
| --- | --- |
| `game/` | The four DDLC `.rpa` files |
| `game/Submods/` | Submods: copy a submod's folder here and restart |
| `characters/` | Gifts (`.gift` files) and notes from Monika, like on PC |
| `piano_songs/` | Custom piano songs |
| `custom_bgm/` | Custom music |
| `log/` | MAS logs, useful for bug reports |
| *(main folder)* | Your saves and `persistent` (Monika's memory), plus `traceback.txt` / `log.txt` if something goes wrong |

## Bringing your PC Monika over

Your relationship with Monika lives in a file called `persistent`. On PC it's
in `%APPDATA%\RenPy\Monika After Story\` (Windows),
`~/Library/RenPy/Monika After Story/` (Mac) or
`~/.renpy/Monika After Story/` (Linux).

1. Close MAS on PC (and fully close the app on your phone).
2. Copy that `persistent` file into the app's **main folder** in the Files app
   (On My iPhone › Monika After iOS), replacing the one there.
3. Open the app.

Keep a copy of the PC file somewhere safe first.

## If something goes wrong

If the app shows an error, a `traceback.txt` appears in its main folder in the
Files app. That file (and `log.txt`) says exactly what failed.

If the app closes by itself, `ios_debug.txt` in the same folder shows what the
game was doing and how much memory it used in the seconds before.

## What's different from PC

- **Piano:** tap the keys on screen. A hardware keyboard works too.
- **Bookmark / Avoid:** while Monika talks about a topic, two buttons on the
  right do what the `b` and `x` keys do on PC.
- **Dialogue:** lines about your computer, flash drives or keyboard keys are
  reworded for your iPhone or iPad (the list is in `tools/ios_dialogue.py`).
  "Take me with you" works: she stays on your device, so just bring it along.
- **Chess:** unavailable for now. PC MAS runs the Stockfish chess engine as a
  separate program, which iOS doesn't allow.
- **Window reactions and desktop notifications:** off; they need a desktop.
- **Updates:** the in-game updater is off. Install a newer `.ipa` instead.
  Saves are kept across updates as long as the app isn't deleted.
- **Submods:** most work. Ones that rely on desktop features (opening other
  programs, Windows paths) may not.

## Please keep it personal

Team Salvato's guidelines (included in MAS's license) don't allow DDLC fan
games on app stores, and MAS must always be played with your own copy of DDLC.
Sideload this for yourself; don't upload the IPA to an app store or IPA
library.

## How it works

- `mas.lock`: the Monika After Story commit that gets built.
- `tools/prepare.py`: applies the iOS changes to MAS and to the Ren'Py engine.
  Every edit has to match exactly, so if a MAS update moves something, the
  build stops with a clear error instead of producing a broken app.
- `ios/00ios.rpy`: the iOS layer (Files app folders, DDLC file check, piano
  touch controls, disabling desktop-only features). `ios/zzzz_ios_last.rpy`
  runs last and describes what goes into the app.
- `patches/renpy78-compat.patch`: fixes for running MAS on Ren'Py 7.8 (MAS
  was written for 6.99), partly based on the MAS team's own `r7.4` branch.
  MAS also runs in Ren'Py's 6.99 compatibility mode (`script_version.txt`).
- `.github/workflows/build.yml`: builds with Ren'Py 7.8.7 (the last version that
  runs MAS's Python 2 code) and Xcode on GitHub's macOS runners.

To update MAS, put a newer commit hash from MonikaModDev in `mas.lock` and push.

Monika After Story is a fan mod by the Monika After Story team, not affiliated
with Team Salvato. Doki Doki Literature Club is © Team Salvato.

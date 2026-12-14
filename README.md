# Monika-After-iOS

Monika After Story, ported to iOS.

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

The app needs three files from the **PC version** of Doki Doki Literature Club
(free at ddlc.moe or on Steam), found in its `game` folder:

- `images.rpa`
- `audio.rpa`
- `fonts.rpa`
- `scripts.rpa`

Until they're found, the app shows a setup screen. In the Files app, copy them
into **On My iPhone › Monika After Story › game**, then close the app fully
and reopen it. Don't copy `scripts.rpa`; it's ignored if you do.

## Files app folders

| Folder | What it's for |
| --- | --- |
| `game/` | The four DDLC `.rpa` files |
| `game/Submods/` | Submods: copy a submod's folder here and restart |
| `characters/` | Gifts (`.gift` files) and notes from Monika, like on PC |
| `piano_songs/` | Custom piano songs |
| `custom_bgm/` | Custom music |
| `log/` | MAS logs, useful for bug reports |

## What's different from PC

- **Piano:** tap the keys on screen. A hardware keyboard works too.
- **Chess:** unavailable for now. PC MAS runs the Stockfish chess engine as a
  separate program, which iOS doesn't allow.
- **Window reactions and desktop notifications:** off; they need a desktop.
- **Updates:** the in-game updater is off. Install a newer `.ipa` instead.
  Saves are kept across updates as long as the app isn't deleted.
- **Submods:** most work. Ones that rely on desktop features (opening other
  programs, Windows paths) may not.

## How it works

- `mas.lock`: the Monika After Story commit that gets built.
- `tools/prepare.py`: applies the iOS changes to MAS and to the Ren'Py engine.
  Every edit has to match exactly, so if a MAS update moves something, the
  build stops with a clear error instead of producing a broken app.
- `ios/00ios.rpy`: the iOS layer (Files app folders, DDLC file check, piano
  touch controls, disabling desktop-only features).
- `.github/workflows/build.yml`: builds with Ren'Py 7.8.7 (the last version that
  runs MAS's Python 2 code) and Xcode on GitHub's macOS runners.

To update MAS, put a newer commit hash from MonikaModDev in `mas.lock` and push.

Monika After Story is a fan mod by the Monika After Story team, not affiliated
with Team Salvato. Doki Doki Literature Club is © Team Salvato.

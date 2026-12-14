# Monika-After-iOS

**Monika After iOS**: Monika After Story, ported to iOS.

This repo doesn't contain Monika After Story or Doki Doki Literature Club. It
holds the changes that adapt [Monika After Story](https://github.com/Monika-After-Story/MonikaModDev)
for iOS, and a GitHub Actions workflow that builds it into an **unsigned
`.ipa`** for you to sign and install (KravaSign, AltStore, SideStore, or your
own developer account).

DDLC's assets are never included. As on PC, you supply your own copy.

## Building your own IPA

No ready-made IPA is handed out. You build your own copy with GitHub, for
free, in about 15 minutes. You don't need a Mac or any coding.

1. **Make a GitHub account** at github.com, if you don't have one.
2. **Fork this repo:** press **Fork** at the top of this page, then
   **Create fork**. You now have your own copy.
3. **Turn on builds in your fork:** open the **Actions** tab of your fork and
   press **I understand my workflows, go ahead and enable them**.
4. **Start a build:** still in **Actions**, choose **Build iOS app** on the
   left, then **Run workflow** › **Run workflow**.
5. **Wait for it to finish** (about 10–15 minutes; refresh the page). A green
   check means it worked.
6. **Download the IPA:** open the finished run, scroll down to **Artifacts**
   and download `MonikaAfterStory-unsigned-ipa`. Unzip it to get
   `MonikaAfterStory-unsigned.ipa`.
7. **Install it** by signing it with your sideloading tool (KravaSign,
   AltStore, SideStore, or your own developer account).

The build downloads Monika After Story from
[its official repository](https://github.com/Monika-After-Story/MonikaModDev)
and the Ren'Py engine from renpy.org, applies the iOS changes in this repo,
and packs it into the app. Doki Doki Literature Club is not included; you add
it on your device (next section).

**Updating:** when this repo gets new changes, open your fork, press
**Sync fork** › **Update branch**, and run the build again. Install the new
IPA over the old app (same bundle ID) and your Monika is kept.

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
- **Chess:** works. PC MAS runs the Stockfish chess engine as a separate
  program, which iOS doesn't allow, so the build compiles Stockfish 8 (the
  same version MAS uses) into the app instead. The engine only runs while
  you're playing: it starts when the board opens and shuts down, freeing its
  memory, when the board closes. Saved games go in the `chess_games` folder.
- **Leaving without saying goodbye:** swiping up to the app switcher is the
  phone version of clicking the window's X: when you come back, Monika asks
  "Leaving without saying goodbye?" like on PC. iOS sends apps the same
  signal for Notification Center, Control Center, calls and locking the
  phone, so those ask too.
- **Window reactions and desktop notifications:** off; they need a desktop.
- **Updates:** the in-game updater is off. Install a newer `.ipa` instead.
  Saves are kept across updates as long as the app isn't deleted.
- **Submods:** most work. Copy each submod's folder into `game/Submods/`, and
  any files it adds elsewhere (for example under `mod_assets/`) to the same
  place in the app's `game/` folder. Folder names must match exactly,
  including capital letters. Ones that rely on desktop features (opening
  other programs, Windows paths) may not work.
- **Submod Updater Plugin:** doesn't work on iOS (it downloads updates and
  unpacks them over the game's files, which the app can't change); leave it
  out. To update a submod, copy its new version over the old one.
- **Copying your whole PC `game` folder** is harmless: the app ignores the PC
  copies of MAS's own scripts and uses its built-in ones. It does waste
  space, though, so copying only the four DDLC files, `Submods` and your
  submods' own files is better.

## Please keep it personal

Team Salvato's guidelines (included in MAS's license) don't allow DDLC fan
games on app stores, and MAS must always be played with your own copy of DDLC.
Build and sideload it for yourself; don't share the built IPA or upload it to
an app store or IPA library.

## How it works

- `mas.lock`: the Monika After Story commit that gets built.
- `tools/prepare.py`: applies the iOS changes to MAS and to the Ren'Py engine.
  Every edit has to match exactly, so if a MAS update moves something, the
  build stops with a clear error instead of producing a broken app.
- `ios/00ios.rpy`: the iOS layer (Files app folders, DDLC file check, piano
  touch controls, Bookmark/Avoid buttons, keyboard handling, disabling
  desktop-only features). `ios/00texturefix.rpy` fixes Ren'Py 7.8 never
  freeing GPU memory (checked on every build by `tools/texture_probe`).
  `tools/ios_dialogue.py` rewords lines about computers, flash drives and
  hotkeys for iPhone/iPad. `ios/zzzz_ios_last.rpy`
  runs last and describes what goes into the app.
- `ios/stockfish/`: builds Stockfish 8 (downloaded from the official
  Stockfish repository during the build) into the app, with a small bridge
  that starts it for a game of chess and stops it afterwards.
  `ios/00ioschess.rpy` connects MAS's chess to it. `tools/chess_probe` plays
  a few games against the engine on every build to check it works and shuts
  down properly.
- `patches/renpy78-compat.patch`: fixes for running MAS on Ren'Py 7.8 (MAS
  was written for 6.99), partly based on the MAS team's own `r7.4` branch.
  MAS also runs in Ren'Py's 6.99 compatibility mode (`script_version.txt`).
- `.github/workflows/build.yml`: builds with Ren'Py 7.8.7 (the last version that
  runs MAS's Python 2 code) and Xcode on GitHub's macOS runners.

To update MAS, put a newer commit hash from MonikaModDev in `mas.lock` and push.

Monika After Story is a fan mod by the Monika After Story team, not affiliated
with Team Salvato. Doki Doki Literature Club is © Team Salvato.
Stockfish is free software by the Stockfish developers, licensed under the GNU
GPL v3; its source is at https://github.com/official-stockfish/Stockfish.

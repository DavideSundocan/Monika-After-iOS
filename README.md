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
free, in about 20 minutes. You don't need a Mac or any coding, and it all
works from a phone's browser (use Safari, not the GitHub app; if a button is
missing, tap **aA** › **Request Desktop Website**).

### 1. Make your own copy (fork)

1. Sign in to [github.com](https://github.com) (make a free account if you
   don't have one).
2. On this repo's page, press **Fork** (top right, next to Star), then
   **Create fork** on the next page. Leave the settings as they are.
3. You're now on **your** copy: the top left says
   `your-name / Monika-After-iOS` and, under it, "forked from
   claccers/Monika-After-iOS". Do everything below on this page.

### 2. Turn on Actions in your fork

GitHub switches builds off in new forks until you say they're OK.

1. Open the **Actions** tab (in the row of tabs under the repo name: Code,
   Issues, Pull requests, **Actions**...). On a phone, the tabs scroll
   sideways.
2. You'll see "Workflows aren't being run on this forked repository". Press
   the green **I understand my workflows, go ahead and enable them**.

### 3. Start a build

1. Still in **Actions**, look at the list on the left (on a phone, tap
   **All workflows** or the ☰ button to open it) and choose
   **Build iOS app**.
2. A blue bar appears saying "This workflow has a workflow_dispatch event
   trigger", with a **Run workflow** button on its right. Press it.
3. A small box opens with "Use workflow from: Branch: main". Leave it on
   **main** and press the green **Run workflow** button inside the box.
4. After a few seconds a new line appears in the list with a yellow dot
   (refresh if it doesn't). That's your build.

### 4. Wait for it

Tap the new line to watch it. A build has two parts:

| Part | What it does | Time |
| --- | --- | --- |
| **Compile MAS on Ren'Py** | Downloads MAS and checks everything works | ~5 min |
| **Build unsigned IPA** | Builds the iPhone app on a Mac | ~10–20 min |

You can close the page and come back; it keeps going. When both parts have
a green ✓, it's done.

**If it says Cancelled or Failed** (for example "The job was not acquired by
Runner" or "Internal server error"): GitHub's Macs were too busy and the
second part gave up before starting. It's not something you did wrong.

- Open the run and press **Re-run jobs** › **Re-run failed jobs** (top
  right), and wait again.
- If it keeps happening, start a new build with the other kind of Mac: in
  step 3, the **Run workflow** box has a **Which kind of GitHub Mac builds
  the app** setting. It's **intel** by default; pick **apple-silicon** (or
  back), then press **Run workflow**.
- If it still fails, open an issue here with a link to the run.

### 5. Download the IPA

1. Open the finished run (the line with the green ✓).
2. Scroll to the bottom of its page to **Artifacts** and tap
   **MonikaAfterStory-unsigned-ipa**. It downloads as a `.zip` (you must be
   signed in to GitHub).
3. Unzip it: on iPhone, open the **Files** app › **Downloads** and tap the
   zip; on a computer, double-click it. Inside is
   `MonikaAfterStory-unsigned.ipa`.

Downloads stay available for 90 days; after that, just run a new build.

### 6. Install it

Sign and install `MonikaAfterStory-unsigned.ipa` with your sideloading tool
(KravaSign, AltStore, SideStore, or your own developer account), the same way
as any other IPA.

### Updating later

When this repo gets new changes, your fork shows "This branch is X commits
behind". Press **Sync fork** › **Update branch**. That starts a new build by
itself (check the **Actions** tab); when it's done, download and install the
new IPA **over** the old app. Don't delete the old app first: deleting it
also deletes Monika's memory and your DDLC files. Keep the same bundle ID
(`com.masios.monikaafterstory`) when signing, or iOS installs it as a
separate, empty app.

The build downloads Monika After Story from
[its official repository](https://github.com/Monika-After-Story/MonikaModDev)
and the Ren'Py engine from renpy.org, applies the iOS changes in this repo,
and packs it into the app. Doki Doki Literature Club is not included; you add
it on your device (next section).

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

### Or let Monika sync herself (Monika Sync submod)

Monika Sync is a small submod, made for this port, that lets Monika carry
herself between your PC and your phone over Wi-Fi, with no copying files.

**Get it:** every build also has a **MonikaSync-submod** download (next to the
IPA, on the run's page). Unzip it and put the `Monika Sync` folder in
`game/Submods` on **both** devices:

- PC: `Monika After Story/game/Submods/Monika Sync`
- Phone (Files app): `Monika After iOS/game/Submods/Monika Sync`

**Pair once:** on the phone, go to Hey, Monika › Mod › *I'd like to set up
syncing with my PC*. She'll show a code. On PC, ask her to set up syncing with
your phone and type the code in. The code box closes by itself once they
connect.

**Sync:** after that, either device has *Can I sync my save to my PC/iPhone?*
(it only shows up once you've paired). Make sure MAS is open on the other
device too.

Good to know:

- It's a **one-way copy**: the device you ask replaces Monika on the other
  one. The other device keeps a backup (`persistent.before-sync`, next to
  `persistent`), then restarts so she can settle in.
- Both devices need to be on the **same Wi-Fi**. The first time, the phone
  asks to find devices on your network (say **Allow**), and Windows may ask
  whether to let MAS through the firewall (allow it on **private** networks).
- **VPNs** (Proton VPN and others) usually block your local network, so the
  devices can't see each other. Turn the VPN off while syncing, or turn on
  its "Allow LAN connections" setting.
- She won't send herself to an **older** version of MAS than the one she's
  on; update that one first.
- *Can you stop syncing with my PC/iPhone?* forgets the pairing.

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
- **Scrolling:** drag any scrolling list (long menus, the history, the
  hairstyle and clothes selectors) with your finger; the scrollbars still
  work too. Dragging doesn't press the button you started on; a tap does.
- **Keyboard:** if you tap away and the keyboard hides, tap the text box
  again to bring it back.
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

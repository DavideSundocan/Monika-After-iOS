#!/usr/bin/env python3
"""
Turns a checkout of Monika After Story into an iOS-ready Ren'Py project, and
patches a Ren'Py SDK so iOS builds load files from the app's Documents folder.

    python3 tools/prepare.py --mas "path/to/Monika After Story" [--renpy path/to/renpy-sdk]

Every edit must match exactly where expected. If MAS or Ren'Py changes so an
edit no longer applies, this script stops with an error naming the edit,
instead of producing a build that silently misbehaves.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def fail(msg):
    sys.exit("prepare.py: " + msg)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def replace_once(path, old, new, what):
    text = read(path)
    count = text.count(old)
    if count != 1:
        fail("{}: expected 1 match in {}, found {}".format(what, path, count))
    write(path, text.replace(old, new))
    print("patched:", what)


# --------------------------------------------------------------------------
# MAS

# config.basedir is MAS's install folder. On iOS it's the read-only app
# bundle, so every use of it is redirected to the writable user dir, except
# reads of files shipped inside game/ (sprites, songs, chess assets...).
BASEDIR_RE = re.compile(
    r"""(?:renpy\.)?config\.basedir(?!\s*\+\s*["']/game)"""
)


def rewrite_basedir(game):
    changed = 0
    for root, dirs, files in os.walk(game):
        # third-party python code never touches basedir; dev/ isn't shipped
        dirs[:] = [d for d in dirs if d not in ("python-packages", "dev")]
        for fn in files:
            if not fn.endswith(".rpy") or fn in ("00ios.rpy", "zzzz_ios_last.rpy"):
                continue
            path = os.path.join(root, fn)
            text = read(path)
            new, n = BASEDIR_RE.subn("renpy.config.mas_userdir", text)
            if n:
                write(path, new)
                changed += n
    if changed < 40:
        fail("basedir rewrite: only {} uses found, MAS layout changed?".format(changed))
    print("patched: {} config.basedir uses -> mas_userdir".format(changed))


CODING_RE = re.compile(r"^[ \t\f]*#.*?coding[:=][ \t]*[-_.a-zA-Z0-9]+")


def strip_coding_lines(game):
    """
    Ren'Py 7.8 imports game/python-packages from already-decoded text, and
    Python 2 refuses to compile that if it still has a coding declaration.
    Blank those lines (keeping line numbers) in the bundled libraries.
    """
    changed = 0
    for root, dirs, files in os.walk(os.path.join(game, "python-packages")):
        for fn in files:
            if not fn.endswith(".py"):
                continue
            path = os.path.join(root, fn)
            with open(path, "rb") as f:
                lines = f.read().split(b"\n")
            hit = False
            for i in range(min(2, len(lines))):
                if CODING_RE.match(lines[i].decode("latin-1")):
                    lines[i] = b""
                    hit = True
            if hit:
                with open(path, "wb") as f:
                    f.write(b"\n".join(lines))
                changed += 1
    print("patched: coding lines removed from {} bundled .py files".format(changed))


def patch_mas(mas):
    game = os.path.join(mas, "game")
    if not os.path.isfile(os.path.join(game, "script-ch30.rpy")):
        fail("{} doesn't look like the 'Monika After Story' folder".format(mas))

    # Ren'Py 6.99 -> 7.8 compatibility fixes, kept as a normal diff against
    # the commit in mas.lock (regenerate it when updating MAS).
    patch = os.path.join(REPO, "patches", "renpy78-compat.patch")
    try:
        subprocess.check_call(
            ["git", "apply", "--whitespace=nowarn", patch],
            cwd=os.path.dirname(os.path.abspath(mas)),
        )
    except subprocess.CalledProcessError:
        fail("patches/renpy78-compat.patch doesn't apply to this MAS version")
    print("applied: renpy78-compat.patch")

    for fn in ("00ios.rpy", "00ioschess.rpy", "00iosleave.rpy", "00iostouch.rpy", "00texturefix.rpy", "zzzz_ios_last.rpy"):
        shutil.copy(os.path.join(REPO, "ios", fn), game)
        print("added:", fn)

    rewrite_basedir(game)
    strip_coding_lines(game)

    # First-launch check for the DDLC archives, before anything is shown.
    replace_once(
        os.path.join(game, "splash.rpy"),
        "label splashscreen:\n",
        "label splashscreen:\n    call mas_ios_check_assets\n",
        "splash: DDLC files check",
    )

    # Chess: PC MAS runs Stockfish as a separate program, which iOS forbids.
    # The iOS build compiles Stockfish into the app instead (ios/stockfish/),
    # and ios/00ioschess.rpy gives MAS an object that works like the process.
    # Chess is only offered if the engine is actually in the app.
    replace_once(
        os.path.join(game, "zz_games.rpy"),
        "    def is_platform_good_for_chess():\n        import platform\n",
        "    def is_platform_good_for_chess():\n"
        "        if renpy.ios:\n"
        "            return store.mas_ios_chess.available()\n"
        "        import platform\n",
        "chess: offered when the built-in engine is present",
    )
    replace_once(
        os.path.join(game, "chess.rpy"),
        "            if renpy.windows:\n"
        "                startupinfo = subprocess.STARTUPINFO()\n",
        "            if renpy.ios:\n"
        "                try:\n"
        "                    self.stockfish = store.mas_ios_chess.open_engine()\n"
        "                except Exception as ex:\n"
        "                    mas_utils.mas_log.exception(ex)\n"
        "                    renpy.jump(\"mas_chess_cannot_work_embarrassing\")\n"
        "\n"
        "            elif renpy.windows:\n"
        "                startupinfo = subprocess.STARTUPINFO()\n",
        "chess: use the built-in engine on iOS",
    )

    # Custom clothes, hair and accessories (spritepacks) are described by
    # .json files in mod_assets/monika/j. MAS lists that folder directly on
    # disk, so on iOS it would only see the app's own copy; also read the
    # ones the player copied into Documents/game (their images are found
    # through Ren'Py's search path, which already includes Documents/game).
    replace_once(
        os.path.join(game, "zz_spritejsons.rpy"),
        "        json_files = sprite_station.getPackageList(\".json\")\n"
        "\n"
        "        if len(json_files) < 1:\n"
        "            return\n"
        "\n"
        "        # otherwise we have stuff\n"
        "        for j_obj in json_files:\n"
        "            j_path = sprite_station.station + j_obj\n",
        "        json_files = sprite_station.getPackageList(\".json\")\n"
        "        j_paths = [ sprite_station.station + j_obj for j_obj in json_files ]\n"
        "\n"
        "        # Monika After iOS: spritepacks copied into the Files app.\n"
        "        if renpy.ios:\n"
        "            import os\n"
        "            ios_j = os.path.join(os.path.expanduser(\"~/Documents\"), \"game\", \"mod_assets\", \"monika\", \"j\")\n"
        "            if os.path.isdir(ios_j):\n"
        "                for j_obj in sorted(os.listdir(ios_j)):\n"
        "                    if j_obj.lower().endswith(\".json\") and j_obj not in json_files:\n"
        "                        j_paths.append(os.path.join(ios_j, j_obj))\n"
        "\n"
        "        if len(j_paths) < 1:\n"
        "            return\n"
        "\n"
        "        # otherwise we have stuff\n"
        "        for j_path in j_paths:\n",
        "sprites: also load spritepacks from Documents/game",
    )

    # MAS ships its own _ssl builds for old Ren'Py. The engine's Python has
    # ssl built in on iOS, so use that.
    replace_once(
        os.path.join(game, "0imports.rpy"),
        "            this is a hack.\n            \"\"\"\n            import sys\n",
        "            this is a hack.\n            \"\"\"\n            import sys\n\n"
        "            if renpy.ios:\n"
        "                try:\n"
        "                    import ssl\n"
        "                    return True\n"
        "                except Exception:\n"
        "                    return False\n",
        "ssl: use built-in module on iOS",
    )

    # A persistent saved by the setup screen (shown before the DDLC files are
    # added, with MAS not loaded) has no version number yet. MAS would call
    # it corrupt; treat it as a fresh start instead.
    replace_once(
        os.path.join(game, "zz_backup.rpy"),
        "            version = per_data.version_number\n",
        "            version = per_data.version_number\n"
        "            if version is None:\n"
        "                return\n",
        "backup: versionless persistent is a fresh start",
    )

    # Branding: "Monika After iOS" name and logo in the game itself.
    # (config.save_directory stays "Monika After Story" so PC saves still
    # match, and it isn't used on iOS anyway.)
    shutil.copy(
        os.path.join(REPO, "ios", "menu_logo.png"),
        os.path.join(game, "mod_assets", "menu_new.png"),
    )
    print("replaced: main menu logo")
    for fn, old, new in [
        ("0config.rpy",
         '    renpy.config.name = "Monika After Story"\n',
         '    renpy.config.name = "Monika After iOS"\n'),
        ("0config.rpy",
         '    config.window_title = "Monika After Story   "\n',
         '    config.window_title = "Monika After iOS   "\n'),
        ("screens.rpy",
         "Please reopen Monika After Story.",
         "Please reopen Monika After iOS."),
        ("screens.rpy",
         '"Monika After Story is up to date."',
         '"Monika After iOS is up to date."'),
        ("screens.rpy",
         '"Please restart Monika After Story."',
         '"Please restart Monika After iOS."'),
        ("script-ch30.rpy",
         "latest stable version of Monika After Story to",
         "latest stable version of Monika After iOS to"),
        ("import_ddlc.rpy",
         "Previous Monika After Story save data",
         "Previous Monika After iOS save data"),
        # The white screen after the Team Salvato logo: always the project link.
        ("splash.rpy",
         'splash_message_default = _("This game is an unofficial fan work, unaffiliated with Team Salvato.")',
         'splash_message_default = "https://github.com/claccers/Monika-After-iOS"'),
        ("splash.rpy",
         "    if renpy.random.randint(0, 3) == 0:\n"
         "        $ splash_message = renpy.random.choice(splash_messages)\n",
         ""),
    ]:
        replace_once(os.path.join(game, fn), old, new, "branding: {}: {}".format(fn, old.strip()[:40]))

    # Phone/tablet wording for lines about computers, flash drives, hotkeys.
    sys.path.insert(0, HERE)
    import ios_dialogue
    for fn, old, new in ios_dialogue.EDITS:
        replace_once(os.path.join(game, fn), old, new, "dialogue: {}: {}".format(fn, old.strip().splitlines()[0][:50]))



# --------------------------------------------------------------------------
# Ren'Py SDK

# renpy.py (it becomes the app's main.py) builds the search path.
RENPY_SEARCHPATH_OLD = """    if commondir and os.path.isdir(commondir):
        searchpath.append(commondir)
"""

RENPY_SEARCHPATH_NEW = """    # Monika After Story iOS: load the player's DDLC archives and submods
    # from Documents/game (visible in the Files app).
    if renpy.ios:
        try:
            ios_game = os.path.join(os.path.expanduser("~/Documents"), "game")
            if not os.path.isdir(ios_game):
                os.makedirs(ios_game)
            searchpath.append(ios_game)
        except Exception as e:
            print("MAS iOS: could not use Documents/game:", e)

""" + RENPY_SEARCHPATH_OLD

# Ren'Py's own log.txt / traceback.txt / errors.txt: on iOS put them in
# Documents, so they can be opened from the Files app and sent in bug reports.
RENPY_LOGDIR_OLD = """    if renpy.android:
        return os.environ['ANDROID_PUBLIC']

    return basedir
"""

RENPY_LOGDIR_NEW = """    if renpy.android:
        return os.environ['ANDROID_PUBLIC']

    # Monika After Story iOS: logs go where the Files app can see them.
    if renpy.ios:
        return os.path.expanduser("~/Documents")

    return basedir
"""


# renpy/script.py finds the game's scripts in every folder on the search path.
# Players sometimes copy their whole PC game folder into Documents/game, which
# brings a second (PC) copy of all of MAS's scripts. Load a script only from
# the app if the app already has it; scripts that are new (submods) still load.
RENPY_SCRIPTS_OLD = """            if (fn, dir) not in target:
                target.append((fn, dir))
"""

RENPY_SCRIPTS_NEW = """            if (
                renpy.ios
                and dir is not None
                and dir.replace("\\\\", "/").endswith("/Documents/game")
                and any(f == fn and d is not None and d != dir for f, d in target)
            ):
                continue

""" + RENPY_SCRIPTS_OLD


def patch_renpy(sdk):
    main = os.path.join(sdk, "renpy", "main.py")
    launcher = os.path.join(sdk, "renpy.py")
    if not (os.path.isfile(main) and os.path.isfile(launcher)):
        fail("{} doesn't look like a Ren'Py SDK".format(sdk))
    script = os.path.join(sdk, "renpy", "script.py")
    if "/Documents/game" not in read(script):
        replace_once(script, RENPY_SCRIPTS_OLD, RENPY_SCRIPTS_NEW, "renpy: app's own scripts win over copies in Documents/game")
    if "Monika After Story iOS" in read(launcher):
        print("Ren'Py SDK already patched")
        return
    replace_once(launcher, RENPY_SEARCHPATH_OLD, RENPY_SEARCHPATH_NEW, "renpy: Documents/game search path")
    replace_once(launcher, RENPY_LOGDIR_OLD, RENPY_LOGDIR_NEW, "renpy: logs in Documents")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mas", help="the 'Monika After Story' folder")
    ap.add_argument("--renpy", help="a Ren'Py SDK folder")
    args = ap.parse_args()

    if not args.mas and not args.renpy:
        ap.error("give --mas, --renpy, or both")
    if args.mas:
        patch_mas(args.mas)
    if args.renpy:
        patch_renpy(args.renpy)


if __name__ == "__main__":
    main()

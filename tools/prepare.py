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
            if not fn.endswith(".rpy") or fn == "00ios.rpy":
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

    shutil.copy(os.path.join(REPO, "ios", "00ios.rpy"), game)
    print("added: 00ios.rpy")

    rewrite_basedir(game)
    strip_coding_lines(game)

    # First-launch check for the DDLC archives, before anything is shown.
    replace_once(
        os.path.join(game, "splash.rpy"),
        "label splashscreen:\n",
        "label splashscreen:\n    call mas_ios_check_assets\n",
        "splash: DDLC files check",
    )

    # Chess runs the Stockfish engine as a separate program; iOS forbids that.
    replace_once(
        os.path.join(game, "zz_games.rpy"),
        "    def is_platform_good_for_chess():\n        import platform\n",
        "    def is_platform_good_for_chess():\n"
        "        if renpy.ios:\n"
        "            return False\n"
        "        import platform\n",
        "chess: no Stockfish on iOS",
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

    # MAS puts its files in a PC mod zip. Put them in the normal "all" file
    # list so the iOS package includes them, and leave out desktop binaries
    # and sources (the compiled .rpyc files are what ships).
    options = os.path.join(game, "options.rpy")
    text = read(options)
    text, n = re.subn(
        r"build\.classify\((.+?),\s*build\.name\)",
        r'build.classify(\1, "all")',
        text,
    )
    if n < 5:
        fail("options.rpy: expected MAS build.classify rules, found {}".format(n))
    write(options, text)
    replace_once(
        options,
        '    build.classify("game/gui/**", "all")',
        "    # iOS: no desktop binaries or script sources in the app\n"
        '    build.classify("game/mod_assets/games/chess/stockfish*", None)\n'
        '    build.classify("game/python-packages/ssl/**", None)\n'
        '    build.classify("game/**.pyd", None)\n'
        '    build.classify("game/**.dll", None)\n'
        '    build.classify("game/**.so", None)\n'
        '    build.classify("game/**.exe", None)\n'
        '    build.classify("game/**.rpy", None)\n'
        '    build.classify("game/**.rpyc", "all")\n'
        '    build.classify("game/gui/**", "all")',
        "options: iOS file lists",
    )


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

RENPY_ARCHIVES_OLD = """    renpy.config.archives.reverse()
"""

RENPY_ARCHIVES_NEW = """    renpy.config.archives.reverse()

    # Monika After Story iOS: DDLC's own scripts clash with MAS's.
    if renpy.ios:
        renpy.config.archives = [ a for a in renpy.config.archives if a != "scripts" ]
"""


def patch_renpy(sdk):
    main = os.path.join(sdk, "renpy", "main.py")
    launcher = os.path.join(sdk, "renpy.py")
    if not (os.path.isfile(main) and os.path.isfile(launcher)):
        fail("{} doesn't look like a Ren'Py SDK".format(sdk))
    if "Monika After Story iOS" in read(main):
        print("Ren'Py SDK already patched")
        return
    replace_once(launcher, RENPY_SEARCHPATH_OLD, RENPY_SEARCHPATH_NEW, "renpy: Documents/game search path")
    replace_once(main, RENPY_ARCHIVES_OLD, RENPY_ARCHIVES_NEW, "renpy: skip DDLC scripts.rpa")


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

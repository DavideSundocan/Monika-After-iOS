# zzzz_ios_last.rpy
#
# Sorts after every other script, so this early block runs once all of MAS
# has been loaded (and compiled). See mas_ios_finish_load in 00ios.rpy.

python early:
    mas_ios_finish_load()


# What goes into the iOS app. MAS's own build settings (options.rpy) are for
# its PC mod zip and need MAS's startup code, which doesn't run on the build
# server, so the iOS build is described here instead.
init 1500 python:
    import os

    if os.environ.get("MAS_IOS_BUILDHOST"):
        build.name = "Monika_After_Story"
        build.include_update = False

        # Desktop-only binaries and libraries
        build.classify("game/mod_assets/games/chess/stockfish*", None)
        build.classify("game/python-packages/ssl/**", None)
        build.classify("game/**.pyd", None)
        build.classify("game/**.dll", None)
        build.classify("game/**.so", None)
        build.classify("game/**.exe", None)

        # Ship compiled scripts only; MAS's developer tools stay out
        build.classify("game/dev/**", None)
        build.classify("game/**.rpy", None)
        build.classify("game/**.rpyc", "all")

        # PC-only extras
        build.classify("README.html", None)
        build.classify("CustomIcon*", None)
        build.classify("icon.*", None)
        build.classify("update/**", None)

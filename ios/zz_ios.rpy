# zz_ios.rpy
#
# iOS support layer for Monika After Story.
#
# On iOS the app bundle (where the game lives) is read-only, and no app can
# read another app's files. So everything the player supplies or MAS writes
# lives in the app's Documents folder, which is visible in the Files app
# ("On My iPhone > Monika After Story"):
#
#   Documents/game/          images.rpa, audio.rpa, fonts.rpa from DDLC,
#                            plus Submods/ (loaded at startup)
#   Documents/characters/    gifts (.gift files), notes from Monika, etc.
#   Documents/log/           MAS logs
#
# tools/prepare.py rewrites MAS's writable paths to renpy.config.mas_userdir.
# On every other platform mas_userdir is just config.basedir, so the patched
# source behaves exactly like upstream MAS off iOS.

python early:
    import os

    def _mas_ios_setup_userdir():
        if renpy.ios:
            userdir = os.path.expanduser("~/Documents")
        else:
            userdir = renpy.config.basedir

        userdir = userdir.replace("\\", "/")

        for sub in ("game", "game/Submods", "characters", "log"):
            path = os.path.join(userdir, sub)
            try:
                if not os.path.isdir(path):
                    os.makedirs(path)
            except Exception:
                pass

        renpy.config.mas_userdir = userdir

    _mas_ios_setup_userdir()

    # The DDLC archives MAS needs. scripts.rpa is deliberately absent: DDLC's
    # own scripts clash with MAS and are skipped by the engine patch.
    MAS_IOS_REQUIRED_ARCHIVES = ("images.rpa", "audio.rpa", "fonts.rpa")

    def mas_ios_missing_archives():
        """
        Returns the DDLC archives that could not be found in any search path.
        Always empty off iOS (the PC install has its own checks).
        """
        if not renpy.ios:
            return []

        missing = []
        for fn in MAS_IOS_REQUIRED_ARCHIVES:
            found = False
            for dn in renpy.config.searchpath:
                if os.path.exists(os.path.join(dn, fn)):
                    found = True
                    break
            if not found:
                missing.append(fn)
        return missing


# Shown instead of the game when the DDLC files are missing. Uses only the
# engine's built-in font, since DDLC's fonts are among the missing files.
style mas_ios_text is default:
    font "DejaVuSans.ttf"
    color "#ffffff"
    size 30
    text_align 0.5
    xalign 0.5

style mas_ios_button is default:
    xalign 0.5

style mas_ios_button_text is mas_ios_text:
    color "#ffb3d9"
    hover_color "#ffffff"
    size 34

screen mas_ios_missing_assets(missing):
    modal True
    add Solid("#1b1b1b")

    vbox:
        xalign 0.5
        yalign 0.5
        xmaximum 1100
        spacing 26

        text "Doki Doki Literature Club files needed" style "mas_ios_text" size 42
        text "Monika After Story uses the art, music and fonts from your own copy of Doki Doki Literature Club. These files are missing:" style "mas_ios_text"
        text ", ".join(missing) style "mas_ios_text" color "#ffb3d9"
        text "1. Download Doki Doki Literature Club (PC version) from ddlc.moe or Steam.\n2. Open its \"game\" folder and copy images.rpa, audio.rpa and fonts.rpa.\n3. In the Files app, paste them into:\n    On My iPhone > Monika After Story > game\n4. Close this app completely and open it again." style "mas_ios_text" text_align 0.0 xalign 0.0 size 26

        textbutton "Check again" style "mas_ios_button" text_style "mas_ios_button_text" xalign 0.5 action Return(True)

label mas_ios_check_assets:
    python:
        _mas_ios_missing = mas_ios_missing_archives()

    while _mas_ios_missing:
        call screen mas_ios_missing_assets(_mas_ios_missing)
        python:
            _mas_ios_missing = mas_ios_missing_archives()
            # Archives are indexed at startup only, so files added while the
            # app was running still need a restart to load.
            if not _mas_ios_missing:
                renpy.quit()
    return


init 1 python:
    # Desktop-only features.
    if renpy.ios:
        # Window reactions and desktop notifications need win32 / X11.
        store.mas_windowreacts.can_show_notifs = False
        store.mas_windowreacts.can_do_windowreacts = False


init 999 python:
    if renpy.ios:
        # The in-game updater downloads PC zips over the install; on iOS the
        # app is updated by installing a new .ipa instead.
        store.mas_updater.checkUpdate = lambda: None


init 999 python:
    # Touch controls for the piano.
    #
    # On PC the piano is played with the keyboard. Here a tap on a drawn piano
    # key is turned into the KEYDOWN / KEYUP that key's keyboard key would
    # send, so songs, scoring and Monika's reactions all work unchanged.
    # A hardware keyboard still works as before.
    if renpy.ios:
        import pygame

        _mas_ios_piano_event_orig = PianoDisplayable.event

        def _mas_ios_piano_key_at(self, x, y):
            # Black keys are added after white keys and sit on top of them,
            # so check the list back to front.
            for btn in reversed(self._config_overlays_list):
                if btn._isOverMe(x, y):
                    return btn.return_value
            return None

        def _mas_ios_piano_keycode(self, piano_key):
            # live_keymap maps keyboard key -> piano key; invert it so player
            # remaps are respected.
            for keycode, pkey in self.live_keymap.iteritems():
                if pkey == piano_key:
                    return keycode
            return piano_key

        def _mas_ios_piano_event(self, ev, x, y, st):
            if self.state not in self.CONFIG_STATES:
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    piano_key = _mas_ios_piano_key_at(self, x, y)
                    if piano_key is not None:
                        keycode = _mas_ios_piano_keycode(self, piano_key)
                        self._mas_ios_touch_key = keycode
                        fake = pygame.event.Event(
                            pygame.KEYDOWN,
                            key=keycode,
                            mod=0,
                            unicode=u"",
                            scancode=0,
                            repeat=False,
                        )
                        return _mas_ios_piano_event_orig(self, fake, x, y, st)

                elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                    keycode = getattr(self, "_mas_ios_touch_key", None)
                    if keycode is not None:
                        self._mas_ios_touch_key = None
                        fake = pygame.event.Event(
                            pygame.KEYUP,
                            key=keycode,
                            mod=0,
                            unicode=u"",
                            scancode=0,
                        )
                        return _mas_ios_piano_event_orig(self, fake, x, y, st)

            return _mas_ios_piano_event_orig(self, ev, x, y, st)

        PianoDisplayable.event = _mas_ios_piano_event

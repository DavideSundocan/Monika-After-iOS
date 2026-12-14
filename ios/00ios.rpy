# 00ios.rpy
#
# iOS support layer for Monika After Story.
#
# On iOS the app bundle (where the game lives) is read-only, and no app can
# read another app's files. So everything the player supplies or MAS writes
# lives in the app's Documents folder, which is visible in the Files app
# ("On My iPhone > Monika After iOS"):
#
#   Documents/game/          images.rpa, audio.rpa, fonts.rpa, scripts.rpa
#                            from DDLC,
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

        for sub in ("game", "game/Submods", "characters", "log", "custom_bgm"):
            path = os.path.join(userdir, sub)
            try:
                if not os.path.isdir(path):
                    os.makedirs(path)
            except Exception:
                pass

        renpy.config.mas_userdir = userdir

    _mas_ios_setup_userdir()

    # Diagnostics: Documents/ios_debug.txt (visible in the Files app).
    # A heartbeat every 5 seconds (memory, current label), the call stack of
    # anything that asks the game to quit, and a line when Python exits
    # normally. If the app vanishes, the end of this file tells whether the
    # game quit on purpose or was killed from outside Python.
    def _mas_ios_debug_setup():
        import time, atexit, traceback

        path = os.path.join(renpy.config.mas_userdir, "ios_debug.txt")

        try:
            if os.path.getsize(path) > 512 * 1024:
                os.remove(path)
        except Exception:
            pass

        def log(msg):
            try:
                with open(path, "a") as f:
                    f.write(time.strftime("%H:%M:%S ") + msg + "\n")
            except Exception:
                pass

        def rss_mb():
            # Current memory use, from the Mach task info (macOS/iOS).
            try:
                import ctypes, ctypes.util
                libc = ctypes.CDLL(None)

                class TaskVMInfo(ctypes.Structure):
                    _fields_ = [
                        ("virtual_size", ctypes.c_uint64),
                        ("region_count", ctypes.c_int32),
                        ("page_size", ctypes.c_int32),
                        ("resident_size", ctypes.c_uint64),
                        ("resident_size_peak", ctypes.c_uint64),
                        ("device", ctypes.c_uint64),
                        ("device_peak", ctypes.c_uint64),
                        ("internal", ctypes.c_uint64),
                        ("internal_peak", ctypes.c_uint64),
                        ("external", ctypes.c_uint64),
                        ("external_peak", ctypes.c_uint64),
                        ("reusable", ctypes.c_uint64),
                        ("reusable_peak", ctypes.c_uint64),
                        ("purgeable_volatile_pmap", ctypes.c_uint64),
                        ("purgeable_volatile_resident", ctypes.c_uint64),
                        ("purgeable_volatile_virtual", ctypes.c_uint64),
                        ("compressed", ctypes.c_uint64),
                        ("compressed_peak", ctypes.c_uint64),
                        ("compressed_lifetime", ctypes.c_uint64),
                        ("phys_footprint", ctypes.c_uint64),
                    ]

                info = TaskVMInfo()
                count = ctypes.c_uint32(ctypes.sizeof(info) // 4)
                libc.mach_task_self.restype = ctypes.c_uint32
                # TASK_VM_INFO = 22
                kr = libc.task_info(
                    libc.mach_task_self(), 22,
                    ctypes.byref(info), ctypes.byref(count)
                )
                if kr != 0:
                    return "?"
                return "{}MB (peak {}MB)".format(
                    info.phys_footprint // (1024 * 1024),
                    info.resident_size_peak // (1024 * 1024),
                )
            except Exception as e:
                return "? ({})".format(e)

        log("=== app started")
        atexit.register(lambda: log("python exited normally"))

        import renpy.exports as _ex
        orig_quit = _ex.quit

        def quit_logged(*args, **kwargs):
            log("quit requested:\n" + "".join(traceback.format_stack(limit=12)))
            return orig_quit(*args, **kwargs)

        _ex.quit = quit_logged

        state = { "last" : 0.0 }

        def heartbeat():
            now = time.time()
            if now - state["last"] < 5.0:
                return
            state["last"] = now
            try:
                where = renpy.game.context().current
                where = "{}:{}".format(where[0], where[1]) if isinstance(where, tuple) else str(where)
            except Exception:
                where = "?"
            try:
                # Only the count is meaningful: Ren'Py's byte total isn't
                # lowered by 00texturefix.rpy (it's private to the engine).
                tex_bytes, tex_count = renpy.exports.get_texture_size()
                tex = "{} live".format(tex_count)
            except Exception:
                tex = "?"
            try:
                c = renpy.display.im.cache
                cache = "{}MB/{}MB".format(
                    c.get_total_size() * 4 // (1024 * 1024),
                    c.cache_limit * 4 // (1024 * 1024),
                )
            except Exception:
                cache = "?"
            try:
                import gc
                gcinfo = "{} garbage {}".format(gc.get_count(), len(gc.garbage))
            except Exception:
                gcinfo = "?"
            log("alive  mem {}  textures {}  imagecache {}  gc {}  at {}".format(
                rss_mb(), tex, cache, gcinfo, where))

        renpy.config.periodic_callbacks.append(heartbeat)

        # Every 15 seconds: what's holding on to GPU textures. Samples a few
        # live textures and follows who references them, a few levels up.
        def tname(o):
            t = type(o)
            n = getattr(t, "__name__", "?")
            if n == "instance":
                n = getattr(getattr(o, "__class__", None), "__name__", n)
            return n

        def owner_name(d, skip):
            # For a dict, name the object whose __dict__ it is, if any.
            import gc
            for r in gc.get_referrers(d):
                if id(r) in skip:
                    continue
                if getattr(r, "__dict__", None) is d:
                    return tname(r) + ".__dict__"
            return "dict"

        def texture_report():
            import gc, random, sys
            skip = set()
            objs = gc.get_objects()
            skip.add(id(objs))
            texs = [ o for o in objs if tname(o) in ("GLTexture", "Texture") ]
            skip.add(id(texs))
            del objs

            sizes = { }
            for t in texs:
                try:
                    k = "{}x{}".format(t.width, t.height)
                except Exception:
                    k = "?"
                sizes[k] = sizes.get(k, 0) + 1
            top = sorted(sizes.items(), key=lambda i: -i[1])[:6]

            chains = { }
            sample = random.sample(texs, min(12, len(texs)))
            skip.add(id(sample))
            frame = sys._getframe()

            def refs(o):
                rv = [ ]
                for r in gc.get_referrers(o):
                    if id(r) in skip or r is frame or tname(r) == "frame":
                        continue
                    rv.append(r)
                return rv

            for t in sample:
                parts = [ ]
                cur = t
                for depth in range(5):
                    rs = refs(cur)
                    if not rs:
                        parts.append("(none)")
                        break
                    r = rs[0]
                    n = owner_name(r, skip) if isinstance(r, dict) else tname(r)
                    if len(rs) > 1:
                        n += "(+{})".format(len(rs) - 1)
                    parts.append(n)
                    cur = r
                    skip.add(id(rs))
                key = " <- ".join(parts)
                chains[key] = chains.get(key, 0) + 1

            log("textures: {} live; sizes {}".format(len(texs), top))
            for k, v in sorted(chains.items(), key=lambda i: -i[1]):
                log("  {}x  tex <- {}".format(v, k))

        rstate = { "last" : time.time() }

        def texture_report_periodic():
            now = time.time()
            if now - rstate["last"] < 15.0:
                return
            rstate["last"] = now
            try:
                texture_report()
            except Exception as e:
                log("texture report failed: {!r}".format(e))

        renpy.config.periodic_callbacks.append(texture_report_periodic)

    if renpy.ios:
        try:
            _mas_ios_debug_setup()
        except Exception:
            pass

    # DDLC's and MAS's screens were only designed for the PC layout; the
    # phone/tablet layout variants move the textbox and resize text. Use the
    # PC layout everywhere. (Touch input is unaffected: that was decided when
    # the engine started.)
    #
    # First note what kind of device this is, for Monika's dialogue:
    # "[mas_device]" is phone/tablet, "[mas_device_name]" iPhone/iPad.
    # (Ren'Py asks iOS for the device type and records it as a variant.)
    if renpy.ios and "tablet" in renpy.config.variants:
        mas_device = "tablet"
        mas_device_name = "iPad"
    elif renpy.ios:
        mas_device = "phone"
        mas_device_name = "iPhone"
    else:
        mas_device = "computer"
        mas_device_name = "computer"

    if renpy.ios:
        renpy.config.variants[:] = [
            v for v in renpy.config.variants
            if v not in ("small", "medium", "phone", "tablet", "mobile", "touch", "ios")
        ]
        if "large" not in renpy.config.variants:
            renpy.config.variants.insert(0, "large")
        if "pc" not in renpy.config.variants:
            renpy.config.variants.insert(0, "pc")

    # The DDLC archives MAS needs. MAS uses DDLC's own scripts (GUI settings,
    # transforms...) as well as its art, music and fonts.
    MAS_IOS_REQUIRED_ARCHIVES = ("images", "audio", "fonts", "scripts")

    def mas_ios_missing_archives():
        """
        Returns the DDLC archive files that weren't found at startup.
        Always empty off iOS (MAS on PC has its own check).
        """
        # MAS_IOS_TEST lets CI try the setup-screen path on Linux.
        if not (renpy.ios or os.environ.get("MAS_IOS_TEST")):
            return []

        return [
            a + ".rpa"
            for a in MAS_IOS_REQUIRED_ARCHIVES
            if a not in renpy.config.archives
        ]

    # True when MAS's own init code was skipped (see mas_ios_trim_init).
    mas_ios_trimmed = False

    def mas_ios_trim_init():
        """
        Drops MAS's init code, keeping only Ren'Py's own and the iOS files.
        Called from the last script file to load.

        Used when MAS can't start: on the build server (no DDLC files there,
        but the scripts still get compiled), and
        on a phone without the DDLC files (so the setup screen can show
        instead of an error).
        """
        import sys

        frame = sys._getframe()
        while frame is not None and frame.f_code.co_name != "load_script":
            frame = frame.f_back

        if frame is None or "initcode" not in frame.f_locals:
            raise Exception("MAS iOS: couldn't find the init code list")

        initcode = frame.f_locals["initcode"]

        def keep(entry):
            fn = (getattr(entry[1], "filename", None) or "").replace("\\", "/")
            # The app ships compiled scripts, so names end in .rpyc there.
            if fn.endswith(".rpyc"):
                fn = fn[:-1]
            if "/common/" in fn or fn.startswith("common/"):
                return True
            if fn.endswith("00ios.rpy") or fn.endswith("zzzz_ios_last.rpy"):
                return True
            return False

        initcode[:] = [ entry for entry in initcode if keep(entry) ]

        global mas_ios_trimmed
        mas_ios_trimmed = True

    def mas_ios_finish_load():
        if os.environ.get("MAS_IOS_BUILDHOST"):
            mas_ios_trim_init()
        elif mas_ios_missing_archives():
            mas_ios_trim_init()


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
        xmaximum 1180
        spacing 26

        text "Doki Doki Literature Club files needed" style "mas_ios_text" size 42
        text "Monika After iOS uses the art, music and fonts from your own copy of Doki Doki Literature Club. These files are missing:" style "mas_ios_text"
        text ", ".join(missing) style "mas_ios_text" color "#ffb3d9"
        text "1. Download Doki Doki Literature Club (PC version) from ddlc.moe or Steam.\n2. Open its \"game\" folder and copy images.rpa, audio.rpa, fonts.rpa and scripts.rpa.\n3. In the Files app, paste them into:\n    On My iPhone > Monika After iOS > game\n4. Close this app completely and open it again." style "mas_ios_text" text_align 0.0 xalign 0.0 size 26

        textbutton "Close app" style "mas_ios_button" text_style "mas_ios_button_text" xalign 0.5 action Return(True)

label mas_ios_quit:
    return

label mas_ios_check_assets:
    $ _mas_ios_missing = mas_ios_missing_archives()

    if _mas_ios_missing:
        # Archives are only read at startup, so after adding the files the
        # app has to be reopened.
        call screen mas_ios_missing_assets(_mas_ios_missing)
        $ renpy.quit()

    return


init -1 python:
    # Without MAS's GUI settings (skipped when DDLC files are missing), use a
    # sensible screen size for the setup screen.
    if mas_ios_trimmed:
        config.screen_width = 1280
        config.screen_height = 720
        # MAS's quit label saves MAS data, which isn't loaded here.
        config.label_overrides["quit"] = "mas_ios_quit"


init 1 python:
    # Desktop-only features.
    if renpy.ios and not mas_ios_trimmed:
        # Window reactions and desktop notifications need win32 / X11.
        store.mas_windowreacts.can_show_notifs = False
        store.mas_windowreacts.can_do_windowreacts = False


init 999 python:
    if renpy.ios and not mas_ios_trimmed:
        # Memory. MAS asks for an image cache of 64 screens, and Ren'Py's 6.99
        # compatibility mode also keeps a CPU copy of every image next to its
        # GPU texture. On a phone (where GPU memory counts against the app's
        # limit) that grew until iOS closed the app. Use a fixed-size cache
        # and keep images on the GPU only.
        config.image_cache_size = None
        config.image_cache_size_mb = 200
        config.cache_surfaces = False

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
    if renpy.ios and not mas_ios_trimmed:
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


# Touch buttons for bookmarking a topic or asking Monika not to bring it up
# again. On PC those are the 'b' and 'x' keys; a phone has no keyboard. They
# appear on the right while Monika is talking about a topic, styled like the
# Talk/Extra/Music/Play buttons on the left, and do exactly what the keys do.
init python:
    def mas_ios_topic_buttons_visible():
        try:
            if not (store.mas_hotkeys.bookmark_enabled or store.mas_hotkeys.derandom_enabled):
                return False
            if not mas_HKAllowHotkey():
                return False
            ev_label = persistent.current_monikatopic
            if not ev_label:
                return False
            ev = mas_getEV(ev_label)
            return ev is not None and ev.prompt != ev_label
        except Exception:
            return False

screen mas_ios_topic_buttons():
    zorder 50
    style_prefix "hkb"

    if mas_ios_topic_buttons_visible():
        vbox:
            xanchor 1.0
            xpos 0.95
            yanchor 1.0
            ypos 715

            textbutton _("Bookmark"):
                xysize (140, 35)
                action Function(_mas_hk_bookmark_topic)
            textbutton _("Avoid"):
                xysize (140, 35)
                action Function(_mas_hk_derandom_topic)

init 999 python:
    if renpy.ios and not mas_ios_trimmed:
        config.overlay_screens.append("mas_ios_topic_buttons")


# "Take me with you" goodbyes. On PC, Monika turns herself into a file for a
# flash drive. Here she already lives on the device, so every take-along
# goodbye (holiday ones included, which all go through mas_dockstat_iostart)
# ends with her asking you to bring your phone and a normal goodbye.
label mas_ios_take_along:
    m 1eua "Okay! Just make sure you bring your [mas_device_name] along."
    m 3hub "As long as you have it with you, I'll be right there by your side."
    m 1ekbsa "Take good care of me, okay?"
    m 1hua "Let's go, [player]~"
    return "quit"

init 999 python:
    if renpy.ios and not mas_ios_trimmed:
        config.label_overrides["mas_dockstat_iostart"] = "mas_ios_take_along"


# On-screen keyboard. Ren'Py reopens the keyboard on every redraw while a text
# box is on screen, so on a phone it could never be put away and it covered
# the buttons. Here a tap outside the text box hides the keyboard (and keeps
# it hidden), and a tap on the text box brings it back.
python early:

    def _mas_ios_keyboard_fix():
        import renpy.display.core as core
        import pygame_sdl2 as pygame

        Interface = core.Interface
        state = { "wanted" : True }

        orig_update = Interface.update_text_rect

        def update_text_rect(self):
            text_rect = renpy.store._text_rect
            if text_rect is None:
                text_rect = self.text_rect

            if text_rect is None or state["wanted"]:
                if text_rect is None:
                    # No text box: the next one opens the keyboard as usual.
                    state["wanted"] = True
                return orig_update(self)

            # The player put the keyboard away: keep it hidden.
            if self.old_text_rect is not None:
                pygame.key.stop_text_input()
                self.old_text_rect = None

        def check_tap(self, ev):
            try:
                if ev is None or ev.type != pygame.MOUSEBUTTONDOWN:
                    return

                rect = self.text_rect
                if rect is None:
                    return

                x, y = renpy.display.draw.translate_point(*ev.pos)
                rx, ry, rw, rh = rect
                margin = 20

                inside = (
                    rx - margin <= x <= rx + rw + margin
                    and ry - margin <= y <= ry + rh + margin
                )

                state["wanted"] = inside
            except Exception:
                pass

        orig_wait = Interface.event_wait
        orig_poll = Interface.event_poll

        def event_wait(self):
            ev = orig_wait(self)
            check_tap(self, ev)
            return ev

        def event_poll(self):
            ev = orig_poll(self)
            check_tap(self, ev)
            return ev

        Interface.update_text_rect = update_text_rect
        Interface.event_wait = event_wait
        Interface.event_poll = event_poll

    if renpy.ios:
        try:
            _mas_ios_keyboard_fix()
        except Exception:
            pass

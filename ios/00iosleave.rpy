# "Leaving without saying goodbye?" on iOS.
#
# On PC, clicking the window's X makes Monika ask "Leaving without saying
# goodbye, [player]?". The phone version of that is swiping up to the app
# switcher (or otherwise leaving the app): iOS tells the app, and Ren'Py
# pauses the game until it comes back. When it does, this sends the game the
# same request the X button sends, so the same prompt and replies happen.
#
# iOS uses the same signal for Notification Center, Control Center, calls and
# locking the phone, so those ask too.

python early:

    def _mas_ios_leave_setup():
        import os
        import time

        # MAS_IOS_LEAVE_TEST: lets the CI probe use this off iOS.
        if not (renpy.ios or os.environ.get("MAS_IOS_LEAVE_TEST")):
            return

        import pygame_sdl2 as pygame
        Interface = renpy.display.core.Interface

        state = { "pending": False }

        _orig_check_suspend = Interface.check_suspend

        def check_suspend(self, ev):
            rv = _orig_check_suspend(self, ev)
            # True means the app went away and has just come back.
            if rv:
                state["pending"] = True
            return rv

        Interface.check_suspend = check_suspend

        def should_prompt():
            store = renpy.store
            iface = renpy.display.interface

            # First-launch setup screen, or the main menu (where the X
            # quits straight away instead of asking).
            if getattr(store, "mas_ios_trimmed", False):
                return False
            if getattr(store, "main_menu", False):
                return False

            # The prompt is already up: asking again would make Ren'Py quit
            # (a second close request in a row means "really quit").
            if iface is None or iface.in_quit_event:
                return False
            if time.time() - iface.quit_time < 2:
                return False
            for name in ("confirm", "quit_dialog", "dialog", "yesno_prompt"):
                if renpy.get_screen(name):
                    return False
            return True

        def on_interact():
            if not state["pending"]:
                return
            state["pending"] = False
            try:
                if should_prompt():
                    pygame.event.post(pygame.event.Event(pygame.QUIT))
            except Exception:
                pass

        # Runs at the start of every interaction, including the one restarted
        # when the app comes back.
        renpy.config.interact_callbacks.append(on_interact)

    _mas_ios_leave_setup()

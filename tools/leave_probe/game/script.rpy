# A tiny Ren'Py game for CI: checks ios/00iosleave.rpy. It fakes the app
# going to the background and coming back (the events iOS sends for the app
# switcher) and checks that the window-close action runs, but not when the
# close prompt is already showing or on the main menu.
# Writes the result to probe_result.txt.

init python:
    quit_requests = [ ]

    def _probe_quit_action():
        quit_requests.append(1)

    config.quit_action = Function(_probe_quit_action)

screen confirm():
    text "Leaving without saying goodbye?"

label main_menu:
    return

label start:
    python:
        import os
        import pygame_sdl2 as pygame

        out = [ ]

        import time

        def leave_and_return():
            # Wait out the "just asked" guard, so each case tests its own check.
            time.sleep(2.5)
            del quit_requests[:]
            pygame.event.post(pygame.event.Event(pygame.APP_WILLENTERBACKGROUND))
            pygame.event.post(pygame.event.Event(pygame.APP_DIDENTERFOREGROUND))
            # A couple of interactions, so the events get handled.
            renpy.pause(0.5, hard=True)
            renpy.pause(0.5, hard=True)
            return len(quit_requests)

        n = leave_and_return()
        out.append("normal: close action ran {} time(s)".format(n))
        ok = n == 1

        renpy.show_screen("confirm")
        n = leave_and_return()
        renpy.hide_screen("confirm")
        out.append("prompt already showing: close action ran {} time(s)".format(n))
        ok = ok and n == 0

        store.main_menu = True
        n = leave_and_return()
        store.main_menu = False
        out.append("main menu: close action ran {} time(s)".format(n))
        ok = ok and n == 0

        out.append("OK" if ok else "FAILED")

        with open(os.path.join(config.basedir, "probe_result.txt"), "w") as f:
            f.write("\n".join(out) + "\n")

        renpy.quit()

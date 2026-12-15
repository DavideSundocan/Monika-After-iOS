# A tiny Ren'Py game for CI: checks ios/00iostouch.rpy. It shows a list
# that scrolls (like MAS's menus and selectors, with no "draggable" of its
# own) and fakes finger touches on it:
#   - dragging up scrolls it, and doesn't press the button under the finger
#   - a plain tap still presses a button
# Then, with a fake iOS keyboard that's been hidden, a tap on the text box's
# row brings it back, and a tap far below it doesn't.
# Writes the result to probe_result.txt.

init python:
    pressed = [ ]
    yadj = ui.adjustment()

screen probe_list():
    viewport id "vp":
        yadjustment yadj
        xpos 100
        ypos 100
        xysize (400, 300)
        mousewheel True

        vbox:
            for i in range(30):
                textbutton "Item [i]":
                    xysize (400, 50)
                    action Function(pressed.append, i)

screen probe_input():
    input:
        xpos 100
        ypos 300
        default "Monika"

label main_menu:
    return

label start:
    python:
        import os
        import pygame_sdl2 as pygame

        out = [ ]
        ok = True

        def physical(x, y):
            return renpy.display.draw.untranslate_point(x, y)

        def post(kind, x, y, **kw):
            pos = physical(x, y)
            if kind == "down":
                pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1, touch=False, which=0))
            elif kind == "up":
                pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=pos, button=1, touch=False, which=0))
            else:
                pygame.event.post(pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(0, 0), buttons=(1, 0, 0), touch=False, which=0))

        def settle():
            for _i in range(4):
                renpy.pause(0.05, hard=True)

        # --- Finger scrolling --------------------------------------------
        renpy.show_screen("probe_list")
        settle()

        def vp():
            return renpy.get_displayable("probe_list", "vp")

        out.append("list: draggable {}, can scroll {}".format(vp().draggable, yadj.range))

        seen = [ ]
        _real_event = renpy.display.viewport.Viewport.event

        def logged_event(self, ev, x, y, st):
            seen.append((pygame.event.event_name(ev.type), int(x), int(y)))
            return _real_event(self, ev, x, y, st)

        renpy.display.viewport.Viewport.event = logged_event

        # A finger's events arrive while the screen is up, and Ren'Py drops
        # motion events left over from before, so feed them in from a
        # callback that runs during the pause, one per tick.
        feed = [ ]

        def feeder():
            if feed:
                kind, x, y = feed.pop(0)
                post(kind, x, y)

        config.periodic_callbacks.append(feeder)

        def gesture(steps):
            feed.extend(steps)
            while feed:
                renpy.pause(0.1, hard=True)
            settle()

        swipe = [ ("move", 300, 225), ("down", 300, 225) ]
        swipe += [ ("move", 300, 225 - dy) for dy in range(10, 160, 10) ]
        swipe += [ ("up", 300, 65) ]
        gesture(swipe)
        renpy.display.viewport.Viewport.event = _real_event
        out.append("list got: {}".format([ e for e in seen if e[0] not in ("UserEvent", "TIMEEVENT") ][:30]))

        out.append("after dragging: scrolled to {} (want > 0), pressed {} (want [])".format(yadj.value, pressed))
        ok = ok and yadj.value > 0 and pressed == [ ]

        # A tap, wherever the list is now.
        del pressed[:]
        gesture([ ("move", 300, 225), ("down", 300, 225), ("up", 300, 225) ])
        out.append("after a tap: pressed {} (want one item)".format(pressed))
        ok = ok and len(pressed) == 1

        renpy.hide_screen("probe_list")

        # --- Keyboard coming back ----------------------------------------
        keyboard = { "shown": False, "starts": 0 }

        import sys

        def start_text_input():
            # Only count the touch fix asking (Ren'Py also asks on redraws).
            if "00iostouch" in sys._getframe(1).f_code.co_filename:
                keyboard["starts"] += 1

        pygame.key.has_screen_keyboard_support = lambda: True
        pygame.key.is_screen_keyboard_shown = lambda: keyboard["shown"]
        real_start = pygame.key.start_text_input
        pygame.key.start_text_input = start_text_input

        renpy.show_screen("probe_input")
        settle()
        rect = renpy.display.interface.old_text_rect
        out.append("text box at {}".format(rect))

        # Ren'Py itself may ask for the keyboard when it redraws; count only
        # what the taps do.
        keyboard["starts"] = 0
        post("move", 640, 700)
        post("down", 640, 700)
        post("up", 640, 700)
        settle()
        out.append("tap far below the box: keyboard asked for {} time(s) (want 0)".format(keyboard["starts"]))
        ok = ok and keyboard["starts"] == 0

        keyboard["starts"] = 0
        ty = rect[1] + rect[3] // 2 if rect else 310
        post("move", 640, ty)
        post("down", 640, ty)
        post("up", 640, ty)
        settle()
        out.append("tap on the box's row: keyboard asked for {} time(s) (want 1)".format(keyboard["starts"]))
        ok = ok and keyboard["starts"] == 1

        keyboard["starts"] = 0
        keyboard["shown"] = True
        post("move", 640, ty)
        post("down", 640, ty)
        post("up", 640, ty)
        settle()
        out.append("tap with the keyboard up: asked for {} time(s) (want 0)".format(keyboard["starts"]))
        ok = ok and keyboard["starts"] == 0

        pygame.key.start_text_input = real_start

        out.append("OK" if ok else "FAILED")

        with open(os.path.join(config.basedir, "probe_result.txt"), "w") as f:
            f.write("\n".join(out) + "\n")

        renpy.quit()

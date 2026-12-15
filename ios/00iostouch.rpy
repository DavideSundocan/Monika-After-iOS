# Touch fixes for iOS.
#
# 1. Finger scrolling. MAS's scrolling lists (long menus, the history, the
#    hairstyle/clothes selectors...) only scroll with their scrollbars or a
#    mouse wheel. Here every scrolling area can also be dragged with a finger.
#    Ren'Py takes the touch over once the finger moves, so the button you
#    started on isn't pressed; a tap that doesn't move still presses it.
#    Sliders keep working: a slider holds on to its own touch.
#
# 2. The keyboard coming back. Tapping away from a text box hides the iOS
#    keyboard, and Ren'Py only brings it back when the screen is redrawn,
#    which tapping the box doesn't do. Here a tap on the text box (its row)
#    brings the keyboard back.

python early:

    def _mas_ios_touch_setup():
        import os

        # MAS_IOS_TOUCH_TEST: lets the CI probe use this off iOS.
        if not (renpy.ios or os.environ.get("MAS_IOS_TOUCH_TEST")):
            return

        import pygame_sdl2 as pygame

        # --- 1. Finger scrolling ------------------------------------------

        Viewport = renpy.display.viewport.Viewport
        _orig_init = Viewport.__init__

        def __init__(self, *args, **kwargs):
            if not kwargs.get("draggable"):
                kwargs["draggable"] = True
            _orig_init(self, *args, **kwargs)

        Viewport.__init__ = __init__

        # How far (in the game's 1280x720 pixels) a finger moves before it's
        # a drag rather than a tap. Ren'Py's 10 is tiny on a phone screen.
        renpy.config.viewport_drag_radius = 20

        # --- 2. Bringing the keyboard back ---------------------------------

        # How far above/below the text box a tap still counts (game pixels).
        ROW_SLACK = 60

        state = { "hidden_at_press": False }

        def keyboard_hidden():
            iface = renpy.display.interface
            if iface is None or not iface.old_text_rect:
                return False
            if not pygame.key.has_screen_keyboard_support():
                return False
            return not pygame.key.is_screen_keyboard_shown()

        def watch(ev, x, y):
            if getattr(ev, "button", None) != 1:
                return
            if ev.type == pygame.MOUSEBUTTONDOWN:
                # Only a tap that starts with the keyboard already hidden:
                # the tap that hides it shouldn't bring it right back.
                state["hidden_at_press"] = keyboard_hidden()
            elif ev.type == pygame.MOUSEBUTTONUP:
                if state["hidden_at_press"] and keyboard_hidden():
                    _rx, ry, _rw, rh = renpy.display.interface.old_text_rect
                    if ry - ROW_SLACK <= y <= ry + rh + ROW_SLACK:
                        pygame.key.start_text_input()
                state["hidden_at_press"] = False

        # Ren'Py hands every input event (in game coordinates) through its
        # emulator hook, which it sets up when the display starts.
        emulator = renpy.display.emulator
        _orig_init_emulator = emulator.init_emulator

        def init_emulator():
            _orig_init_emulator()
            inner = emulator.emulator

            def watching_emulator(ev, x, y):
                try:
                    watch(ev, x, y)
                except Exception:
                    pass
                return inner(ev, x, y)

            emulator.emulator = watching_emulator

        emulator.init_emulator = init_emulator

    _mas_ios_touch_setup()

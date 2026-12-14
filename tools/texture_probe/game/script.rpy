# A tiny Ren'Py game for CI: checks that textures which are no longer used
# get freed (GPU memory released). Writes the result to probe_result.txt.

label main_menu:
    return

label start:
    python:
        import gc, os
        import pygame_sdl2 as pygame

        out = [ ]
        draw = renpy.display.draw
        out.append("renderer: {}".format(type(draw).__name__))

        import renpy.gl2.gl2texture as gt
        out.append("Texture has __del__: {}".format(hasattr(gt.Texture, "__del__")))
        out.append("GLTexture has __del__: {}".format(hasattr(gt.GLTexture, "__del__")))

        before = renpy.get_texture_size()

        for i in range(50):
            surf = pygame.Surface((256, 256), pygame.SRCALPHA)
            surf.fill((255, 0, 0, 255))
            tex = draw.load_texture(surf)
            tex.load()
            del tex

        gc.collect()
        after_del = renpy.get_texture_size()

        # A couple of frames, so Ren'Py runs its per-frame texture cleanup.
        renpy.pause(0.2, hard=True)
        renpy.pause(0.2, hard=True)
        after_frames = renpy.get_texture_size()

        out.append("before: {}".format(before))
        out.append("after creating and dropping 50 textures: {}".format(after_del))
        out.append("after two frames: {}".format(after_frames))
        out.append("LEAK" if after_frames[1] >= before[1] + 50 else "FREED")

        with open(os.path.join(config.basedir, "probe_result.txt"), "w") as f:
            f.write("\n".join(out) + "\n")

        renpy.quit()

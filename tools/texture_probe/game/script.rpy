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

        import sys
        calls = [0]
        if hasattr(gt.Texture, "__del__"):
            _orig_del = gt.Texture.__del__
            def _counting_del(self):
                calls[0] += 1
                _orig_del(self)
            gt.Texture.__del__ = _counting_del

        s0 = pygame.Surface((64, 64), pygame.SRCALPHA)
        t0 = draw.load_texture(s0)
        out.append("load_texture returns: {}".format(type(t0).__name__))
        t0.load()
        out.append("refcount after load: {}".format(sys.getrefcount(t0)))
        out.append("referrers: {}".format([type(r).__name__ for r in gc.get_referrers(t0)]))
        out.append("loaded: {} number: {}".format(t0.loaded, t0.number))
        del t0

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
        out.append("__del__ calls: {}".format(calls[0]))
        out.append("fix error: {}".format(getattr(gt, "_mas_texture_fix_error", None)))
        out.append("fix stats: {}".format(getattr(gt, "_mas_texture_fix_stats", None)))
        refs = gc.get_referents(draw.texture_loader)
        out.append("loader referents: {}".format([
            (type(r).__name__, len(r) if hasattr(r, "__len__") else r) for r in refs
        ]))
        out.append("LEAK" if after_frames[1] >= before[1] + 50 else "FREED")

        with open(os.path.join(config.basedir, "probe_result.txt"), "w") as f:
            f.write("\n".join(out) + "\n")

        renpy.quit()

# 00texturefix.rpy
#
# Fixes GPU memory never being released in Ren'Py 7.8 (the Python 2 line).
#
# Ren'Py frees a texture's GPU memory from GLTexture.__del__. In 7.8's
# compiled engine that method doesn't exist under Python 2 (Cython turns
# __del__ into a Python 3-only hook), so every image ever drawn stays in
# GPU memory. MAS redraws Monika from many full-size layers, which used up
# an iPhone's memory in about a minute. CI checks this with
# tools/texture_probe.
#
# The fix puts back the original behaviour: when a texture object goes away,
# queue its OpenGL texture number on the loader's free list, which Ren'Py
# already empties (glDeleteTextures) once per frame.

python early:

    def _mas_texture_fix():
        import gc
        import renpy.gl2.gl2texture as gt

        # In Ren'Py game code `list` is Ren'Py's rollback-aware list; the
        # loader's free list is a plain Python list.
        import __builtin__
        plain_list = __builtin__.list

        if hasattr(gt.Texture, "__del__"):
            return

        _stats = { "not_loaded" : 0, "no_loader" : 0, "no_list" : 0, "freed" : 0 }
        gt._mas_texture_fix_stats = _stats

        def __del__(self):
            try:
                if not self.loaded:
                    _stats["not_loaded"] += 1
                    return

                draw = renpy.display.draw
                loader = getattr(draw, "texture_loader", None)
                if loader is None:
                    _stats["no_loader"] += 1
                    return

                # The loader's free list is private; it's the only list the
                # loader holds.
                for r in gc.get_referents(loader):
                    if type(r) is plain_list:
                        r.append(self.number)
                        _stats["freed"] += 1
                        break
                else:
                    _stats["no_list"] += 1
            except Exception as e:
                gt._mas_texture_fix_error = repr(e)

        gt.Texture.__del__ = __del__

    try:
        _mas_texture_fix()
    except Exception:
        pass

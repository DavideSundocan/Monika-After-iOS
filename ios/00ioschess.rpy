# Chess on iOS.
#
# PC MAS runs Stockfish as a separate program (subprocess.Popen) and talks to
# it through its stdin/stdout. iOS doesn't let apps start programs, so the
# iOS build compiles Stockfish into the app (ios/stockfish/) and this file
# hands MAS an object that looks like that process: .stdin to write UCI
# commands to, .stdout to read the engine's replies from.
#
# The engine only runs during a game. It is started when the chess board is
# set up and shut down (threads stopped, memory freed) when the board closes.

init -1500 python in mas_ios_chess:
    import os

    # Where to find the engine. None means "inside the app"; the CI probe
    # points this at a library built for Linux.
    library_path = None

    _lib = None
    _current = None

    def _load():
        """
        Finds the engine's entry point. Returns None if this build has no
        engine, in which case chess is not offered.
        """
        global _lib
        if _lib is None:
            _lib = False
            try:
                import ctypes
                lib = ctypes.CDLL(library_path)
                lib.mas_sf_open.argtypes = [ctypes.POINTER(ctypes.c_int)] * 2
                lib.mas_sf_open.restype = ctypes.c_int
                lib.mas_sf_running.restype = ctypes.c_int
                _lib = lib
            except Exception:
                pass
        return _lib or None

    def available():
        """
        True if the engine is built into this app.
        """
        return _load() is not None

    def running():
        """
        True while an engine session is running.
        """
        lib = _load()
        return bool(lib and lib.mas_sf_running())


    class EngineProcess(object):
        """
        Stands in for the subprocess.Popen object MAS expects.
        Closing .stdin (as MAS does when it's done) ends the session.
        """
        def __init__(self, to_engine, from_engine):
            self.stdin = os.fdopen(to_engine, "w", 0)
            self.stdout = os.fdopen(from_engine, "r")

        def close(self):
            try:
                if not self.stdin.closed:
                    self.stdin.close()
            except Exception:
                pass

        def wait(self):
            return 0

        def poll(self):
            return None if self.stdin and not self.stdin.closed else 0

        # The chess board can end up in Ren'Py's rollback data; an engine
        # can't be saved, so it is stored as an already-closed one.
        def __getstate__(self):
            return { }

        def __setstate__(self, state):
            self.stdin = None
            self.stdout = None

        def __del__(self):
            self.close()


    def open_engine():
        """
        Starts an engine session for a new game. Any earlier session that is
        still open is closed first. Raises OSError if it can't start.
        """
        global _current
        close_engine()

        lib = _load()
        if lib is None:
            raise OSError("Stockfish is not built into this app")

        import ctypes
        to_engine = ctypes.c_int(-1)
        from_engine = ctypes.c_int(-1)
        if lib.mas_sf_open(ctypes.byref(to_engine), ctypes.byref(from_engine)) != 0:
            raise OSError("Stockfish could not be started")

        _current = EngineProcess(to_engine.value, from_engine.value)
        return _current

    def close_engine():
        """
        Ends the current engine session, if any.
        """
        global _current
        if _current is not None:
            _current.close()
            _current = None


# Shut the engine down as soon as the chess board is closed, instead of
# whenever Python gets round to deleting the board.
init 5 python:
    if renpy.ios and "MASChessDisplayable" in globals():
        def _mas_ios_chess_hide(self, _orig=MASChessDisplayable.hide):
            try:
                _orig(self)
            finally:
                if isinstance(getattr(self, "stockfish", None), mas_ios_chess.EngineProcess):
                    mas_ios_chess.close_engine()

        MASChessDisplayable.hide = _mas_ios_chess_hide

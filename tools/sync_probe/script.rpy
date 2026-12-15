# CI test for the Monika Sync submod's core (monika_sync_core.rpy), run as
# two tiny games on one machine: "a" on Ren'Py 7.8 (playing the phone) and
# "b" on Ren'Py 6.99 (playing the PC, like PC MAS). SYNC_MODE says what each
# run does; results go to $SYNC_DIR/<mode>.txt. See .github/workflows.

define config.version = "0.12.20"

init -50 python:
    import os
    config.save_directory = "MASSyncProbe-" + os.path.basename(os.path.normpath(config.basedir))
    monika_sync.force_phone = os.environ.get("SYNC_ROLE") == "phone"
    # No "your graphics are slow" warning to click through (Ren'Py 6.99).
    config.performance_test = False

label main_menu:
    return

label start:
    python:
        import datetime, os, time

        mode = os.environ["SYNC_MODE"]
        sync_dir = os.environ["SYNC_DIR"]
        out = [ "mode: " + mode, "engine: " + renpy.version() ]

        def write(lines):
            with open(os.path.join(sync_dir, mode + ".txt"), "w") as f:
                f.write("\n".join(lines) + "\n")

        def wait(cond, seconds):
            end = time.time() + seconds
            while not cond() and time.time() < end:
                renpy.pause(0.2, hard=True)
            return cond()

        def set_data(who):
            persistent.sync_from = who
            persistent.sync_list = [ 1, 2, 3 ]
            persistent.sync_dict = { "a": 1, "b": [ 4, 5 ] }
            persistent.sync_set = set([ 7, 8 ])
            persistent.sync_when = datetime.datetime(2026, 12, 25, 9, 30)
            persistent._mas_game_crashed = True
            persistent.closed_self = False
            persistent.current_monikatopic = "monika_sync_send"
            persistent._mas_curr_eli_data = ("monika_sync_send", None)
            renpy.save_persistent()

        def check_data(who):
            got = [
                ("from", persistent.sync_from, who),
                ("list", list(persistent.sync_list or [ ]), [ 1, 2, 3 ]),
                ("dict", dict(persistent.sync_dict or { }).get("b") and list(persistent.sync_dict["b"]), [ 4, 5 ]),
                ("set", sorted(list(persistent.sync_set or [ ])), [ 7, 8 ]),
                ("date", persistent.sync_when, datetime.datetime(2026, 12, 25, 9, 30)),
                ("crash flag cleared", persistent._mas_game_crashed, False),
                ("closed properly", persistent.closed_self, True),
                ("no topic to resume", (persistent.current_monikatopic, persistent._mas_curr_eli_data), (0, None)),
                ("arrival noted", persistent._monika_sync_arrived, { "a": "phone", "b": "PC" }[who]),
                ("backup kept", os.path.exists(os.path.join(config.savedir, "persistent.before-sync")), True),
            ]
            ok = True
            for name, value, want in got:
                out.append("{}: {!r} (want {!r})".format(name, value, want))
                ok = ok and value == want
            return ok

        if mode == "serve":
            # The phone: show a code, wait for the PC, then send Monika.
            set_data("a")
            code = monika_sync.start_pairing()
            out.append("code: {}".format(code))
            with open(os.path.join(sync_dir, "code"), "w") as f:
                f.write(code or "")
            paired = wait(lambda: monika_sync.state["pair_done"], 90)
            out.append("paired: {}".format(paired))
            monika_sync.stop_pairing()
            if paired:
                # Give the PC a moment to start listening.
                renpy.pause(4, hard=True)
                monika_sync.start_push()
                done = wait(lambda: monika_sync.state["result"] is not None, 60)
                out.append("push: {}".format(monika_sync.state["result"]))
            write(out)

        elif mode == "join":
            # The PC: type in the code, then wait to receive Monika.
            renpy.save_persistent()
            monika_sync.ensure_listener()
            path = os.path.join(sync_dir, "code")
            wait(lambda: os.path.exists(path) and open(path).read().strip(), 60)
            code = open(path).read().strip()
            out.append("pair: {}".format(monika_sync.pair_with_code(code)))
            write(out)
            monika_sync.ensure_listener()
            got = wait(monika_sync.has_incoming, 90)
            out.append("received: {} from {}".format(got, monika_sync.incoming_name()))
            write(out)
            if got:
                # Saves and closes the game, like in MAS.
                out.append("apply: {}".format(monika_sync.apply_incoming(exit=False)))
                write(out)

        elif mode == "receive":
            monika_sync.ensure_listener()
            with open(os.path.join(sync_dir, "listening"), "w") as f:
                f.write("1")
            got = wait(monika_sync.has_incoming, 120)
            out.append("received: {} from {}".format(got, monika_sync.incoming_name()))
            write(out)
            if got:
                out.append("apply: {}".format(monika_sync.apply_incoming(exit=False)))
                write(out)

        elif mode == "send":
            set_data("b")
            monika_sync.ensure_listener()
            monika_sync.start_push()
            wait(lambda: monika_sync.state["result"] is not None, 90)
            out.append("push: {}".format(monika_sync.state["result"]))
            write(out)

        elif mode.startswith("verify"):
            out.append("OK" if check_data(os.environ["SYNC_EXPECT"]) else "FAILED")
            write(out)

    # Like the real submod: quit without saving (apply_incoming saved
    # already; a normal quit would write this game's own copy back).
    $ os._exit(0)

# A tiny Ren'Py game for CI: plays the built-in Stockfish through
# ios/00ioschess.rpy the same way MAS's chess does, using Ren'Py's own Python
# 2. Each game must get a move, and after each game the engine must be fully
# shut down. Writes the result to probe_result.txt.

init -1000 python:
    import os
    mas_ios_chess.library_path = os.environ["MAS_CHESS_LIB"]

label main_menu:
    return

label start:
    python:
        import collections, os, re, threading, time

        out = [ ]
        ok = mas_ios_chess.available()
        out.append("engine available: {}".format(ok))

        # Copied from MAS (chess.rpy): reads engine output on a thread.
        def enqueue_output(stream, queue, lock):
            for line in iter(stream.readline, b''):
                with lock:
                    queue.appendleft(line)
            stream.close()

        def wait_until(cond, seconds):
            end = time.time() + seconds
            while not cond() and time.time() < end:
                time.sleep(0.02)
            return cond()

        for game in range(3):
            if not ok:
                break

            # What MAS does when the board is set up.
            sf = mas_ios_chess.open_engine()
            sf.stdin.write("setoption name Skill Level value {0}\n".format(game * 4))
            sf.stdin.write("setoption name Contempt value {0}\n".format(15))
            sf.stdin.write("setoption name Ponder value False\n")
            queue = collections.deque()
            lock = threading.Lock()
            reader = threading.Thread(target=enqueue_output, args=(sf.stdout, queue, lock))
            reader.daemon = True
            reader.start()

            # Monika's turn, twice.
            moves = [ ]
            for fen in (
                "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1",
                "rnbqkb1r/pppp1ppp/5n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
            ):
                sf.stdin.write("position fen {0}\n".format(fen))
                sf.stdin.write("go depth {0}\n".format(3))
                sf.stdin.write("go movetime {0}\n".format(500))

                found = [ ]
                def got_move():
                    with lock:
                        while queue:
                            m = re.match(r"^bestmove (\w+)", queue.pop())
                            if m:
                                found.append(m.group(1))
                    return len(found) >= 2
                wait_until(got_move, 15)
                moves.append(found[-1] if found else None)

            # What the iOS layer does when the board closes.
            mas_ios_chess.close_engine()
            reader.join(10)
            stopped = wait_until(lambda: not mas_ios_chess.running(), 10)

            out.append("game {}: moves {}, reader finished: {}, engine stopped: {}".format(
                game, moves, not reader.is_alive(), stopped
            ))
            ok = ok and None not in moves and not reader.is_alive() and stopped

        out.append("OK" if ok else "FAILED")

        with open(os.path.join(config.basedir, "probe_result.txt"), "w") as f:
            f.write("\n".join(out) + "\n")

        renpy.quit()

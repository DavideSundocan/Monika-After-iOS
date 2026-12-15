# Monika Sync: the part that does the work (no MAS code here, so it can be
# tested on its own).
#
# Two devices on the same Wi-Fi pair once with a code, then either can send
# its Monika (the `persistent` file) to the other. Everything goes directly
# between the two devices over the local network; nothing goes through the
# internet.
#
#   Pairing: the phone/tablet listens and shows a code. The code holds the
#   phone's local IP address and a one-time secret. The PC connects to that
#   address, both prove they know the secret, and the phone hands over a
#   random key that both devices keep (in monika_sync.json in their save
#   folders, not in Monika's save, so syncing never overwrites it).
#
#   Sending: while paired, each game listens in the background. The sender
#   connects (to the last known address, or by looking through the local
#   network if that changed), both prove they have the key, and the sender's
#   persistent is sent encrypted with it. The receiver checks it, then Monika
#   tells the player and the game saves it and closes (it has to: a running
#   game would write its own Monika back over the new one).
#
# Works on Ren'Py 6.99 (PC MAS) and 7.8 (Monika After iOS), Python 2.

init -100 python in monika_sync:
    import binascii
    import errno
    import hashlib
    import json
    import os
    import random
    import shutil
    import socket
    import struct
    import sys
    import threading
    import time
    import zlib

    import store

    VERSION = 1
    PORTS = (47219, 47220, 47221)
    # Crockford base32: no I, L, O, U, so codes are easy to read and type.
    ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
    MAX_SAVE = 64 * 1024 * 1024

    _sysrand = random.SystemRandom()

    # Shared between the game and the background threads.
    state = {
        "listener": None,
        "pair_secret": None,     # set while the phone shows a code
        "pair_done": False,
        "incoming": None,        # a received Monika, waiting to be applied
        "announced": False,
        "result": None,          # outcome of pairing / sending, for the UI
    }
    _lock = threading.Lock()

    # For the CI probe: pretend to be a phone or a PC.
    force_phone = None


    # --- This device --------------------------------------------------------

    def is_phone():
        if force_phone is not None:
            return force_phone
        return bool(renpy.ios or renpy.android)

    def device_name():
        """
        What Monika calls this device: "iPhone"/"iPad" on iOS, "PC" or "Mac".
        """
        if renpy.ios:
            name = getattr(store, "mas_device_name", None)
            if name in ("iPhone", "iPad"):
                return name
            return "iPhone"
        if force_phone or renpy.android:
            return "phone"
        if renpy.macintosh:
            return "Mac"
        return "PC"


    # --- Pairing info (kept outside Monika's save) --------------------------

    def _pair_path():
        return os.path.join(renpy.config.savedir, "monika_sync.json")

    def load_pair():
        try:
            with open(_pair_path(), "rb") as f:
                d = json.load(f)
            if d.get("key") and d.get("peer_id") and d.get("my_id"):
                return d
        except Exception:
            pass
        return None

    def save_pair(d):
        path = _pair_path()
        tmp = path + ".tmp"
        with open(tmp, "wb") as f:
            json.dump(d, f)
        if os.path.exists(path):
            os.remove(path)
        os.rename(tmp, path)

    def forget_pair():
        try:
            os.remove(_pair_path())
        except Exception:
            pass

    def peer_name():
        p = load_pair()
        return (p or {}).get("peer_name") or ("PC" if is_phone() else "phone")


    # --- Local network ------------------------------------------------------

    def _is_private(ip):
        try:
            a, b = [ int(x) for x in ip.split(".")[:2] ]
        except Exception:
            return False
        return a == 10 or (a == 172 and 16 <= b <= 31) or (a == 192 and b == 168)

    def local_ip():
        """
        This device's address on the Wi-Fi, or None if it isn't on one.
        """
        for target in ("8.8.8.8", "192.168.0.1", "10.0.0.1", "172.16.0.1"):
            s = None
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.connect((target, 9))
                ip = s.getsockname()[0]
                if _is_private(ip):
                    return ip
            except Exception:
                pass
            finally:
                if s is not None:
                    s.close()
        try:
            for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
                if _is_private(ip):
                    return ip
        except Exception:
            pass
        return None

    def poke_local_network():
        """
        Sends one tiny packet to the router. On iOS this makes the system ask
        for local network access now, rather than in the middle of pairing.
        """
        ip = local_ip()
        if not ip:
            return
        s = None
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.sendto(b"\0", (".".join(ip.split(".")[:3] + ["1"]), 9))
        except Exception:
            pass
        finally:
            if s is not None:
                s.close()


    # --- Codes --------------------------------------------------------------

    def make_code(ip, secret):
        """
        12 characters: the IP address (32 bits) and a secret (28 bits).
        """
        a, b, c, d = [ int(x) for x in ip.split(".") ]
        n = (((a << 24) | (b << 16) | (c << 8) | d) << 28) | secret
        chars = [ ]
        for _i in range(12):
            chars.append(ALPHABET[n & 31])
            n >>= 5
        s = "".join(reversed(chars))
        return s[0:4] + "-" + s[4:8] + "-" + s[8:12]

    def parse_code(text):
        """
        Returns (ip, secret), or None if `text` isn't a valid code. Accepts
        lowercase, spaces, and O/I/L typed instead of 0/1.
        """
        t = (text or "").upper()
        for a, b in (("O", "0"), ("I", "1"), ("L", "1"), ("U", "V")):
            t = t.replace(a, b)
        t = "".join(ch for ch in t if ch in ALPHABET)
        if len(t) != 12:
            return None
        n = 0
        for ch in t:
            n = (n << 5) | ALPHABET.index(ch)
        secret = n & ((1 << 28) - 1)
        v = n >> 28
        ip = "{}.{}.{}.{}".format((v >> 24) & 255, (v >> 16) & 255, (v >> 8) & 255, v & 255)
        if not _is_private(ip):
            return None
        return ip, secret


    # --- Crypto helpers -----------------------------------------------------

    def _b(x):
        if isinstance(x, unicode):
            return x.encode("utf-8")
        return str(x)

    def _nonce():
        return binascii.hexlify(os.urandom(16))

    # The Ren'Py that PC MAS runs on (6.99) doesn't ship Python's hmac
    # module, so this is HMAC-SHA256 written out (RFC 2104).
    _IPAD = b"".join(chr(c ^ 0x36) for c in range(256))
    _OPAD = b"".join(chr(c ^ 0x5c) for c in range(256))

    def _hmac(key, msg):
        if len(key) > 64:
            key = hashlib.sha256(key).digest()
        key = key + b"\0" * (64 - len(key))
        inner = hashlib.sha256(key.translate(_IPAD) + msg).digest()
        return hashlib.sha256(key.translate(_OPAD) + inner).hexdigest()

    def _proof(key, *parts):
        return _hmac(_b(key), b"|".join(_b(p) for p in parts))

    def _same(a, b):
        a, b = _b(a), _b(b)
        if len(a) != len(b):
            return False
        r = 0
        for x, y in zip(a, b):
            r |= ord(x) ^ ord(y)
        return r == 0

    def _xor(key, nonce, data):
        """
        Encrypts/decrypts `data` with a SHA-256 keystream (key + nonce).
        """
        n = len(data)
        if n == 0:
            return b""
        key, nonce = _b(key), _b(nonce)
        blocks = (n + 31) // 32
        ks = b"".join(
            hashlib.sha256(key + nonce + struct.pack(">I", i)).digest()
            for i in xrange(blocks)
        )[:n]
        x = int(binascii.hexlify(data), 16) ^ int(binascii.hexlify(ks), 16)
        return binascii.unhexlify(("%x" % x).rjust(n * 2, "0"))


    # --- Messages -----------------------------------------------------------

    def _recv_exact(sock, n):
        parts = [ ]
        while n > 0:
            chunk = sock.recv(min(n, 65536))
            if not chunk:
                raise IOError("connection closed")
            parts.append(chunk)
            n -= len(chunk)
        return b"".join(parts)

    def _send(sock, payload):
        sock.sendall(struct.pack(">I", len(payload)) + payload)

    def _recv(sock, limit):
        n = struct.unpack(">I", _recv_exact(sock, 4))[0]
        if n > limit:
            raise IOError("message too large")
        return _recv_exact(sock, n)

    def _send_json(sock, d):
        _send(sock, _b(json.dumps(d)))

    def _recv_json(sock):
        return json.loads(_recv(sock, 65536))


    # --- Background listener ------------------------------------------------

    def ensure_listener():
        """
        Starts the background listener if this device is paired or pairing.
        Safe to call often; restarts it if it stopped (iOS can close a
        suspended app's sockets).
        """
        if not (state["pair_secret"] or load_pair()):
            return
        t = state["listener"]
        if t is not None and t.is_alive():
            return
        t = threading.Thread(target=_listen_loop)
        t.daemon = True
        state["listener"] = t
        t.start()

    def _listen_loop():
        srv = None
        while state["pair_secret"] or load_pair():
            if srv is None:
                for port in PORTS:
                    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    try:
                        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                        s.bind(("0.0.0.0", port))
                        s.listen(4)
                        s.settimeout(1.0)
                        srv = s
                        break
                    except Exception:
                        s.close()
                if srv is None:
                    time.sleep(5)
                    continue
            try:
                conn, addr = srv.accept()
            except socket.timeout:
                continue
            except Exception:
                try:
                    srv.close()
                except Exception:
                    pass
                srv = None
                time.sleep(1)
                continue
            try:
                conn.settimeout(30)
                _handle(conn, addr)
            except Exception:
                pass
            finally:
                try:
                    conn.close()
                except Exception:
                    pass
        if srv is not None:
            srv.close()

    def _handle(conn, addr):
        msg = _recv_json(conn)
        t = msg.get("t")
        if t == "pair":
            _handle_pair(conn, addr, msg)
        elif t == "hello":
            _handle_push(conn, addr, msg)

    def _handle_pair(conn, addr, msg):
        secret = state["pair_secret"]
        if secret is None:
            _send_json(conn, { "ok": False, "why": "not_pairing" })
            return
        nc = msg.get("nonce", "")
        if not _same(msg.get("proof", ""), _proof(secret, "pair", nc)):
            _send_json(conn, { "ok": False, "why": "wrong_code" })
            return

        ns = _nonce()
        key = binascii.hexlify(os.urandom(32))
        my_id = binascii.hexlify(os.urandom(8))
        _send_json(conn, {
            "ok": True,
            "nonce": ns,
            "id": my_id,
            "name": device_name(),
            "key": binascii.hexlify(_xor(str(secret), "key" + nc + ns, key)),
            "proof": _proof(secret, "paired", nc, ns),
        })
        save_pair({
            "my_id": my_id,
            "peer_id": msg.get("id"),
            "peer_name": msg.get("name") or "PC",
            "peer_ip": addr[0],
            "key": key,
        })
        state["pair_secret"] = None
        state["pair_done"] = True

    def _handle_push(conn, addr, msg):
        pair = load_pair()
        if pair is None or msg.get("id") != pair["peer_id"]:
            _send_json(conn, { "ok": False, "why": "unknown" })
            return
        key = pair["key"]
        n1 = msg.get("nonce", "")
        n2 = _nonce()
        _send_json(conn, {
            "ok": True,
            "nonce": n2,
            "proof": _proof(key, "r", n1, n2),
            "version": renpy.config.version,
        })

        push = _recv_json(conn)
        if push.get("t") != "push":
            return
        if not _same(push.get("proof", ""), _proof(key, "s", n1, n2)):
            _send_json(conn, { "ok": False, "why": "rejected" })
            return
        if is_newer(push.get("version"), renpy.config.version):
            _send_json(conn, { "ok": False, "why": "older_here" })
            return
        with _lock:
            busy = state["incoming"] is not None
        if busy:
            _send_json(conn, { "ok": False, "why": "busy" })
            return
        _send_json(conn, { "ok": True })

        data = _xor(key, "data" + n1 + n2, _recv(conn, MAX_SAVE))
        if not _same(hashlib.sha256(data).hexdigest(), push.get("sha", "")):
            _send_json(conn, { "ok": False, "why": "damaged" })
            return
        try:
            zlib.decompressobj().decompress(data[:4096])
        except Exception:
            _send_json(conn, { "ok": False, "why": "damaged" })
            return

        pair["peer_ip"] = addr[0]
        pair["peer_name"] = push.get("name") or pair.get("peer_name")
        save_pair(pair)
        with _lock:
            state["incoming"] = {
                "data": data,
                "name": pair["peer_name"],
                "version": push.get("version"),
            }
        _send_json(conn, { "ok": True })


    # --- Versions -----------------------------------------------------------

    def _ver(v):
        rv = [ ]
        for part in _b(v or "0").split("."):
            digits = "".join(ch for ch in part if ch.isdigit())
            rv.append(int(digits or 0))
        return rv

    def is_newer(a, b):
        """
        True if MAS version `a` is newer than `b`.
        """
        return _ver(a) > _ver(b)


    # --- Pairing (the phone's side) ------------------------------------------

    def start_pairing():
        """
        Starts listening for the PC and returns the code to show, or None if
        this device isn't on a Wi-Fi network.
        """
        ip = local_ip()
        if ip is None:
            return None
        secret = _sysrand.randrange(1, 1 << 28)
        state["pair_done"] = False
        state["pair_secret"] = secret
        ensure_listener()
        return make_code(ip, secret)

    def stop_pairing():
        state["pair_secret"] = None

    def pairing_return():
        """
        For the code screen's timer: "paired" once the PC has connected.
        """
        if state["pair_done"]:
            state["pair_done"] = False
            return "paired"
        return None


    # --- Background jobs (pairing from the PC, sending) ----------------------

    def _run(job, *args):
        state["result"] = None

        def target():
            try:
                rv = job(*args)
            except Exception as e:
                rv = "error"
            state["result"] = rv or "error"

        t = threading.Thread(target=target)
        t.daemon = True
        t.start()

    def result_return():
        """
        For the waiting screen's timer: the job's result once it's done.
        """
        rv = state["result"]
        if rv is not None:
            state["result"] = None
        return rv

    def _connect(ip, port, timeout=3.0):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(timeout)
        try:
            s.connect((ip, port))
        except Exception:
            s.close()
            return None
        s.settimeout(30)
        return s

    def pair_with_code(code):
        """
        Background job (PC): connects to the phone that shows `code`.
        Returns "ok", "bad_code", "not_found", "wrong_code" or "not_pairing".
        """
        parsed = parse_code(code)
        if parsed is None:
            return "bad_code"
        ip, secret = parsed
        my_id = binascii.hexlify(os.urandom(8))
        why = "not_found"
        for port in PORTS:
            s = _connect(ip, port)
            if s is None:
                continue
            try:
                nc = _nonce()
                _send_json(s, {
                    "t": "pair", "v": VERSION, "nonce": nc,
                    "proof": _proof(secret, "pair", nc),
                    "id": my_id, "name": device_name(),
                })
                r = _recv_json(s)
                if not r.get("ok"):
                    why = r.get("why") or "error"
                    continue
                ns = r.get("nonce", "")
                if not _same(r.get("proof", ""), _proof(secret, "paired", nc, ns)):
                    why = "wrong_code"
                    continue
                key = _xor(str(secret), "key" + nc + ns, binascii.unhexlify(r["key"]))
                save_pair({
                    "my_id": my_id,
                    "peer_id": r.get("id"),
                    "peer_name": r.get("name") or "phone",
                    "peer_ip": ip,
                    "key": key,
                })
                return "ok"
            except Exception:
                why = "error"
            finally:
                s.close()
        return why

    def start_pair_with_code(code):
        _run(pair_with_code, code)

    def _scan(port):
        """
        Addresses on this device's /24 network with `port` open.
        """
        ip = local_ip()
        if ip is None:
            return [ ]
        base = ".".join(ip.split(".")[:3]) + "."
        hosts = [ base + str(i) for i in range(1, 255) if base + str(i) != ip ]
        found = [ ]

        def worker(chunk):
            for h in chunk:
                s = _connect(h, port, timeout=0.4)
                if s is not None:
                    s.close()
                    found.append(h)

        threads = [ ]
        for i in range(32):
            t = threading.Thread(target=worker, args=(hosts[i::32],))
            t.daemon = True
            t.start()
            threads.append(t)
        for t in threads:
            t.join()
        return found

    def _push_to(ip, port, pair, data):
        """
        Tries to send to one address. Returns a result, or None if that
        address isn't the paired device.
        """
        s = _connect(ip, port, timeout=1.5)
        if s is None:
            return None
        try:
            key = pair["key"]
            n1 = _nonce()
            _send_json(s, { "t": "hello", "v": VERSION, "id": pair["my_id"], "nonce": n1 })
            r = _recv_json(s)
            if not r.get("ok"):
                return None
            n2 = r.get("nonce", "")
            if not _same(r.get("proof", ""), _proof(key, "r", n1, n2)):
                return None
            if is_newer(renpy.config.version, r.get("version")):
                _send_json(s, { "t": "abort" })
                return "older_there"
            _send_json(s, {
                "t": "push",
                "proof": _proof(key, "s", n1, n2),
                "sha": hashlib.sha256(data).hexdigest(),
                "version": renpy.config.version,
                "name": device_name(),
            })
            r = _recv_json(s)
            if not r.get("ok"):
                return r.get("why") or "error"
            _send(s, _xor(key, "data" + n1 + n2, data))
            r = _recv_json(s)
            if not r.get("ok"):
                return r.get("why") or "error"
            pair["peer_ip"] = ip
            save_pair(pair)
            return "ok"
        except Exception:
            return "error"
        finally:
            s.close()

    def push(data):
        """
        Background job: sends `data` (a persistent) to the paired device.
        """
        pair = load_pair()
        if pair is None:
            return "not_paired"
        # A couple of tries, in case the other device is still starting up
        # or its Wi-Fi was asleep.
        for attempt in range(3):
            if attempt:
                time.sleep(3)
            rv = _push_once(pair, data)
            if rv != "not_found":
                return rv
        return "not_found"

    def _push_once(pair, data):
        tried = set()
        ip = pair.get("peer_ip")
        if ip:
            for port in PORTS:
                tried.add((ip, port))
                rv = _push_to(ip, port, pair, data)
                if rv is not None:
                    return rv
        # Its address changed: look for it on the network.
        for port in PORTS:
            for ip in _scan(port):
                if (ip, port) in tried:
                    continue
                rv = _push_to(ip, port, pair, data)
                if rv is not None:
                    return rv
        return "not_found"

    def start_push():
        """
        Sends this device's Monika to the paired device, in the background.
        Call from the game (not a thread): it takes a snapshot of her first.
        """
        data = zlib.compress(renpy.persistent.dumps(renpy.game.persistent), 3)
        _run(push, data)


    # --- Receiving ------------------------------------------------------------

    def has_incoming():
        with _lock:
            return state["incoming"] is not None

    def incoming_name():
        with _lock:
            inc = state["incoming"]
        return (inc or {}).get("name") or peer_name()

    def drop_incoming():
        with _lock:
            state["incoming"] = None
        state["announced"] = False

    def _old_engine():
        try:
            import renpy.revertable
            return False
        except ImportError:
            return True

    def _loads(s):
        """
        Loads a persistent pickle from either engine. Ren'Py 7.8 keeps its
        save classes in renpy.revertable; 6.99 has the same ones in
        renpy.python, so the older engine translates the name.
        """
        if not _old_engine():
            return renpy.persistent.loads(s)

        import cPickle
        import cStringIO

        def find(module, name):
            if module == "renpy.revertable":
                module = "renpy.python"
            __import__(module)
            return getattr(sys.modules[module], name)

        u = cPickle.Unpickler(cStringIO.StringIO(s))
        u.find_global = find
        return u.load()

    def decode(data):
        """
        Turns received persistent data into a Persistent object.
        """
        s = zlib.decompressobj().decompress(data)
        obj = _loads(s)
        if not isinstance(obj, renpy.persistent.Persistent):
            raise ValueError("not a persistent")
        return obj

    def _save_dirs():
        dirs = [ ]
        try:
            for loc in renpy.loadsave.location.locations:
                d = getattr(loc, "directory", None)
                if d and d not in dirs:
                    dirs.append(d)
        except Exception:
            pass
        if renpy.config.savedir not in dirs:
            dirs.append(renpy.config.savedir)
        return dirs

    def apply_incoming(exit=True):
        """
        Replaces Monika on this device with the received one: backs up the
        current persistent (persistent.before-sync in each save folder),
        saves the new one through the engine (so it's in this engine's own
        format, in every save folder), then closes the game without saving
        anything else. Returns an error if it couldn't, and changes nothing.
        """
        with _lock:
            inc = state["incoming"]
        if inc is None:
            return "nothing"
        try:
            new = decode(inc["data"])
        except Exception:
            drop_incoming()
            return "unreadable"

        # The sender was running (and in the middle of the sync topic) when
        # it sent. Make it look like she closed properly here, so MAS doesn't
        # say she had an "awful dream" (a crash) next time, or pick the sync
        # topic back up with "Now, where was I...".
        for name, value in (
            ("_mas_game_crashed", False),
            ("closed_self", True),
            ("current_monikatopic", 0),
            ("_mas_curr_eli_data", None),
        ):
            try:
                setattr(new, name, value)
            except Exception:
                pass

        # So Monika can say hello from her new home once the game reopens.
        try:
            new._monika_sync_arrived = inc.get("name") or "other device"
        except Exception:
            pass

        for d in _save_dirs():
            p = os.path.join(d, "persistent")
            if os.path.exists(p):
                try:
                    shutil.copyfile(p, p + ".before-sync")
                except Exception:
                    pass

        old = renpy.game.persistent
        main = os.path.join(renpy.config.savedir, "persistent")
        before = os.path.getmtime(main) if os.path.exists(main) else 0
        renpy.game.persistent = new
        renpy.persistent.save()

        if not os.path.exists(main) or os.path.getmtime(main) < before:
            renpy.game.persistent = old
            drop_incoming()
            return "save_failed"

        drop_incoming()
        if exit:
            os._exit(0)
        return "ok"

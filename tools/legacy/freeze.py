"""Keep a player's perfect values in place while FM26 runs (like the In-Game Editor's freeze).

usage: python3 -I freeze.py <player_addr_hex> [interval_seconds]

Every interval it checks the record is still the same player (vtable, UID, birth date), then rewrites any
value the game has changed back to the make_perfect.py targets. It stops by itself if the player is no longer at
that address (game quit or save reloaded), so it never writes to memory it can't identify.
Stop it with Ctrl+C or `pkill -f freeze.py`.
"""
import os
import struct
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fmlib"))  # legacy: superseded by fm.py
import fmmem  # noqa: E402
from make_perfect import plan  # noqa: E402


def identity(g, base, addr):
    raw = g.read(addr, fmmem.PLAYER_SIZE)
    vt = struct.unpack_from("<Q", raw, 0)[0] - base
    uid = struct.unpack_from("<I", raw, fmmem.UID)[0]
    dob = struct.unpack_from("<HH", raw, fmmem.DOB)
    return (vt, uid, dob), raw


def main():
    addr = int(sys.argv[1], 16)
    interval = float(sys.argv[2]) if len(sys.argv) > 2 else 5
    g = fmmem.Game(writable=True)
    base = g.module("game_plugin")
    expected, raw = identity(g, base, addr)
    name = fmmem.player_name(g, raw)
    print(f"freezing {name} (uid {expected[1]}) every {interval}s", flush=True)
    corrections = 0
    while True:
        try:
            ident, raw = identity(g, base, addr)
        except (IOError, OSError) as e:
            print(f"game not reachable ({e}); stopping", flush=True)
            return
        if ident != expected:
            print(f"record at 0x{addr:x} is no longer {name}; stopping", flush=True)
            return
        changes = plan(raw)
        for label, off, old, new in changes:
            g.write(addr + off, new)
            corrections += 1
            print(f"{time.strftime('%H:%M:%S')} {label}: {old.hex()} -> {new.hex()} (total {corrections})", flush=True)
        time.sleep(interval)


if __name__ == "__main__":
    main()

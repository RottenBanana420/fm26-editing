"""Freeze many players' attributes and CA/PA while FM26 runs.

Fallback only: fm.py freeze uses the game's own flag. The freeze list lives in data/freeze_list.json, keyed by player UID, so it survives game restarts.

usage (from the project root, with .venv/bin/python -I):
  tools/freezer.py add <player_addr_hex> [--perfect]   freeze this player at his current values (or make_perfect targets)
  tools/freezer.py remove <uid>
  tools/freezer.py list
  tools/freezer.py run [interval_seconds]              keep frozen players at their values (run in background)

`run` finds every player object once (about a minute), then every interval connects, rewrites any frozen
value the game changed, and disconnects, so other tools can use the plugin between ticks.
Before writing it checks the record's vtable and UID; a player it cannot find is skipped, never guessed.
"""
import json
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fmlib import fmmem, heap, paths  # noqa: E402

LIST = paths.FREEZE_LIST
PLAYER_VT = 0x5492830
MODULE_END = 0x556C000
# frozen bytes: every attribute byte and CA/PA
FIELDS = [(name, off, 1) for name, off in fmmem.ENCODED.items()] + [("CA", fmmem.CA, 2), ("PA", fmmem.PA, 2)]


def load():
    return json.load(open(LIST)) if os.path.exists(LIST) else {}


def save(d):
    json.dump(d, open(LIST, "w"), indent=1, ensure_ascii=False)


def add(addr, perfect):
    g = fmmem.Game()
    base = g.module("game_plugin")
    raw = g.read(addr, fmmem.PLAYER_SIZE)
    if struct.unpack_from("<Q", raw)[0] != base + PLAYER_VT:
        raise SystemExit("not a player record")
    if perfect:
        from make_perfect import plan
        raw = bytearray(raw)
        for _label, off, _old, new in plan(bytes(raw)):
            raw[off:off + len(new)] = new
    uid = struct.unpack_from("<I", raw, fmmem.UID)[0]
    name = fmmem.player_name(g, raw)
    d = load()
    d[str(uid)] = {"name": name, "values": {hex(off): raw[off:off + n].hex() for _l, off, n in FIELDS}}
    save(d)
    print(f"frozen: {name} (uid {uid}); {len(d)} players in the freeze list")


def find_all(g, base):
    regs = heap.regions(g, base, base + MODULE_END)
    objs = heap.find_ptrs_fast(g, [base + PLAYER_VT], regs, limit=10 ** 7)[base + PLAYER_VT]
    uids = {}
    for i in range(0, len(objs), 1024):
        chunk = objs[i:i + 1024]
        for o, d in zip(chunk, g.read_many([(o + fmmem.UID, 4) for o in chunk])):
            if d:
                uids[struct.unpack("<I", d)[0]] = o
    return uids


def run(interval):
    d = load()
    if not d:
        raise SystemExit("freeze list is empty")
    g = fmmem.Game(writable=True)
    base = g.module("game_plugin")
    print(f"{time.strftime('%H:%M:%S')} locating {len(d)} frozen players...", flush=True)
    where = find_all(g, base)
    targets = {}
    for uid, rec in d.items():
        addr = where.get(int(uid))
        if addr is None:
            print(f"  not found: {rec['name']} (uid {uid})", flush=True)
            continue
        targets[int(uid)] = (addr, rec)
    print(f"  freezing {len(targets)} players every {interval}s", flush=True)
    del g
    fixes = 0
    while True:
        try:
            g = fmmem.Game(writable=True)
        except SystemExit as e:
            print(f"{time.strftime('%H:%M:%S')} game unavailable ({e}); stopping", flush=True)
            return
        for uid, (addr, rec) in list(targets.items()):
            try:
                raw = g.read(addr, fmmem.PLAYER_SIZE)
            except IOError:
                raw = b""
            if len(raw) < fmmem.PLAYER_SIZE or struct.unpack_from("<Q", raw)[0] != base + PLAYER_VT \
                    or struct.unpack_from("<I", raw, fmmem.UID)[0] != uid:
                print(f"{time.strftime('%H:%M:%S')} {rec['name']} moved or save reloaded; dropping until restart",
                      flush=True)
                del targets[uid]
                continue
            for off_hex, val_hex in rec["values"].items():
                off, val = int(off_hex, 16), bytes.fromhex(val_hex)
                if raw[off:off + len(val)] != val:
                    g.write(addr + off, val)
                    fixes += 1
        g.s.close()
        if not targets:
            print("nothing left to freeze; stopping", flush=True)
            return
        time.sleep(interval)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "add":
        add(int(sys.argv[2], 16), "--perfect" in sys.argv)
    elif cmd == "remove":
        d = load()
        print("removed", d.pop(sys.argv[2], {}).get("name"))
        save(d)
    elif cmd == "list":
        for uid, rec in load().items():
            print(uid, rec["name"])
    elif cmd == "run":
        run(float(sys.argv[2]) if len(sys.argv) > 2 else 5)


if __name__ == "__main__":
    main()

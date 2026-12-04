"""Make one player 'perfect' in the running game. Dry run unless --write.

usage: python3 -I make_perfect.py <player_addr_hex> [--write]
       python3 -I make_perfect.py <player_addr_hex> --restore <snapshot.bin> [--write]
"""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fmlib"))  # legacy: superseded by fm.py
import fmmem  # noqa: E402

GOALKEEPING = {"Handling", "Aerial Reach", "Command of Area", "Communication", "Kicking", "Throwing",
               "One on Ones", "Reflexes", "Eccentricity", "Rushing Out", "Punching"}
LOW_IS_GOOD = {"Injury Proneness", "Dirtiness"}


def plan(raw):
    changes = []  # (label, offset, old_bytes, new_bytes)
    for name, off in fmmem.ENCODED.items():
        if name in GOALKEEPING:
            continue
        new = 5 if name in LOW_IS_GOOD else 100  # stored = shown * 5 (raw values in memory are multiples of 5)
        changes.append((name, off, raw[off:off + 1], bytes([new])))
    for name, off in fmmem.DIRECT.items():
        new = 1 if name == "Controversy" else 20
        changes.append((name, off, raw[off:off + 1], bytes([new])))
    changes.append(("Current Ability", fmmem.CA, raw[fmmem.CA:fmmem.CA + 2], struct.pack("<H", 200)))
    changes.append(("Potential Ability", fmmem.PA, raw[fmmem.PA:fmmem.PA + 2], struct.pack("<h", 200)))
    return [c for c in changes if c[2] != c[3]]


def main():
    addr = int(sys.argv[1], 16)
    write = "--write" in sys.argv
    g = fmmem.Game(writable=write)
    base = g.module("game_plugin")
    raw = g.read(addr, fmmem.PLAYER_SIZE)
    vt = struct.unpack_from("<Q", raw, 0)[0] - base
    name = fmmem.player_name(g, raw)
    print(f"{name} @0x{addr:x} vtable rva 0x{vt:x}")
    if "--restore" in sys.argv:
        snap = open(sys.argv[sys.argv.index("--restore") + 1], "rb").read()
        changes = [("restore", 0x140, raw[0x140:0x3A8], snap[0x140:0x3A8])]
    else:
        changes = plan(raw)
    for label, off, old, new in changes:
        if label != "restore":
            print(f"  {label:18s} {old.hex()} -> {new.hex()}")
    if not write:
        print(f"dry run: {len(changes)} changes, nothing written")
        return
    import os, time
    snapdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "snapshots")
    os.makedirs(snapdir, exist_ok=True)
    snap_path = os.path.join(snapdir, f"player-{struct.unpack_from('<I', raw, fmmem.UID)[0]}-{time.strftime('%Y%m%d-%H%M%S')}.bin")
    open(snap_path, "wb").write(raw)
    print(f"snapshot: {snap_path}")
    for label, off, old, new in changes:
        g.write(addr + off, new)
        if g.read(addr + off, len(new)) != new:
            raise SystemExit(f"read-back mismatch at {label}")
    print(f"wrote and verified {len(changes)} changes")


if __name__ == "__main__":
    main()

"""Find the FM26 player array in game_plugin's data segments (read-only), then look up players by name.

usage: python3 -I find_players.py [name-substring]
Caches the found array slot in players_slot.txt (offset from game_plugin base).
"""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fmlib"))  # legacy: superseded by fm.py
import fmmem  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "players_slot.txt")


def heapish(p):
    return 0x100000000 <= p < 0x0000800000000000 and p % 8 == 0


def plausible_player(g, ptr):
    if not heapish(ptr):
        return False
    try:
        raw = g.read(ptr, fmmem.PLAYER_SIZE)
    except IOError:
        return False
    ca, pa = struct.unpack_from("<Hh", raw, fmmem.CA)
    year = struct.unpack_from("<H", raw, fmmem.DOB + 2)[0]
    day = struct.unpack_from("<H", raw, fmmem.DOB)[0]
    attrs = [raw[o] for o in fmmem.ENCODED.values()]
    return (0 < ca <= 200 and (-100 <= pa <= 200) and 1900 < year < 2030 and 1 <= day <= 366
            and all(a <= 100 for a in attrs))


def find_array(g, base):
    segs = g.segments(base)
    lo = min(s for _, s, _ in segs if _ != "__PAGEZERO")
    hi = max(s + z for _, s, z in segs)
    for name, start, size in segs:
        if not name.startswith("__DATA"):
            continue
        blob = g.read(start, size)
        for off in range(0, len(blob) - 16, 8):
            b, e = struct.unpack_from("<QQ", blob, off)
            if not (heapish(b) and heapish(e) and b < e):
                continue
            if lo <= b < hi:  # pointers into the module itself are tables, not the heap
                continue
            n = (e - b) // 8
            if not 200_000 <= n <= 900_000 or (e - b) % 8:
                continue
            ptrs = struct.unpack("<200Q", g.read(b + (n // 2) * 8 - 800, 1600))
            ok = sum(plausible_player(g, p) for p in ptrs)
            print(f"  candidate {name}+0x{off:x}: {n} entries, {ok}/200 plausible")
            if ok >= 190:
                return start + off - base, n
    return None, 0


def array(g, base):
    if os.path.exists(CACHE):
        slot = int(open(CACHE).read(), 16)
        b, e = struct.unpack("<QQ", g.read(base + slot, 16))
        n = (e - b) // 8
        ptrs = struct.unpack("<50Q", g.read(b, 400))
        if heapish(b) and 200_000 <= n <= 900_000 and sum(plausible_player(g, p) for p in ptrs) >= 45:
            return b, n
    slot, n = find_array(g, base)
    if slot is None:
        raise SystemExit("player array not found (is the save loaded?)")
    open(CACHE, "w").write(hex(slot))
    b = g.u64(base + slot)
    return b, n


def main():
    g = fmmem.Game()
    base = g.module("game_plugin")
    print(f"game_plugin at 0x{base:x}")
    b, n = array(g, base)
    print(f"player array: {n} players")
    if len(sys.argv) < 2:
        return
    needle = sys.argv[1].lower()
    ptrs = []
    raw_ptrs = g.read(b, n * 8)
    ptrs = struct.unpack(f"<{n}Q", raw_ptrs)
    year_filter = int(sys.argv[2]) if len(sys.argv) > 2 else None
    valid = [p for p in ptrs if heapish(p)]
    if year_filter:  # ReadMany allows 1024 reads of <=32 bytes: filter on birth year first
        keep = []
        for i in range(0, len(valid), 1024):
            chunk = valid[i:i + 1024]
            for p, d in zip(chunk, g.read_many([(p + fmmem.DOB + 2, 2) for p in chunk])):
                if d and struct.unpack("<H", d)[0] == year_filter:
                    keep.append(p)
        print(f"{len(keep)} players born in {year_filter}")
        valid = keep
    for p in valid:
        try:
            raw = g.read(p, fmmem.PLAYER_SIZE)
        except IOError:
            continue
        report(g, p, raw, needle)


def report(g, p, raw, needle):
    if True:
        name = fmmem.player_name(g, raw)
        if name and needle in name.lower():
            ca, pa = struct.unpack_from("<Hh", raw, fmmem.CA)
            uid = struct.unpack_from("<I", raw, fmmem.UID)[0]
            day, year = struct.unpack_from("<HH", raw, fmmem.DOB)
            print(f"0x{p:x} uid={uid} {name!r} CA={ca} PA={pa} born day {day} of {year}")


if __name__ == "__main__":
    main()

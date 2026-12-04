"""Make staff 'perfect' in the running game. Dry run unless --write.

usage: python3 -I staff_perfect.py <barca_staff.json> [--exclude "Name" ...] [--write]
       python3 -I staff_perfect.py --restore <snapshot_dir> [--write]
Snapshots each staff record (0x220 bytes) to snapshots/staff-<time>/<addr>.bin before writing.
Layout: docs/verified.md (Staff).
"""
import json
import os
import struct
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fmlib"))  # legacy: superseded by fm.py
import fmmem  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
VT_RVA = 0x548CDC0
SNAP_LEN = 0x220
ENCODED = {  # shown = (raw + 2) // 5; 20 -> 100
    "Determination": 0x1D, "Goalkeeping": 0x2B, "Judging Player Ability": 0x2C,
    "Judging Player Potential": 0x2D, "Man Management": 0x2E, "Motivating": 0x2F,
    "Physiotherapy": 0x30, "Tactical Knowledge": 0x31, "Attacking": 0x32, "Defending": 0x33,
    "Fitness": 0x34, "Possession": 0x35, "Technical": 0x36, "Tactical": 0x37,
    "Judging Player Data": 0x3C, "Judging Team Data": 0x3D, "Presenting Data": 0x3E,
    "Sports Science": 0x3F, "Negotiating": 0x41, "Judging Staff Ability": 0x42, "Set Pieces": 0x43,
}
DIRECT = {"Authority": 0x14, "Working with Youngsters": 0x1C}
PERSONALITY = 0x138  # 8 bytes, Controversy last


def targets():
    t = [(k, o, bytes([100])) for k, o in ENCODED.items()]
    t += [(k, o, bytes([20])) for k, o in DIRECT.items()]
    t.append(("Personality", PERSONALITY, bytes([20] * 7 + [1])))
    t.append(("CA/PA", 0xDA, struct.pack("<HH", 200, 200)))
    return t


def main():
    write = "--write" in sys.argv
    g = fmmem.Game(writable=write)
    base = g.module("game_plugin")
    if "--restore" in sys.argv:
        d = sys.argv[sys.argv.index("--restore") + 1]
        for f in sorted(os.listdir(d)):
            addr = int(f[:-4], 16)
            snap = open(os.path.join(d, f), "rb").read()
            assert g.u64(addr) == base + VT_RVA, f
            if write:
                g.write(addr + 0x10, snap[0x10:0x140])  # attributes .. personality
                g.write(addr + 0xDA, snap[0xDA:0xDE])
        print("restored" if write else "dry run restore", len(os.listdir(d)))
        return
    rows = json.load(open(sys.argv[1]))
    excl = [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == "--exclude"]
    snapdir = os.path.join(HERE, "snapshots", time.strftime("staff-%Y%m%d-%H%M%S"))
    if write:
        os.makedirs(snapdir)
    done = 0
    for r in rows:
        if r["name"] in excl:
            print("skip", r["name"])
            continue
        addr = int(r["addr"], 16)
        raw = g.read(addr, SNAP_LEN)
        if struct.unpack_from("<Q", raw)[0] != base + VT_RVA or struct.unpack_from("<I", raw, 0x214)[0] != r["id"]:
            print("identity mismatch, skipped:", r["name"])
            continue
        if not write:
            print("would edit", r["name"])
            continue
        open(os.path.join(snapdir, f"{addr:x}.bin"), "wb").write(raw)
        for label, off, val in targets():
            g.write(addr + off, val)
            assert g.read(addr + off, len(val)) == val, (r["name"], label)
        done += 1
    print(f"{'edited' if write else 'dry run'}: {done if write else ''} staff; snapshots in {snapdir if write else '-'}")


if __name__ == "__main__":
    main()

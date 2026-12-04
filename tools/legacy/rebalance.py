"""Rebalance a winger so his attributes fit inside CA 200. Dry run unless --write.

usage: python3 -I rebalance.py <player_addr_hex> [--write]
Attributes a right winger barely uses are lowered so the game has less reason to trim the ones that matter.
Hidden attributes and personality do not count towards CA, so they stay at their perfect values.
"""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fmlib"))  # legacy: superseded by fm.py
import fmmem  # noqa: E402
from make_perfect import GOALKEEPING, LOW_IS_GOOD  # noqa: E402

LOWERED = {  # attribute: shown value
    "Marking": 8, "Tackling": 8, "Heading": 10, "Long Throws": 5, "Jumping Reach": 12,
    "Positioning": 12, "Strength": 14, "Bravery": 14, "Leadership": 14, "Aggression": 12,
}


def main():
    addr = int(sys.argv[1], 16)
    write = "--write" in sys.argv
    g = fmmem.Game(writable=write)
    raw = g.read(addr, fmmem.PLAYER_SIZE)
    print(fmmem.player_name(g, raw))
    changes = []
    for name, off in fmmem.ENCODED.items():
        if name in GOALKEEPING:
            continue
        shown = LOWERED.get(name, 1 if name in LOW_IS_GOOD else 20)
        if raw[off] != shown * 5:
            changes.append((name, off, raw[off], shown * 5))
    for name, off, old, new in changes:
        print(f"  {name:18s} {fmmem.decode(old):2d} -> {new // 5}")
    if not write:
        print(f"dry run: {len(changes)} changes")
        return
    for name, off, old, new in changes:
        g.write(addr + off, bytes([new]))
        assert g.read(addr + off, 1)[0] == new, name
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "yamal_rebalanced.bin"), "wb").write(
        g.read(addr, fmmem.PLAYER_SIZE))
    print(f"wrote and verified {len(changes)} changes")


if __name__ == "__main__":
    main()

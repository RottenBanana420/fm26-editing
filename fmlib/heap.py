"""Read-only searches over the game's writable memory."""
import struct

CHUNK = 64 << 20


def regions(g, base=0, end=0):
    body = g._call(struct.pack("<BiQQ", 8, g.h, base, end))
    (count,) = struct.unpack_from("<I", body)
    out = []
    for i in range(count):
        start, size, module = struct.unpack_from("<QQB", body, 4 + i * 17)
        if not module:
            out.append((start, size))
    return out


def find_all(g, needle, regs, align=1, limit=200):
    hits = []
    for start, size in regs:
        off = 0
        while off < size:
            n = min(CHUNK, size - off)
            try:
                blob = g.read(start + off, n + len(needle) - 1 if off + n < size else n)
            except IOError:
                off += n
                continue
            i = blob.find(needle)
            while i != -1:
                if (start + off + i) % align == 0:
                    hits.append(start + off + i)
                    if len(hits) >= limit:
                        return hits
                i = blob.find(needle, i + 1)
            off += n
    return hits


def find_ptr(g, target, regs, limit=200):
    return find_all(g, struct.pack("<Q", target), regs, align=8, limit=limit)


def find_ptrs_multi(g, targets, regs, limit=50):
    """One pass over memory; returns {target: [addresses holding a pointer to target]}."""
    needles = {t: struct.pack("<Q", t) for t in targets}
    hits = {t: [] for t in targets}
    for start, size in regs:
        off = 0
        while off < size:
            n = min(CHUNK, size - off)
            try:
                blob = g.read(start + off, n)
            except IOError:
                off += n
                continue
            for t, nd in needles.items():
                i = blob.find(nd)
                while i != -1 and len(hits[t]) < limit:
                    if i % 8 == 0:
                        hits[t].append(start + off + i)
                    i = blob.find(nd, i + 1)
            off += n
    return hits


def find_ptrs_fast(g, targets, regs, limit=200):
    """Like find_ptrs_multi, but one vectorized pass for any number of targets (needs numpy)."""
    import numpy as np
    want = np.array(sorted(set(targets)), dtype="<u8")
    hits = {t: [] for t in targets}
    for start, size in regs:
        off = 0
        while off < size:
            n = min(CHUNK, size - off)
            try:
                blob = g.read(start + off, n)
            except IOError:
                off += n
                continue
            arr = np.frombuffer(blob, dtype="<u8", count=len(blob) // 8)
            for i in np.nonzero(np.isin(arr, want))[0]:
                t = int(arr[i])
                if len(hits[t]) < limit:
                    hits[t].append(start + off + int(i) * 8)
            off += n
    return hits


def find_strings_fast(g, names, regs, limit=200):
    """Locations of FM length-prefixed strings ([u32 len][utf8]) for each name, one pass."""
    needles = {n: struct.pack("<I", len(n)) + n for n in names}
    hits = {n: [] for n in names}
    for start, size in regs:
        off = 0
        while off < size:
            n = min(CHUNK, size - off)
            try:
                blob = g.read(start + off, n)
            except IOError:
                off += n
                continue
            for name, nd in needles.items():
                i = blob.find(nd)
                while i != -1 and len(hits[name]) < limit:
                    hits[name].append(start + off + i)
                    i = blob.find(nd, i + 1)
            off += n
    return hits

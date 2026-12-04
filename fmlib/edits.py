"""Edits on players and staff. Every edit: identity check, show old -> new, snapshot, write, read back, log.

An Edit collects planned writes (label, absolute address, old bytes, new bytes). apply(write=False) only prints.
"""
import json
import os
import struct
import time

from . import fmmem, layout as L, paths

GOALKEEPING = {"Handling", "Aerial Reach", "Command of Area", "Communication", "Kicking", "Throwing",
               "One on Ones", "Reflexes", "Eccentricity", "Rushing Out", "Punching"}
LOW_IS_GOOD = {"Injury Proneness", "Dirtiness", "Controversy"}


def _key(s):
    return "".join(ch for ch in s.lower() if ch.isalnum())


ATTR_KEYS = {_key(k): ("enc", k) for k in fmmem.ENCODED}
ATTR_KEYS.update({_key(k): ("dir", k) for k in fmmem.DIRECT})
ATTR_KEYS.update({"ca": ("ca", "Current Ability"), "pa": ("pa", "Potential Ability")})
STAFF_KEYS = {_key(k): ("enc", k) for k in L.S_ENCODED}
STAFF_KEYS.update({_key(k): ("dir", k) for k in L.S_DIRECT})


class StaleRecord(Exception):
    pass


class Edit:
    kind = "?"

    def __init__(self, g, base, addr, ident, name):
        self.g, self.base, self.addr, self.ident, self.name = g, base, addr, ident, name
        self.raw = g.read(addr, self.size)
        self.check(self.raw)
        self.writes = []   # (label, abs_addr, old, new)

    def check(self, raw):
        if struct.unpack_from("<Q", raw)[0] != self.base + self.vtable or \
                struct.unpack_from("<I", raw, self.id_off)[0] != self.ident:
            raise StaleRecord(f"{self.name}: record moved or another save is loaded; rebuild the index (fm.py index --rebuild)")

    # ---- planning helpers -------------------------------------------------------------------
    def plan(self, label, off, new, absolute=False):
        addr = off if absolute else self.addr + off
        old = self.g.read(addr, len(new)) if absolute else self.raw[off:off + len(new)]
        if old != new:
            self.writes.append((label, addr, bytes(old), bytes(new)))

    def shown(self, off):
        return (self.raw[off] + 2) // 5

    # ---- apply ------------------------------------------------------------------------------
    def apply(self, write, action, quiet=False):
        if not quiet:
            print(f"{self.name}: {action}" + ("" if self.writes else " (nothing to change)"))
            for label, _a, old, new in self.writes:
                print(f"   {label:26s} {fmt(label, old)} -> {fmt(label, new)}")
        if not write or not self.writes:
            return len(self.writes)
        now = self.g.read(self.addr, self.size)
        self.check(now)
        stamp = time.strftime("%H%M%S")
        snap = os.path.join(paths.snapshot_dir(), f"{self.kind}-{self.ident}-{stamp}.bin")
        open(snap, "wb").write(now)
        for label, a, old, new in self.writes:
            self.g.write(a, new)
            if self.g.read(a, len(new)) != new:
                raise IOError(f"read-back mismatch: {self.name} {label}")
        log(action, self, snap)
        return len(self.writes)


class PlayerEdit(Edit):
    kind, vtable, id_off, size = "player", L.PLAYER_VT, fmmem.UID, fmmem.PLAYER_SIZE

    def is_goalkeeper(self):
        return self.shown(fmmem.ENCODED["Handling"]) >= 10 and self.shown(fmmem.ENCODED["Reflexes"]) >= 10

    def set_attr(self, key, value, raise_only=False):
        kind, name = ATTR_KEYS[_key(key)]
        if kind == "enc":
            off = fmmem.ENCODED[name]
            better = value < self.shown(off) if name in LOW_IS_GOOD else value > self.shown(off)
            if not raise_only or better:
                self.plan(name, off, bytes([value * 5]))
        elif kind == "dir":
            off = fmmem.DIRECT[name]
            better = value < self.raw[off] if name in LOW_IS_GOOD else value > self.raw[off]
            if not raise_only or better:
                self.plan(name, off, bytes([value]))
        else:
            off = fmmem.CA if kind == "ca" else fmmem.PA
            fmt_ = "<H" if kind == "ca" else "<h"
            if not raise_only or value > struct.unpack_from(fmt_, self.raw, off)[0]:
                self.plan(name, off, struct.pack(fmt_, value))

    def positions(self):
        return dict(zip(L.POSITIONS, self.raw[L.P_POSITIONS:L.P_POSITIONS + len(L.POSITIONS)]))

    def set_position(self, pos, value):
        pos = pos.upper()
        if pos not in L.POSITIONS or not 1 <= value <= 20:
            raise ValueError(f"position must be one of {' '.join(L.POSITIONS)} with a value 1-20")
        self.plan(f"Position {pos}", L.P_POSITIONS + L.POSITIONS.index(pos), bytes([value]))

    def perfect(self):
        gk = self.is_goalkeeper()
        for name in fmmem.ENCODED:
            if name in GOALKEEPING and not gk:
                continue
            self.set_attr(name, 1 if name in LOW_IS_GOOD else 20)
        for name in fmmem.DIRECT:
            self.set_attr(name, 1 if name == "Controversy" else 20)
        self.set_attr("ca", 200)
        self.set_attr("pa", 200)

    def growth(self):
        """Personality and hidden attributes that speed up development (only improves, never lowers)."""
        for k, v in {"Professionalism": 20, "Ambition": 18, "Determination": 20, "Controversy": 3,
                     "Consistency": 17, "Important Matches": 17, "Injury Proneness": 5}.items():
            self.set_attr(k, v, raise_only=True)

    def freeze(self, on=True):
        b = self.raw[L.P_FREEZE_BYTE]
        self.plan("Freeze", L.P_FREEZE_BYTE, bytes([b | L.FREEZE_BIT if on else b & ~L.FREEZE_BIT & 0xFF]))

    def heal(self):
        holder = struct.unpack_from("<Q", self.raw, L.P_INJURY_HOLDER)[0]
        if holder:
            begin, end = struct.unpack("<QQ", self.g.read(holder, 16))
            if end != begin:
                self.plan("Injuries (list end)", holder + 8, struct.pack("<Q", begin), absolute=True)
        self.plan("Sharpness", L.P_SHARPNESS, struct.pack("<H", 10000))
        self.plan("Fatigue (jadedness)", L.P_JADED, struct.pack("<H", 0))
        self.plan("Condition", L.P_CONDITION, struct.pack("<H", 10000))

    def tactical_cells(self):
        """Familiarity values of the tactic in use: [(label, addr, raw, kind)], kind 'cell' (u32) or 'role' (u16).
        [] if the holder does not have the known layout."""
        holder = struct.unpack_from("<Q", self.raw, L.P_TACTICAL_HOLDER)[0]
        if not holder:
            return []
        hb = self.g.read(holder, 0x100)
        out = []
        for i, area in enumerate(L.TACTICAL_AREAS):
            if struct.unpack_from("<Q", hb, i * L.TACTICAL_STRIDE + L.TACTICAL_AREA_NO)[0] != i:
                return []        # not the layout we know: touch nothing
            vb, ve = struct.unpack_from("<QQ", hb, i * L.TACTICAL_STRIDE)
            if not vb or ve <= vb or (ve - vb) % 4 or (ve - vb) > 256:
                continue
            vals = struct.unpack(f"<{(ve - vb) // 4}I", self.g.read(vb, ve - vb))
            out += [(f"Tactical {area}", vb + k * 4, v, "cell") for k, v in enumerate(vals)]
        rb, re_ = struct.unpack_from("<QQ", hb, L.TACTICAL_ROLES)
        if rb and re_ > rb and (re_ - rb) % L.TACTICAL_ROLE_SIZE == 0 and re_ - rb <= 0x400:
            d = self.g.read(rb, re_ - rb)
            for k in range(0, len(d), L.TACTICAL_ROLE_SIZE):
                code, val = struct.unpack_from("<H", d, k)[0], struct.unpack_from("<H", d, k + L.TACTICAL_ROLE_VALUE)[0]
                if val <= L.TACTICAL_MAX:
                    out.append((f"Tactical role {code:#06x}", rb + k + L.TACTICAL_ROLE_VALUE, val, "role"))
        return out

    def tactical_max(self):
        for label, at, v, kind in self.tactical_cells():
            if kind == "cell":
                new = (v & ~L.TACTICAL_MASK) | L.TACTICAL_MAX
                if new != v:
                    self.writes.append((label, at, struct.pack("<I", v), struct.pack("<I", new)))
            elif v != L.TACTICAL_MAX:
                self.writes.append((label, at, struct.pack("<H", v), struct.pack("<H", L.TACTICAL_MAX)))


class StaffEdit(Edit):
    kind, vtable, id_off, size = "staff", L.STAFF_VT, L.S_ID, L.S_SIZE

    def set_attr(self, key, value):
        kind, name = STAFF_KEYS[_key(key)]
        if kind == "enc":
            self.plan(name, L.S_ENCODED[name], bytes([value * 5]))
        else:
            self.plan(name, L.S_DIRECT[name], bytes([value]))

    def perfect(self):
        for name in L.S_ENCODED:
            self.set_attr(name, 20)
        for name in L.S_DIRECT:
            self.set_attr(name, 20)
        self.plan("Personality", L.S_PERSONALITY, bytes([20] * 7 + [1]))
        self.plan("CA/PA", L.S_CA, struct.pack("<HH", 200, 200))

    def freeze(self, on=True):
        b = self.raw[L.S_FREEZE_BYTE]
        self.plan("Freeze (candidate)", L.S_FREEZE_BYTE, bytes([b | L.FREEZE_BIT if on else b & ~L.FREEZE_BIT & 0xFF]))


def fmt(label, b):
    if len(b) == 1:
        v = b[0]
        if label in fmmem.ENCODED or label in L.S_ENCODED:
            return str((v + 2) // 5)
        if label.startswith("Freeze"):
            return f"0x{v:02x}"
        return str(v)
    if len(b) == 2 and label.startswith("Tactical"):
        return f"{struct.unpack('<H', b)[0] / 100:.0f}%"
    if len(b) == 2:
        return str(struct.unpack("<h" if label == "Potential Ability" else "<H", b)[0])
    if label.startswith("Tactical"):
        return f"{(struct.unpack('<I', b)[0] & L.TACTICAL_MASK) / 100:.0f}%"
    return b.hex()


_context = {}


def set_context(**kw):
    """Save identity for the log (club, manager, save name)."""
    _context.update(kw)


def log(action, e, snap):
    os.makedirs(paths.LOGS, exist_ok=True)
    rec = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), **_context, "action": action, "kind": e.kind,
           "id": e.ident, "name": e.name, "snapshot": os.path.relpath(snap, paths.ROOT),
           "changes": [{"field": lb, "addr": hex(a), "old": o.hex(), "new": n.hex()} for lb, a, o, n in e.writes]}
    with open(paths.EDIT_LOG, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

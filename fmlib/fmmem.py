"""Client for the in-game plugin (libfm26editor_plugin.dylib) plus FM26 player helpers.

The plugin is fm27_helper.c from Jackhamerp24/Football-Manager-27-Editor built with -DFM27_PLUGIN.
It listens on $TMPDIR/fm27editor-<pid>.sock inside the game. Player field offsets come from
barak14/fm-editor src/fields/fm26/player.rs (FM26 26.3.2+2329565).
"""
import os
import socket
import struct
import subprocess

OP_OPEN, OP_READ, OP_WRITE, OP_ENUMERATE, OP_DYLD_INFO = 1, 2, 3, 8, 10


def game_pid():
    out = subprocess.run(["pgrep", "-x", "Football Manager 26"], capture_output=True, text=True).stdout.split()
    if not out:
        raise SystemExit("Football Manager 26 is not running")
    return int(out[0])


class Game:
    def __init__(self, writable=False):
        self.pid = game_pid()
        path = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"fm27editor-{self.pid}.sock")
        if not os.path.exists(path):
            raise SystemExit(f"plugin socket not found ({path}); was the game started with the plugin?")
        self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.s.connect(path)
        self.h = struct.unpack("<i", self._call(struct.pack("<Bib", OP_OPEN, self.pid, 1 if writable else 0)))[0]

    def _recv(self, n):
        b = bytearray()
        while len(b) < n:
            chunk = self.s.recv(n - len(b))
            if not chunk:
                raise IOError("plugin closed the connection")
            b += chunk
        return bytes(b)

    def _call(self, payload):
        self.s.sendall(struct.pack("<I", len(payload)) + payload)
        (n,) = struct.unpack("<I", self._recv(4))
        body = self._recv(n)
        (status,) = struct.unpack_from("<i", body)
        if status != 0:
            code, mlen = struct.unpack_from("<iI", body, 4)
            raise IOError(f"plugin error {code}: {body[12:12 + mlen].decode(errors='replace')}")
        return body[4:]

    def read(self, addr, n):
        return self._call(struct.pack("<BiQI", OP_READ, self.h, addr, n))

    def write(self, addr, data):
        self._call(struct.pack("<BiQI", OP_WRITE, self.h, addr, len(data)) + data)

    def read_many(self, reqs):
        """reqs: list of (addr, len). Returns list of bytes or None per request."""
        payload = struct.pack("<BiI", 13, self.h, len(reqs)) + b"".join(struct.pack("<QI", a, n) for a, n in reqs)
        body = self._call(payload)
        (count,) = struct.unpack_from("<I", body)
        off, out = 4, []
        for _ in range(count):
            st, ln = struct.unpack_from("<iI", body, off)
            off += 8
            out.append(body[off:off + ln] if st == 0 else None)
            off += ln
        return out

    def u8(self, a): return self.read(a, 1)[0]
    def u16(self, a): return struct.unpack("<H", self.read(a, 2))[0]
    def u32(self, a): return struct.unpack("<I", self.read(a, 4))[0]
    def u64(self, a): return struct.unpack("<Q", self.read(a, 8))[0]

    def images(self):
        info = self._call(struct.pack("<Bi", OP_DYLD_INFO, self.h))
        all_infos, _size = struct.unpack_from("<QQ", info)
        _ver, count, arr = struct.unpack("<IIQ", self.read(all_infos, 16))
        raw = self.read(arr, count * 24)
        for i in range(count):
            load, path_ptr, _ = struct.unpack_from("<QQQ", raw, i * 24)
            path = self.read(path_ptr, 512).split(b"\0", 1)[0].decode(errors="replace")
            yield load, path

    def module(self, name):
        for load, path in self.images():
            if path.endswith("/" + name):
                return load
        raise SystemExit(f"module {name} not loaded")

    def segments(self, base):
        """(segname, start, size) for each LC_SEGMENT_64 of the Mach-O image at base."""
        magic, _cpu, _sub, _ft, ncmds, sizeofcmds = struct.unpack("<IiiIII", self.read(base, 24))
        assert magic == 0xFEEDFACF, hex(magic)
        cmds = self.read(base + 32, sizeofcmds)
        segs, off, text_vm = [], 0, None
        for _ in range(ncmds):
            cmd, size = struct.unpack_from("<II", cmds, off)
            if cmd == 0x19:
                name = cmds[off + 8:off + 24].split(b"\0", 1)[0].decode()
                vmaddr, vmsize = struct.unpack_from("<QQ", cmds, off + 24)
                if name == "__TEXT":
                    text_vm = vmaddr
                segs.append((name, vmaddr, vmsize))
            off += size
        return [(n, base + (vm - text_vm), sz) for n, vm, sz in segs]


# ---- FM26 player layout, macOS ------------------------------------------------------------
# Windows FM26 offsets (barak14/fm-editor, 26.3.2) moved by the Windows->macOS shifts that
# Jackhamerp24's FM27 profiles show for the same fields (attributes/CA/PA -8, names/DOB/personality -0x40,
# UID +0x100). Confirmed against live data before any write.
_WIN_ENCODED = {
    "Crossing": 0x15F, "Dribbling": 0x160, "Finishing": 0x161, "Heading": 0x162, "Long Shots": 0x163,
    "Marking": 0x164, "Passing": 0x166, "Tackling": 0x168, "Technique": 0x176, "First Touch": 0x175,
    "Corners": 0x17A, "Free Kicks": 0x182, "Long Throws": 0x17D, "Penalty Taking": 0x167,
    "Aggression": 0x18C, "Anticipation": 0x170, "Bravery": 0x18A, "Composure": 0x193,
    "Concentration": 0x194, "Decisions": 0x171, "Flair": 0x179, "Leadership": 0x187,
    "Off The Ball": 0x165, "Positioning": 0x173, "Teamwork": 0x17B, "Vision": 0x169,
    "Work Rate": 0x17C, "Determination": 0x192,
    "Acceleration": 0x181, "Agility": 0x18D, "Balance": 0x189, "Jumping Reach": 0x186,
    "Natural Fitness": 0x191, "Pace": 0x185, "Stamina": 0x184, "Strength": 0x183,
    "Left Foot": 0x177, "Right Foot": 0x178,
    "Consistency": 0x18B, "Important Matches": 0x18E, "Versatility": 0x190,
    "Injury Proneness": 0x18F, "Dirtiness": 0x188,
    "Handling": 0x16A, "Aerial Reach": 0x16B, "Command of Area": 0x16C, "Communication": 0x16D,
    "Kicking": 0x16E, "Throwing": 0x16F, "One on Ones": 0x172, "Reflexes": 0x174,
    "Eccentricity": 0x17E, "Rushing Out": 0x17F, "Punching": 0x180,
}
ENCODED = {k: v - 8 for k, v in _WIN_ENCODED.items()}  # displayed 1..20 = (raw + 2) // 5
DIRECT = {  # stored as displayed 1..20
    "Adaptability": 0x2B8, "Ambition": 0x2B9, "Loyalty": 0x2BA, "Pressure": 0x2BB,
    "Professionalism": 0x2BC, "Sportsmanship": 0x2BD, "Temperament": 0x2BE, "Controversy": 0x2BF,
}
CA, PA, UID, DOB = 0x25C, 0x25E, 0x394, 0x2D0
NAME_FULL, NAME_FIRST_SUB, NAME_LAST_SUB, NAME_COMMON_SUB = 0x288, 0x298, 0x2A0, 0x2A8
PLAYER_SIZE = 0x3A8


def decode(raw): return (raw + 2) // 5
def encode(shown): return shown * 5 - 2


def fm_string(g, ptr):
    if not (0x100000000 <= ptr < 0x0000800000000000):
        return None
    try:
        b = g.read(ptr, 4 + 96)
    except IOError:
        return None
    n = struct.unpack_from("<I", b)[0]
    if not 0 < n <= 96:
        return None
    try:
        return b[4:4 + n].decode()
    except UnicodeDecodeError:
        return None


def sub_name(g, sub):
    if not (0x100000000 <= sub < 0x0000800000000000):
        return None
    try:
        return fm_string(g, g.u64(sub))
    except IOError:
        return None


def player_name(g, raw):
    q = lambda o: struct.unpack_from("<Q", raw, o)[0]
    c = sub_name(g, q(NAME_COMMON_SUB))
    if c:
        return c
    f, l = sub_name(g, q(NAME_FIRST_SUB)), sub_name(g, q(NAME_LAST_SUB))
    if f and l:
        return f"{f} {l}"
    return fm_string(g, q(NAME_FULL)) or f or l

"""Index of the loaded save: every player (UID -> address, name, team), the user's club and its staff.

Building it takes one memory scan (about a minute). It is cached in data/cache/index-<pid>.json and reused
while the cache still matches memory (same game process, sampled players still have the same vtable and UID).
Loading another save in the same game process changes the objects; the check notices and rebuilds.
"""
import json
import os
import random
import struct
import time
import unicodedata

from . import fmmem, heap, layout as L, paths

BATCH = 1024


def _valid_ptr(p):
    return p is not None and 0x100000000 <= p < 0x0000800000000000


def qwords(g, addrs):
    out = []
    for i in range(0, len(addrs), BATCH):
        chunk = addrs[i:i + BATCH]
        reqs = [(a if _valid_ptr(a) else 8, 8) for a in chunk]
        for a, d in zip(chunk, g.read_many(reqs)):
            out.append(struct.unpack("<Q", d)[0] if d and _valid_ptr(a) else None)
    return out


def u32s(g, addrs):
    out = []
    for i in range(0, len(addrs), BATCH):
        chunk = addrs[i:i + BATCH]
        for d in g.read_many([(a, 4) for a in chunk]):
            out.append(struct.unpack("<I", d)[0] if d else None)
    return out


def strings(g, ptrs):
    """FM strings ([u32 len][utf8]) at each pointer; None where invalid."""
    out = [None] * len(ptrs)
    idx = [i for i, p in enumerate(ptrs) if _valid_ptr(p)]
    for k in range(0, len(idx), BATCH):
        chunk = idx[k:k + BATCH]
        for i, d in zip(chunk, g.read_many([(ptrs[i], 32) for i in chunk])):
            if not d:
                continue
            n = struct.unpack_from("<I", d)[0]
            if 0 < n <= 28:
                out[i] = d[4:4 + n].decode("utf-8", "replace")
            elif 28 < n <= 96:
                out[i] = fmmem.fm_string(g, ptrs[i])
    return out


def sub_names(g, fields):
    """Name fields: field -> name entry -> string pointer -> FM string, batched."""
    return strings(g, qwords(g, qwords(g, fields)))


def fold(s):
    """Lower-case, accents removed: 'Araújo' -> 'araujo'."""
    return "".join(c for c in unicodedata.normalize("NFKD", s or "") if not unicodedata.combining(c)).lower()


class Index:
    def __init__(self, d):
        self.d = d
        self.players = {int(k): v for k, v in d["players"].items()}   # uid -> [addr, name, team]
        self.human = d["human"]

    # ---- lookups ------------------------------------------------------------------------
    def find_players(self, query, own_first=True):
        """Players whose name contains every word of query (accent/case-insensitive). Own club first."""
        words = fold(query).split()
        hits = [(uid, a, n, t) for uid, (a, n, t) in self.players.items()
                if n and all(w in fold(n) for w in words)]
        own = set(self.human.get("teams", []))
        hits.sort(key=lambda h: (h[3] not in own, h[2]))
        return hits

    def squad(self, whole_club=False):
        """The user's first team, or every team of the club (B team, youth) with whole_club."""
        own = set(self.human.get("teams", [])) if whole_club else {self.human.get("first_team")}
        return sorted([(uid, a, n, t) for uid, (a, n, t) in self.players.items() if t in own], key=lambda h: h[2] or "")

    def staff(self):
        return self.d.get("staff", [])


def _cache_file(pid):
    return os.path.join(paths.CACHE, f"index-{pid}.json")


def _still_valid(g, base, d):
    if d.get("pid") != g.pid or d.get("base") != base:
        return False
    items = list(d["players"].items())
    sample = random.sample(items, min(48, len(items)))
    for (uid, (addr, _n, _t)), vt, u in zip(sample, qwords(g, [a for _, (a, _, _) in sample]),
                                            u32s(g, [a + fmmem.UID for _, (a, _, _) in sample])):
        if vt != base + L.PLAYER_VT or u != int(uid):
            return False
    m = d["human"].get("manager")
    return not m or qwords(g, [m])[0] == base + L.HUMAN_MANAGER_VT


def load(g, rebuild=False, quiet=False):
    base = g.module("game_plugin")
    f = _cache_file(g.pid)
    if not rebuild and os.path.exists(f):
        d = json.load(open(f))
        if _still_valid(g, base, d):
            return Index(d)
        if not quiet:
            print("index out of date (another save loaded?); rebuilding")
    return Index(build(g, base, quiet))


def build(g, base, quiet=False):
    t0 = time.time()
    say = (lambda *a: None) if quiet else (lambda *a: print(*a, flush=True))
    say("scanning memory for players, staff, teams (about a minute)...")
    regs = heap.regions(g, base, base + L.MODULE_END)
    targets = [base + L.PLAYER_VT, base + L.STAFF_VT, base + L.TEAM_VT, base + L.HUMAN_MANAGER_VT]
    hits = heap.find_ptrs_fast(g, targets, regs, limit=10 ** 7)
    players, staff, teams, managers = (hits[t] for t in targets)

    # teams -> club, and the user's team (head coach is a human manager object)
    team_club = dict(zip(teams, qwords(g, [t + L.T_CLUB for t in teams])))
    team_mgr = dict(zip(teams, qwords(g, [t + L.T_MANAGER for t in teams])))
    human_teams = [t for t in teams if team_mgr[t] in set(managers)]
    human = {}
    if human_teams:
        t0team = human_teams[0]
        club = team_club[t0team]
        human = {"manager": team_mgr[t0team], "club": club, "first_team": t0team,
                 "club_name": strings(g, qwords(g, [club + L.C_NAME]))[0] if club else None,
                 "teams": [t for t, c in team_club.items() if c == club]}
        mobj = team_mgr[t0team]
        human["manager_name"] = fmmem.fm_string(g, g.u64(mobj + 0x458))
        human["manager_id"] = g.u32(mobj + 0x564)

    # players: uid, team, name (common name, else first + last)
    uids = u32s(g, [p + fmmem.UID for p in players])
    pteam = qwords(g, [p + L.P_TEAM for p in players])
    common = sub_names(g, [p + fmmem.NAME_COMMON_SUB for p in players])
    first = sub_names(g, [p + fmmem.NAME_FIRST_SUB for p in players])
    last = sub_names(g, [p + fmmem.NAME_LAST_SUB for p in players])
    pl, seen = {}, {}
    for p, u, t, c, f, l in zip(players, uids, pteam, common, first, last):
        if u is None or u in (0, 1, 0xFFFFFFFF) or p < 0x200000000:   # blank/template objects, stack copies
            continue
        seen.setdefault(u, []).append([p, c or (f"{f} {l}" if f and l else (l or f)), t])
    # a UID held by two live objects is ambiguous (seen for a few generated youth players): leave it out
    pl = {u: v[0] for u, v in seen.items() if len(v) == 1}
    dupes = {u: v for u, v in seen.items() if len(v) > 1}

    # staff of the user's club
    st = []
    if human:
        jobs = qwords(g, [s + L.S_JOB for s in staff])
        jteam = qwords(g, [j + 0x10 if _valid_ptr(j) else None for j in jobs])
        mine = [(s, j, t) for s, j, t in zip(staff, jobs, jteam) if t in set(human["teams"])]
        ss = [s for s, _, _ in mine]
        ids = u32s(g, [s + L.S_ID for s in ss])
        c = sub_names(g, [s + L.S_NAME_COMMON_SUB for s in ss])
        f = sub_names(g, [s + L.S_NAME_FIRST_SUB for s in ss])
        l = sub_names(g, [s + L.S_NAME_LAST_SUB for s in ss])
        for (s, j, t), i, cn, fn, ln in zip(mine, ids, c, f, l):
            st.append({"addr": s, "id": i, "name": cn or (f"{fn} {ln}" if fn and ln else (ln or fn)), "team": t,
                       "jobcode": g.u8(j + 0x26)})
    d = {"pid": g.pid, "base": base, "built": time.strftime("%Y-%m-%d %H:%M:%S"),
         "human": human, "players": pl, "ambiguous": dupes, "staff": st}
    os.makedirs(paths.CACHE, exist_ok=True)
    for old in os.listdir(paths.CACHE):
        if old.startswith("index-"):
            os.remove(os.path.join(paths.CACHE, old))
    json.dump(d, open(_cache_file(g.pid), "w"), ensure_ascii=False)
    say(f"indexed {len(pl)} players, {len(st)} staff at {human.get('club_name')} in {time.time() - t0:.0f}s")
    return d

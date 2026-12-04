#!/usr/bin/env python3
"""FM26 live editor: one command line for every edit. Dry run unless --write.

Run from the project root:  .venv/bin/python -I fm.py <command> ...

  status                                  game, plugin, which save/club is loaded
  index [--rebuild]                       build the player/staff index (automatic; cached per game process)
  find <name>                             players matching a name (own club first)
  squad [--club] | staff                  the user's first team (or whole club) / staff
  show <player>                           attributes, ability, freeze, injuries, tactical familiarity
  perfect <player>... [--freeze]          all attributes 20 (goalkeeping too for keepers), personality, CA/PA 200
  set <player> attr=value ... [--raise-only] [--growth]
                                          shown values 1-20, ca=, pa=; --growth adds development personality
  position <player> st=20 amr=15 ...      position ratings 1-20 (20 = natural; GK SW DL DC DR DM ML MC MR AML AMC AMR ST WBL WBR)
  freeze | unfreeze <player>... | --squad game's own freeze flag
  heal <player>... | --squad              remove injuries, full condition and sharpness, no fatigue
  tactics <player>... | --squad           tactical familiarity to 100% in every area
                                          (--squad = first team; --club = every team of the club)
  staff-perfect [--exclude NAME]... [--freeze]
  staff-freeze | staff-unfreeze [--exclude NAME]...   (staff freeze is a candidate, see docs/verified.md)
  restore <snapshot.bin>                  put a player's attributes, personality, CA/PA, freeze back
  log [n]                                 last n edits (default 20)
  undo [n]                                revert the last n edits (same game session; else use restore)

A <player> is a name ("Yamal", "Marc Bernal") or uid:<number>. Several players: separate arguments.
Every write: identity check, snapshot (snapshots/<date>/), read back, entry in logs/edits.jsonl.
"""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves the script folder off sys.path
from fmlib import edits, fmmem, index, layout as L, paths

SAVES = os.path.join(paths.DATA, "saves.json")   # manager id -> save label


def save_label(idx):
    known = json.load(open(SAVES)) if os.path.exists(SAVES) else {}
    return known.get(str(idx.human.get("manager_id")), "unknown save")


def connect(write):
    g = fmmem.Game(writable=write)
    idx = index.load(g)
    edits.set_context(save=save_label(idx), club=idx.human.get("club_name"),
                      manager_id=idx.human.get("manager_id"), pid=g.pid)
    return g, g.module("game_plugin"), idx


def pick(idx, query):
    if query.startswith("uid:"):
        uid = int(query[4:])
        a, n, t = idx.players[uid]
        return uid, a, n
    hits = idx.find_players(query)
    own = [h for h in hits if h[3] in set(idx.human.get("teams", []))]
    if len(own) == 1 or (len(hits) == 1):
        uid, a, n, _ = (own or hits)[0]
        return uid, a, n
    if not hits:
        raise SystemExit(f"no player matches '{query}'")
    lines = "\n".join(f"  uid:{u}  {n}" for u, _a, n, _t in hits[:15])
    raise SystemExit(f"'{query}' matches {len(hits)} players; use a fuller name or uid:\n{lines}")


def targets(idx, args):
    if "--squad" in args or "--club" in args:
        return [(u, a, n) for u, a, n, _t in idx.squad(whole_club="--club" in args)]
    names = [a for a in args if not a.startswith("--") and "=" not in a]
    return [pick(idx, q) for q in names]


def excluded(args):
    return {args[i + 1] for i, a in enumerate(args) if a == "--exclude"}


def run_players(args, write, action, fn):
    g, base, idx = connect(write)
    total = 0
    chosen = targets(idx, args)
    many = len(chosen) > 1
    for uid, addr, name in chosen:
        e = edits.PlayerEdit(g, base, addr, uid, name)
        fn(e)
        if not e.writes:
            print(f"{name}: nothing to change")
            continue
        total += e.apply(write, action, quiet=many)
        if many:
            print(f"{name}: {len(e.writes)} changes")
    done(write, total)


def done(write, n):
    if write:
        print(f"wrote and verified {n} values. Press Continue in FM to refresh; the save keeps them once you save.")
    else:
        print(f"dry run: {n} values would change. Add --write to apply.")


def cmd_status(args, g=None, idx=None):
    g = g or fmmem.Game()
    idx = idx or index.load(g)
    h = idx.human
    print(f"game pid {g.pid}, plugin connected")
    print(f"save: {save_label(idx)}  |  manager {h.get('manager_name')} (id {h.get('manager_id')})  |  club {h.get('club_name')}")
    print(f"index: {len(idx.players)} players, {len(idx.staff())} staff at the club (built {idx.d['built']})")


def cmd_show(args):
    g, base, idx = connect(False)
    uid, addr, name = pick(idx, args[0])
    e = edits.PlayerEdit(g, base, addr, uid, name)
    r = e.raw
    print(f"{name}  uid {uid}  CA/PA {struct.unpack_from('<H', r, fmmem.CA)[0]}/{struct.unpack_from('<h', r, fmmem.PA)[0]}"
          f"  frozen: {'yes' if r[L.P_FREEZE_BYTE] & L.FREEZE_BIT else 'no'}")
    attrs = [(k, e.shown(o)) for k, o in fmmem.ENCODED.items() if k not in edits.GOALKEEPING or e.is_goalkeeper()]
    for i in range(0, len(attrs), 6):
        print("   " + "  ".join(f"{k} {v}" for k, v in attrs[i:i + 6]))
    print("   " + "  ".join(f"{k} {r[o]}" for k, o in fmmem.DIRECT.items()))
    print("   positions: " + "  ".join(f"{p} {v}" for p, v in e.positions().items() if v > 1))
    holder = struct.unpack_from("<Q", r, L.P_INJURY_HOLDER)[0]
    if holder:
        b, en = struct.unpack("<QQ", g.read(holder, 16))
        print(f"   injuries: {(en - b) // 8}")
    sh, jd, cd = struct.unpack_from("<HHH", r, L.P_SHARPNESS)
    print(f"   condition {cd / 100:.0f}%  sharpness {sh / 100:.0f}%  fatigue {struct.unpack('<h', struct.pack('<H', jd))[0]}")
    cells = e.tactical_cells()
    if cells:
        per = {}
        for label, _a, v, kind in cells:
            key = "roles" if kind == "role" else label.replace("Tactical ", "")
            per.setdefault(key, []).append((v & L.TACTICAL_MASK if kind == "cell" else v) // 100)
        print("   tactical familiarity, lowest per area: " + ", ".join(f"{a} {min(v)}%" for a, v in per.items()))


def cmd_set(args, write):
    g, base, idx = connect(write)
    uid, addr, name = pick(idx, args[0])
    e = edits.PlayerEdit(g, base, addr, uid, name)
    for a in args[1:]:
        if "=" in a:
            k, v = a.split("=", 1)
            if edits._key(k) not in edits.ATTR_KEYS:
                raise SystemExit(f"unknown attribute '{k}'")
            e.set_attr(k, int(v), raise_only="--raise-only" in args)
    if "--growth" in args:
        e.growth()
    done(write, e.apply(write, "set " + " ".join(a for a in args[1:] if "=" in a or a == "--growth")))


def cmd_position(args, write):
    g, base, idx = connect(write)
    uid, addr, name = pick(idx, args[0])
    e = edits.PlayerEdit(g, base, addr, uid, name)
    sets = [a for a in args[1:] if "=" in a]
    if not sets:
        raise SystemExit("give positions like st=20 amr=15")
    for a in sets:
        k, v = a.split("=", 1)
        try:
            e.set_position(k, int(v))
        except ValueError as err:
            raise SystemExit(str(err))
    done(write, e.apply(write, "position " + " ".join(sets)))


def cmd_staff(args, write, action):
    g, base, idx = connect(write)
    ex = excluded(args)
    total = 0
    for s in idx.staff():
        if s["name"] in ex:
            print(f"skip {s['name']}")
            continue
        e = edits.StaffEdit(g, base, s["addr"], s["id"], s["name"])
        if action == "staff-perfect":
            e.perfect()
            if "--freeze" in args:
                e.freeze(True)
        else:
            e.freeze(action == "staff-freeze")
        total += e.apply(write, action, quiet=True)
    print(f"{len(idx.staff()) - len(ex)} staff")
    done(write, total)


def cmd_restore(args, write):
    snap = open(args[0], "rb").read()
    uid = struct.unpack_from("<I", snap, fmmem.UID)[0]
    g, base, idx = connect(write)
    a, n, _t = idx.players[uid]
    e = edits.PlayerEdit(g, base, a, uid, n)
    for k, o in fmmem.ENCODED.items():
        e.plan(k, o, snap[o:o + 1])
    for k, o in fmmem.DIRECT.items():
        e.plan(k, o, snap[o:o + 1])
    e.plan("Current Ability", fmmem.CA, snap[fmmem.CA:fmmem.CA + 2])
    e.plan("Potential Ability", fmmem.PA, snap[fmmem.PA:fmmem.PA + 2])
    e.plan("Freeze", L.P_FREEZE_BYTE, snap[L.P_FREEZE_BYTE:L.P_FREEZE_BYTE + 1])
    done(write, e.apply(write, f"restore {os.path.basename(args[0])}"))


def cmd_undo(args, write):
    """Revert the last n logged edits (same game process only): each value goes back if it still holds what we wrote."""
    n = int(args[0]) if args else 1
    recs = [json.loads(x) for x in open(paths.EDIT_LOG).read().splitlines()][-n:]
    g = fmmem.Game(writable=write)
    reverted = 0
    for r in reversed(recs):
        if r.get("pid") != g.pid:
            print(f"skip {r['name']} ({r['action']}): made in another game session; use: fm.py restore <snapshot>")
            continue
        for c in r["changes"]:
            a, old, new = int(c["addr"], 16), bytes.fromhex(c["old"]), bytes.fromhex(c["new"])
            if g.read(a, len(new)) != new:
                print(f"   {r['name']} {c['field']}: changed since, left alone")
                continue
            if write:
                g.write(a, old)
            reverted += 1
        print(f"{'undone' if write else 'would undo'}: {r['name']} ({r['action']})")
        if write:
            with open(paths.EDIT_LOG, "a") as f:
                f.write(json.dumps({"time": edits.time.strftime("%Y-%m-%d %H:%M:%S"), "save": r.get("save"), "pid": g.pid,
                                    "action": f"undo of {r['time']} {r['action']}", "kind": r["kind"], "id": r["id"],
                                    "name": r["name"], "changes": []}, ensure_ascii=False) + "\n")
    done(write, reverted)


def cmd_log(args):
    n = int(args[0]) if args else 20
    if not os.path.exists(paths.EDIT_LOG):
        print("no edits logged yet")
        return
    for line in open(paths.EDIT_LOG).read().splitlines()[-n:]:
        r = json.loads(line)
        print(f"{r['time']}  [{r.get('save')}]  {r['name']}: {r['action']} ({len(r['changes'])} values)")


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "help"):
        print(__doc__)
        return
    cmd, args = sys.argv[1], sys.argv[2:]
    write = "--write" in args
    args = [a for a in args if a != "--write"]
    if cmd == "status":
        cmd_status(args)
    elif cmd == "index":
        g = fmmem.Game()
        cmd_status([], g, index.load(g, rebuild="--rebuild" in args))
    elif cmd == "find":
        g = fmmem.Game()
        idx = index.load(g)
        for u, _a, n, t in idx.find_players(" ".join(args))[:25]:
            print(f"uid:{u}  {n}{'   (your club)' if t in set(idx.human.get('teams', [])) else ''}")
    elif cmd == "squad":
        g = fmmem.Game()
        for u, _a, n, _t in index.load(g).squad(whole_club="--club" in args):
            print(f"uid:{u}  {n}")
    elif cmd == "staff":
        g = fmmem.Game()
        for s in index.load(g).staff():
            print(f"{s['id']}  {s['name']}")
    elif cmd == "show":
        cmd_show(args)
    elif cmd == "perfect":
        run_players(args, write, "perfect" + (" + freeze" if "--freeze" in args else ""),
                    lambda e: (e.perfect(), e.freeze(True) if "--freeze" in args else None))
    elif cmd in ("freeze", "unfreeze"):
        run_players(args, write, cmd, lambda e: e.freeze(cmd == "freeze"))
    elif cmd == "heal":
        run_players(args, write, "heal", lambda e: e.heal())
    elif cmd == "tactics":
        run_players(args, write, "tactical familiarity 100%", lambda e: e.tactical_max())
    elif cmd == "position":
        cmd_position(args, write)
    elif cmd == "set":
        cmd_set(args, write)
    elif cmd in ("staff-perfect", "staff-freeze", "staff-unfreeze"):
        cmd_staff(args, write, cmd)
    elif cmd == "restore":
        cmd_restore(args, write)
    elif cmd == "log":
        cmd_log(args)
    elif cmd == "undo":
        cmd_undo(args, write)
    else:
        raise SystemExit(f"unknown command '{cmd}'; see: fm.py help")


if __name__ == "__main__":
    main()

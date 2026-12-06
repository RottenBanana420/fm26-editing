# Recipes

> **Project on hiatus since 2026-12-06.** Kept as a record; see `docs/next-steps.md` before using it.

Everything runs from the project root: `.venv/bin/python -I fm.py <command>`. Dry run by default; `--write` applies. Players by name ("Yamal", "Marc Bernal", accents optional) or `uid:<n>`.

## fm.py
```sh
fm.py status                         # which save, club, manager; index size
fm.py find Araujo                    # uids, own club first
fm.py squad | squad --club | staff   # first team / every club team / club staff
fm.py show Yamal                     # attributes, CA/PA, freeze, injuries, fitness, tactical familiarity
fm.py perfect Yamal --freeze --write
fm.py set "Ronald Araujo" ca=180 pa=200 heading=18 marking=18 --growth --write
fm.py set Bernal passing=18 --raise-only --write   # only raises, never lowers
fm.py position Bardghji aml=20 st=18 --write   # position ratings 1-20
fm.py heal Bernal --write            # or: heal --squad
fm.py freeze Yamal --write           # unfreeze ...
fm.py tactics --squad --write        # tactic in use: 7 category bars + Position/Role entries to 100% (--club: B team and youth too)
fm.py staff-perfect --exclude "Joan Laporta" --freeze --write
fm.py log 10                         # recent edits
fm.py undo --write                   # last edit back (same game launch only)
fm.py restore snapshots/2026-12-04/player-<uid>-<time>.bin --write   # any launch
```
After a game restart the index rebuilds by itself (~15 s). `fm.py index --rebuild` forces it (e.g. after loading another save if a command reports a stale record).

## Manual searches (what fmlib/index.py does; for new object types)
Run in Python with `sys.path` at the project root: `from fmlib import fmmem, heap`.

### Player by name (~2–3 min)
Use the name FM shows. Search the last name or common name string, then follow pointers:
```python
import fmmem, heap
g = fmmem.Game(); base = g.module("game_plugin")
regs = heap.regions(g, base, base + 0x556C000)
s = heap.find_strings_fast(g, [b"Yamal"], regs)            # FM strings
e = heap.find_ptrs_fast(g, [x for v in s.values() for x in v], regs)   # name entries
h = heap.find_ptrs_fast(g, [x for v in e.values() for x in v], regs)   # fields holding entries
# candidate player = holder - 0x2A0 (last), - 0x2A8 (common), - 0x298 (first);
# keep the one whose qword at +0 == base + 0x5492830 and birth date / name match.
```
Faster, by vtable: `heap.find_ptrs_fast(g, [base + 0x5492830], regs, limit=10**7)` lists every player object (one pass); filter with `g.read_many` (32-byte reads) on DOB (+0x2D0) or UID (+0x394), then read names.

### Staff of a club
1. Club: from any of its players, `player+0x128` -> team, `team+0x30` -> club.
2. All staff objects: `heap.find_ptrs_fast(g, [base + 0x548CDC0], regs, limit=10**7)`.
3. Keep those where `staff+0x170` -> job, `job+0x10` -> team, `team+0x30` == club. Names: entries at +0x118/+0x120/+0x128.

## Fallback freezer (only if the game flag ever stops working)
`tools/freezer.py add <addr> [--perfect]` stores attribute bytes and CA/PA by UID in `data/freeze_list.json`; `nohup .venv/bin/python -I tools/freezer.py run 5 > logs/freezer.log 2>&1 &` after loading the save rewrites drift every 5 s (holds the plugin only briefly per tick). Restart it after loading a save. `freezer.py list` / `remove <uid>`.

## Old scripts
`tools/legacy/` (make_perfect, rebalance, staff_perfect, find_players, freeze) did the 2026-12-04 edits before fm.py existed; fm.py replaces them. Their edit history: `docs/main-save-log.md` (main save) and `docs/verified.md` test notes; snapshots in `snapshots/2026-12-04/`.

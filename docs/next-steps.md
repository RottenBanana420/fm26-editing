# Next steps (updated 2026-12-06)

## Status: on hiatus (since 2026-12-06)
The project is paused. FM26 was uninstalled from this Mac on 2026-12-06, together with its saves (the main playthrough and the test save), so the checks under "Waiting on the user" can no longer be done and are left as a record. Nothing is in progress.

### Resuming
1. Reinstall the game and note its build. If it is not 26.3.2+2329565, treat every offset in `verified.md` and `fmlib/layout.py` as a candidate until checked live again (the FM27 editor's `newbuild --layout macos` tool can rescan a build).
2. Clone the upstream editors into `sources/` and rebuild the plugin (README.md, "Setup").
3. Start a new test save before editing anything; the old save labels in `data/saves.json` no longer match any save.
4. Then pick up "Build next" below.

Read this first when the user says "continue" or asks what is next. Facts live in `verified.md`; edits to the main save in `main-save-log.md`.

## Waiting on the user (checks in the game; open when the project paused)
1. **Staff freeze**: after ~1 month in the main save, user sends a coach's profile (e.g. Marcus Sorg). Compare with `snapshots/2026-12-04/staff-20261204-090949/`. If the 56 staff kept all 20s, move staff+0x1FA bit 0x20 from candidate to verified.md; if not, use the freezer fallback for staff.
2. **Araujo and Bernal** (main save, not frozen): after a month, check how much the game trimmed them back to CA 180 and whether they are growing towards PA 200.
3. **Position/Role familiarity**: area 6 and role entries written 2026-12-04. User checks the two Position/Role bars; full → mark CONFIRMED in verified.md.
4. **Position ratings** (`fm.py position`): first in-game check of a write (e.g. Bardghji AML) on the player's Positions panel.

## Done
- Player/staff index per launch (`fmlib/index.py`, ~15 s, cached) and one CLI `fm.py` with snapshot, read-back, log, undo, restore (2026-12-04).
- `fm.py tactics` (7 category bars confirmed), `fm.py position` (2026-12-04).

## Build next (in order)
1. **Development preset**: `fm.py develop <name> --role <position>` raising role attributes like the Araujo/Bernal edits (today: `set ... --growth`).
2. **Role preset**: `fm.py role <player> <FM26 role>` raising that role's key attributes (FM26 role stars come from position rating + attributes). Needs the FM26 in/out-of-possession role catalog with key attributes (FM27 editor's RoleScores.cs is the old role list).
3. **Squad actions**: lift bans, morale (heal/fitness/tactics already take `--squad`).
4. **Moving players out** (test save first): transfer listing (verified), release, move between first team and Barcelona B; plan in candidates/transfers.md.
5. **Moving players in**: signings, loans, free agents; needs the game allocator (plugin op 14 RemoteCalloc) because squad lists are full.
6. **Happiness**: find the reasons/promises list (writing +0x264 alone is recomputed).
7. Later: clauses, nationalities, relations, team cohesion (see capabilities.md, FMLE26 table).
8. Optional: GUI on top of the same commands (user asked about it; not started).

## Rules for the main save
- Test new methods on the test save ("Kusai Hajuri - Barcelona") first.
- Back up `Main Save.fm` before the first edit of a session (copy while the game is closed or right after the user saves).
- Edit only what the user asks; fm.py logs every write in logs/edits.jsonl; also summarise it in main-save-log.md.

## Notes from the user (2026-12-04)
- Staff profiles show "Elite" for every attribute (the game shows bands, not numbers). Keep checking for any drop below Elite after a month.
- Bernal fit after heal: confirmed.

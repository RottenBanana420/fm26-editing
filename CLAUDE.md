# FM26 live editor (macOS)

**On hiatus since 2026-12-06.** FM26 is uninstalled and the project is paused. Do not start new work unless the user says they are resuming; then begin with `docs/next-steps.md` (the "Resuming" section) and expect the game build, and so the offsets, to have changed.

Edits Football Manager 26 on this Mac by reading and writing the running game's memory through an in-game plugin. The user asks for changes in plain words ("make X perfect", "give Barcelona £500m"); you find the records, show current values, write, and read back.

## Session start
1. Is the game running with the plugin? `ls $TMPDIR/fm27editor-*.sock` and `pgrep -x "Football Manager 26"`. If the socket is missing, the user saves and quits FM26, then you run `./launch-fm26-with-editor.sh` in the background (starts `/Applications/fm.app`, or `$FM_APP` if set) and the user loads the save.
2. `.venv/bin/python -I fm.py status` shows which save and club are loaded (save labels: `data/saves.json`, keyed by manager id). The first command of a game launch builds the index (~15 s, cached in `data/cache/`).
3. One plugin client at a time: run commands one after another, never two at once.

## Making a change
1. Use `fm.py` (commands: `fm.py help`; worked examples: `docs/recipes.md`). Run it without `--write` first and show the user the old -> new values.
2. Add `--write`. fm.py checks identity, snapshots the record to `snapshots/<date>/`, reads every value back and logs to `logs/edits.jsonl` (`fm.py log`, `fm.py undo`).
3. Tell the user: press Continue to refresh screens; changes reach the save file only when they save.
4. Main save: add the edit to `docs/main-save-log.md`.
5. Record anything newly proven in `docs/verified.md` at once, with its witness.

## Code layout
- `fm.py`: the CLI. New features = a method on `PlayerEdit`/`StaffEdit` in `fmlib/edits.py` + a command in `fm.py`.
- `fmlib/`: `fmmem.py` (plugin client, player attribute tables), `heap.py` (memory search), `layout.py` (every offset and vtable the code uses; only verified or labelled candidate), `index.py` (player/staff/team index), `edits.py` (plan, snapshot, write, read back, log), `paths.py`.
- `data/`: save labels, freeze list, index cache, per-save reference dumps (`test-save/`, `main-save/`). `snapshots/<date>/`: record bytes before each write. `logs/`: edit log, freezer logs. These three folders are local only (gitignored): they hold game data and personal play history.
- `tools/freezer.py`: fallback rewriter (the game flag makes it unnecessary for players). `tools/legacy/`: the old one-off scripts, kept for reference.

## Docs
- `docs/next-steps.md`: the plan: checks waiting on the user, what to build next, main-save rules. Read it first when resuming.
- `docs/verified.md`: the single source of truth for offsets, encodings, vtables, game behaviour. Read before any memory work.
- `docs/recipes.md`: fm.py examples, and the manual memory searches behind them.
- `docs/candidates/`: unverified offsets from research (player, club, freeze flag). Verify live before use, then move the row to `verified.md`.
- `docs/main-save-log.md` (local only, gitignored): every edit made to the main playthrough save (what, when, snapshots, backup).
- `docs/mods.md` (local only, gitignored): what is installed (data update, name-fix editor files, tactics, skins-folder test), why in-app mods (skin, lnc/dbc names fix) broke the game and were removed, archives and backups.
- `docs/capabilities.md`: feature checklist vs FMRTE, IGE, FMLE26 with our status (last section = roadmap).
- `sources/`: upstream editors (fm-editor = Windows FM26 offsets; Football-Manager-27-Editor = macOS method and FM27 Win/Mac offset pairs). Read-only references, local only (gitignored).

## Safety
- Save backups: `backups/`. Before risky work, back up the user's `.fm` save with the game closed.
- Before each write, check identity (vtable + ID) so a stale address never gets written.
- Saves (both deleted with the game on 2026-12-06; recorded for history): "Kusai Hajuri - Barcelona" = TEST save (free to experiment). The new career the user started on 2026-12-04 = MAIN playthrough: back up its .fm (game closed) before the first edit, and only edit it when asked.
- Never modify files inside fm.app: it breaks the code signature and the game will not start (see docs/mods.md, local only).

# FM26 editing (on hiatus)

**Status: on hiatus since 2026-12-06.** The game is no longer installed and nothing is being worked on. The code and notes are left as they were, in case I pick this up again.

This was a leisure project: a small command-line live editor for my own single-player Football Manager 26 career on macOS (Apple Silicon). It reads and writes the running game's memory through an in-game plugin. It is unfinished, it is not a product, and it is not maintained.

## Before you use any of this
- Every offset here was checked only on build **26.3.2+2329565** (macOS, Apple Silicon). Any other build will probably differ, and a wrong write can crash the game or damage a save. Back up your saves first.
- It is meant for offline single-player careers only. Do not use it in online or multiplayer modes.
- No game files, game data, save files or mod files are in this repository. You need your own legitimately purchased copy of the game.
- Not affiliated with or endorsed by Sports Interactive or SEGA. "Football Manager" is their trademark, used here only to say which game this works with.

## Layout
- `fm.py`: the command line (`fm.py help`). Dry run by default; `--write` applies, after a snapshot and with read-back.
- `fmlib/`: plugin client, memory search, offsets (`layout.py`), player/staff index, edit engine.
- `tools/`: a fallback attribute freezer and the older one-off scripts.
- `docs/`: `verified.md` (offsets checked against the live game), `candidates/` (unverified research), `recipes.md`, `capabilities.md`, `next-steps.md` (where it stopped).
- `CLAUDE.md`: working notes for the coding agent used during the project.

Kept on my machine only, not in the repository: snapshots of game records, edit logs, per-save data, save backups, mods and the upstream sources below.

## Setup (if resuming)
The in-game plugin is built from an upstream project that is not included here:
1. Clone [Jackhamerp24/Football-Manager-27-Editor](https://github.com/Jackhamerp24/Football-Manager-27-Editor) into `sources/`. Optionally clone [barak14/fm-editor](https://github.com/barak14/fm-editor) there as well, for reference.
2. `./build-plugin.sh`, then create `.venv` with numpy.
3. `./launch-fm26-with-editor.sh` starts the game with the plugin (set `FM_APP` if the app is not at `/Applications/fm.app`), load a save, then `.venv/bin/python -I fm.py status`.

## Credits and licence
The macOS memory-access method and many offsets come from two GPL-3.0 projects: Football-Manager-27-Editor (Jackhamerp24) and fm-editor (barak14). This repository is therefore also released under the GPL-3.0 (see `LICENSE`).

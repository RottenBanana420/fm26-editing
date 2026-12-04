# FM26 editing workspace

Game build on this Mac: 26.3.2+2329565 (Apple Silicon, launched from /Applications/fm.app).
Save folder: ~/Library/Application Support/Sports Interactive/Football Manager 26/games/

## sources/fm-editor  (barak14/fm-editor, GPL-3.0, Rust, downloaded 2026-12-04)
Live memory editor for FM24/26/27. Windows + Linux only.
Why kept: FM26 is its main target and it maps build 26.3.2+2329565, the same build as on this Mac.
Player/staff/club field offsets and value encodings: src/fields/, docs/fm26/memory-layout.md.

## sources/Football-Manager-27-Editor  (Jackhamerp24, GPL-3.0, C#/.NET 10, downloaded 2026-12-04)
Live memory editor for FM27 only, but it has a working macOS Apple Silicon backend:
- src/Fm27Editor.Core/Memory/       mach_vm read/write
- src/Fm27Editor.Core/Game/MacPluginSetup.cs   in-game dylib loaded via DYLD_INSERT_LIBRARIES (works with SIP on)
- src/Fm27Editor.Tools  `newbuild --layout macos`  scans a new game build for offsets
Why kept: it shows how to reach FM's memory on a Mac.

## Discarded
- jal-co/FMMLoader-26: a mod manager (graphics, editor data, skins), not a save editor. Use its release app if you want mods: https://github.com/justinlevinedotme/FMMLoader-26/releases/latest
- FmStudio26/FMStudio26: screenshots and a README only. No source code, no licence, Windows only.

## Working Mac editor
Setup: clone the two editors above into `sources/`, run `./build-plugin.sh`, and create `.venv` with numpy. `./launch-fm26-with-editor.sh` starts FM26 with the plugin; then `.venv/bin/python -I fm.py help`.
Start with CLAUDE.md (layout, rules), docs/next-steps.md (plan), docs/verified.md (proven offsets), docs/recipes.md (how-tos).

#!/bin/sh
# Start FM26 with the editor plugin loaded. Game files are not modified.
# Set FM_APP if the game is not at /Applications/fm.app.
plugin="$(cd "$(dirname "$0")" && pwd)/build/libfm26editor_plugin.dylib"
app="${FM_APP:-/Applications/fm.app}"
exec env DYLD_INSERT_LIBRARIES="$plugin" "$app/Contents/MacOS/Football Manager 26" "$@"

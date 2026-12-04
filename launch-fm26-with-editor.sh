#!/bin/sh
# Start FM26 with the editor plugin loaded. Game files are not modified.
plugin="$HOME/Projects/FM26-Editing/build/libfm26editor_plugin.dylib"
app="/Applications/fm.app"
exec env DYLD_INSERT_LIBRARIES="$plugin" "$app/Contents/MacOS/Football Manager 26" "$@"

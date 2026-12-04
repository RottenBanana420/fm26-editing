#!/bin/sh
# Build the in-game plugin that fm.py talks to (needs sources/Football-Manager-27-Editor, see README.md).
set -e
cd "$(dirname "$0")"
mkdir -p build
clang -O2 -arch arm64 -Wall -dynamiclib -DFM27_PLUGIN -o build/libfm26editor_plugin.dylib \
  sources/Football-Manager-27-Editor/src/Fm27Editor.Helper/fm27_helper.c
echo "built build/libfm26editor_plugin.dylib"

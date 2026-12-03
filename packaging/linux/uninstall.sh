#!/bin/sh
# Remove 3dOpenView for the current user: menu entry, file associations, program.
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
DEST="$DATA/3dopenview/app"
[ -x "$DEST/3dopenview" ] && "$DEST/3dopenview" --unregister-viewer
rm -rf "$DATA/3dopenview" "$HOME/.local/bin/3dopenview"
echo "3dOpenView removed. Your settings stay in ~/.config/T&C Technology (delete it to reset)."

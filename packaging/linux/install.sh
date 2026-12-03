#!/bin/sh
# Install 3dOpenView for the current user (no administrator rights needed).
#   ./install.sh            copy the program, add a menu entry, offer it for 3D files
#   ./install.sh --default  ... and make it the default viewer for 3D files
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
DEST="$DATA/3dopenview/app"
BIN="$HOME/.local/bin"
if [ ! -x "$HERE/3dopenview/3dopenview" ]; then
    echo "install.sh: run it from the unpacked 3dOpenView folder" >&2
    exit 1
fi
rm -rf "$DEST"
mkdir -p "$DEST" "$BIN"
cp -r "$HERE/3dopenview/." "$DEST/"
# a small launcher script (a copy, not a symbolic link)
cat > "$BIN/3dopenview" <<LAUNCH
#!/bin/sh
exec "$DEST/3dopenview" "\$@"
LAUNCH
chmod 755 "$BIN/3dopenview"
if [ "$1" = "--default" ]; then
    "$DEST/3dopenview" --register-viewer --set-default
else
    "$DEST/3dopenview" --register-viewer
fi
echo "Installed: $DEST"
echo "Start it from your applications menu (Graphics > 3dOpenView), or run: 3dopenview"
case ":$PATH:" in *":$BIN:"*) ;; *) echo "Note: $BIN is not on your PATH; the menu entry works anyway." ;; esac

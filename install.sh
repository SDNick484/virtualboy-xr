#!/bin/sh
# Installs virtualboy-xr into ~/.local/bin (no root, nothing else touched):
#
#   curl -fsSL https://raw.githubusercontent.com/SDNick484/virtualboy-xr/main/install.sh | sh
#
# Run it again to update. VIRTUALBOY_XR_DEST changes the directory, VIRTUALBOY_XR_URL the source.
set -eu

dest="${VIRTUALBOY_XR_DEST:-$HOME/.local/bin}"
url="${VIRTUALBOY_XR_URL:-https://raw.githubusercontent.com/SDNick484/virtualboy-xr/main/virtualboy-xr}"

command -v python3 >/dev/null 2>&1 || { echo "virtualboy-xr needs python3, which was not found" >&2; exit 1; }
command -v curl >/dev/null 2>&1 || { echo "this installer needs curl, which was not found" >&2; exit 1; }

mkdir -p "$dest"
tmp=$(mktemp "$dest/.virtualboy-xr.XXXXXX")
trap 'rm -f "$tmp"' EXIT

curl -fsSL "$url" -o "$tmp"
# Refuse a truncated or wrong download before it replaces a working copy.
python3 -c 'import ast, sys; ast.parse(open(sys.argv[1], encoding="utf-8").read())' "$tmp" \
    || { echo "the download is not the virtualboy-xr script; nothing was installed" >&2; exit 1; }
chmod 755 "$tmp"
mv -f "$tmp" "$dest/virtualboy-xr"
trap - EXIT

echo "installed $dest/virtualboy-xr"
case ":$PATH:" in
    *":$dest:"*) ;;
    *) echo "note: $dest is not on your PATH; run it as $dest/virtualboy-xr" ;;
esac
echo "start a game:            virtualboy-xr path/to/game.vb"
echo "add it to Steam instead: virtualboy-xr --steam-shortcut path/to/game.vb"

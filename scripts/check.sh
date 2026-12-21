#!/bin/sh
# Render stills and FAIL LOUDLY on any shader or page error.
#   check.sh <page.html> <times, comma separated, seconds> <prefix> [query]
# Writes stills/<prefix>_<t>.jpg, stills/<prefix>_grid.jpg and stills/<prefix>.log next to the page.
# A still can look fine while a material silently failed to compile, so the log is the test, not the picture.
HERE="$(cd "$(dirname "$0")" && pwd)"; PAGE="$1"; DIR="$(cd "$(dirname "$PAGE")" && pwd)"; mkdir -p "$DIR/stills"
node "$HERE/stills.mjs" "$PAGE" "$2" 1 "$3" "$4" > "$DIR/stills/$3.log" 2>&1
if grep -q "Shader Error\|pageerror\|ERROR:" "$DIR/stills/$3.log"; then echo "!!! PAGE/SHADER ERRORS:"; grep -m6 "ERROR:\|pageerror\|Material Type" "$DIR/stills/$3.log" | cut -c1-300; exit 1
else echo "no page or shader errors"; grep -c " ms" "$DIR/stills/$3.log"; fi

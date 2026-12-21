#!/bin/sh
# Tier-2 test: render a stretch of the film at preview quality (half size, 30 fps, 4 sub-samples) and run the
# flash and colour-pop tests on it. About 12 s of work per second of film on an 8 GB laptop.
#   ./preview_test.sh <page.html> <from seconds> <to seconds> [outDir]
# Run it over every calm stretch (holds, slow push-ins, the landmark ending) before showing a preview.
# Exits 1 if the page reported an error or a test found something. Frames stay in outDir for cropping and looking.
page="$1"; from="$2"; to="$3"; out="${4:-preview_test_${from}_${to}}"
here="$(cd "$(dirname "$0")" && pwd)"
node "$here/render_safe.mjs" "$page?scale=.5" "$out" --from="$from" --to="$to" --fps=30 --mink=4 > "$out.log" 2>&1 || { echo "render failed:"; tail -5 "$out.log"; exit 1; }
if grep -q "Shader Error\|page error\|pageerror\|stopping:" "$out.log"; then echo "!!! page or shader errors:"; grep -m6 "Error\|error\|stopping" "$out.log"; exit 1; fi
tail -1 "$out.log"
python3 "$here/flash_check.py" "$out" --fps=30

#!/bin/sh
# Draft-render one specimen and print it as the app will. Usage: proof.sh <id> [size] [samples]
# Writes $ATELIER_OUT/proof-<id>.png (whole and section side by side).
set -e
here=$(cd "$(dirname "$0")" && pwd); id=$1; size=${2:-520}; spp=${3:-8}
python "$here/build.py" "$id" --size "$size" --samples "$spp" 2>&1 | grep -v CUEW
aspect=$(python -c "import json;d=json.load(open('$ATELIER_OUT/$id-whole.json'));print(d['h']/d['w'])")
node "${PROOF_DIR:-$here}/shot.cjs" "$ATELIER_OUT" "[{\"u\":\"print.html?n=$id-whole&a=$aspect&cell=1.75\",\"o\":\"$ATELIER_OUT/$id-1.png\",\"h\":$(python -c "print(round(390*$aspect))")},{\"u\":\"print.html?n=$id-section&a=$aspect&cell=1.75\",\"o\":\"$ATELIER_OUT/$id-2.png\",\"h\":$(python -c "print(round(390*$aspect))")}]" 2>&1 | grep -v 'GL Driver' || true
convert "$ATELIER_OUT/$id-1.png" "$ATELIER_OUT/$id-2.png" +append -resize 1500x "$ATELIER_OUT/proof-$id.png" && echo "$ATELIER_OUT/proof-$id.png"

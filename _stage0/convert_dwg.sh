#!/bin/bash
# Casa Altinho — Stage 0 CAD conversion
# Batch-converts every source DWG to ASCII DXF (AutoCAD 2018) using the
# ODA File Converter, with the audit pass enabled.
#
# Prerequisite: ODA File Converter installed to /Applications.
#   https://www.opendesign.com/guestfiles/oda_file_converter
#
# Usage:  ./convert_dwg.sh
# Output: _stage0/dxf/*.dxf

set -euo pipefail

PROJECT="/Users/vijeethrao/Documents/Vishal/Projects/Casa Altinho"
INDIR="$PROJECT"
OUTDIR="$PROJECT/_stage0/dxf"

ODA=""
for candidate in \
  "/Applications/ODAFileConverter.app/Contents/MacOS/ODAFileConverter" \
  /Applications/ODAFileConverter*.app/Contents/MacOS/ODAFileConverter ; do
  if [ -x "$candidate" ]; then ODA="$candidate"; break; fi
done

if [ -z "$ODA" ]; then
  echo "ERROR: ODA File Converter not found in /Applications."
  echo "Download it from https://www.opendesign.com/guestfiles/oda_file_converter"
  exit 1
fi

echo "Using: $ODA"
mkdir -p "$OUTDIR"

# ODAFileConverter <in> <out> <outVer> <outType> <recurse> <audit> [filter]
#   outVer  ACAD2018  — modern, fully supported by ezdxf
#   outType DXF       — ASCII DXF
#   recurse 0         — top level only
#   audit   1         — run ODA's own repair pass
"$ODA" "$INDIR" "$OUTDIR" ACAD2018 DXF 0 1 "*.DWG"

echo
echo "=== Converted files ==="
ls -la "$OUTDIR"/*.dxf 2>/dev/null || { echo "No DXF produced — check ODA output above."; exit 1; }

echo
echo "=== Integrity check (these must all report EOF present) ==="
for f in "$OUTDIR"/*.dxf; do
  ents=$(grep -c '^ENTITIES' "$f" || true)
  eof=$(grep -c '^EOF' "$f" || true)
  printf "%-60s ENTITIES=%s EOF=%s\n" "$(basename "$f")" "$ents" "$eof"
done

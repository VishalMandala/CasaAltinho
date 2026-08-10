#!/bin/bash
# Ingest every model dropped under _vendor/ into the furniture library.
#
#   ./scripts/ingest.sh            # process everything new
#   ./scripts/ingest.sh --dry-run  # report only, write nothing
#
# No paths, no placeholders. Unzip each purchase into its own folder under
# _vendor/cgtrader/ or _vendor/3dsky/ and run this. The category is inferred from the
# folder name so a folder called "oatmeal-sectional-sofa" is sized as a sofa; rename
# the folder if it guesses wrong, or pass the category by hand to bl_ingest.py.

set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
ROOT="$(pwd)"
BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
DRY=""
[ "${1:-}" = "--dry-run" ] && DRY="--dry-run"

[ -x "$BLENDER" ] || { echo "Blender not found at $BLENDER"; exit 1; }

shopt -s nullglob
found=0; ok=0; failed=0

for dir in _vendor/*/*/; do
  dir="${dir%/}"
  name="$(basename "$dir")"
  # skip anything with no importable model inside
  if ! find "$dir" -type f \( -iname '*.glb' -o -iname '*.gltf' -o -iname '*.fbx' \
       -o -iname '*.obj' -o -iname '*.dae' -o -iname '*.blend' -o -iname '*.stl' \
       -o -iname '*.usd*' \) -print -quit | grep -q .; then
    if find "$dir" -type f -iname '*.max' -print -quit | grep -q .; then
      echo "SKIP  $name — only .max present; Blender cannot open 3ds Max scenes"
      failed=$((failed+1))
    fi
    continue
  fi
  found=$((found+1))

  # Explicit category from the fetcher wins; the slug heuristic is only a fallback
  # for models a human dropped in by hand.
  lower="$(echo "$name" | tr '[:upper:]' '[:lower:]')"
  if [ -f "$dir/.category" ]; then
    cat="$(tr -d '[:space:]' < "$dir/.category")"
    echo
    echo "=== $name  ->  $(echo "$lower" | sed -E 's/[^a-z0-9]+/_/g; s/^_+|_+$//g')  (category: $cat, declared)"
    asset="$(echo "$lower" | sed -E 's/[^a-z0-9]+/_/g; s/^_+|_+$//g')"
    if "$BLENDER" -b --python scripts/bl_ingest.py -- \
          --src "$ROOT/$dir" --name "$asset" --category "$cat" $DRY 2>&1 \
          | grep -E '^(SOURCE|IMPORTED|RAW|SCALE|ORIGIN|DECIMATE|WROTE|DRY RUN|\{)' ; then
      ok=$((ok+1))
    else
      echo "  FAILED — run bl_ingest.py directly on this folder to see the full error"
      failed=$((failed+1))
    fi
    continue
  fi
  case "$lower" in
    *sofa*|*sectional*|*couch*|*settee*)      cat=sofa ;;
    *armchair*|*lounge*|*barrel*|*bergere*)   cat=armchair ;;
    *stool*|*chair*)                          cat=chair ;;
    *bed*)                                    cat=bed ;;
    *nightstand*|*bedside*)                   cat=nightstand ;;
    *wardrobe*|*closet*|*armoire*)            cat=wardrobe ;;
    *coffee*)                                 cat=coffeetable ;;
    *table*|*desk*|*console*)                 cat=table ;;
    *cabinet*|*sideboard*|*credenza*|*tv*)    cat=cabinet ;;
    *lamp*|*chandelier*|*pendant*|*light*)    cat=lamp ;;
    *rug*|*carpet*)                           cat=rug ;;
    *plant*|*tree*|*palm*|*pot*)              cat=plant ;;
    *wc*|*toilet*|*basin*|*sink*|*shower*|*bath*|*vanity*) cat=sanitary ;;
    *)                                        cat=decor ;;
  esac

  # asset name: folder slug, lowercased, non-alphanumerics collapsed
  asset="$(echo "$lower" | sed -E 's/[^a-z0-9]+/_/g; s/^_+|_+$//g')"

  echo
  echo "=== $name  ->  $asset  (category: $cat)"
  if "$BLENDER" -b --python scripts/bl_ingest.py -- \
        --src "$ROOT/$dir" --name "$asset" --category "$cat" $DRY 2>&1 \
        | grep -E '^(SOURCE|IMPORTED|RAW|SCALE|ORIGIN|DECIMATE|WROTE|DRY RUN|\{)' ; then
    ok=$((ok+1))
  else
    echo "  FAILED — run bl_ingest.py directly on this folder to see the full error"
    failed=$((failed+1))
  fi
done

echo
echo "-----------------------------------------------------------"
if [ "$found" -eq 0 ] && [ "$failed" -eq 0 ]; then
  echo "Nothing to do. Unzip each model into its own folder, e.g."
  echo "   _vendor/cgtrader/oatmeal-sectional-sofa/"
  echo "then run this again."
else
  echo "processed $ok, failed/skipped $failed"
  [ -z "$DRY" ] && echo "library now: $(ls -1 web/public/models/furniture/*.glb 2>/dev/null | wc -l | tr -d ' ') models"
fi

#!/bin/sh
# Average every letter per book with Caslon's average.py (each book separately: the scans
# differ in scale, x-height 29-41 px). Sources: the Seville Coryciana for the base design;
# the two Vicenza books for Trissino's letters and the Vicenza alternates.
# Output: work/avg/<book>/avg_<id>.png + glyphs.json; "avg books done" in work/kraken/books.log
cd "$(dirname "$0")/.."
export CASLON_MAXPER=300
for b in ARes06407 epistoladeltriss00tris lasophonisbadelt00tris; do
  mkdir -p work/avg
  for d in work/seg_tri1/$b/*/; do [ -f "$d/instances.json" ] && cygpath -m "$PWD/$d"; done | sed 's#/$##' > work/avg/dirs_$b.txt
  # Vicenza: only Trissino's letters and the Vicenza alternates (11 min for 6 pages at 50 per
  # letter, so the whole alphabet three times over would take most of a day)
  if [ $b = ARes06407 ]; then unset CASLON_ONLY_CHARS; else export CASLON_ONLY_CHARS="εωΩzëçjvGpq ſt"; fi
  python -I -X utf8 lib/average.py work/avg/$b @work/avg/dirs_$b.txt > work/avg/$b.log 2>&1
done
echo "avg books done $(date)" >> work/kraken/books.log

#!/bin/sh
# The Vicenza books re-read with ligocr_tri1 (reads Trissino's ε ω Ω ç j z and the flicked e),
# reusing the line segmentation (_mc.xml), letters cut into work/seg_tri1, long letters
# re-cut by template (two passes), per-letter sheets. Rome books stay in work/seg_v6.
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
export ARRIGHI_SEG=seg_tri1
B="epistoladeltriss00tris lasophonisbadelt00tris"
$PY scripts/kraken_books.py --model=tri1 $B
for b in $B; do $PY scripts/seg_ocr.py $b tri1 > /dev/null; done
for b in $B; do $PY scripts/recut.py $b tri1 > /dev/null; $PY scripts/recut.py $b tri1 > work/seg_tri1/recut_$b.log; done
for b in $B; do $PY scripts/check_letters.py $b; done
$PY scripts/compare_letters.py $B 15 > /dev/null
echo "tri1 books done $(date)" >> work/kraken/books.log

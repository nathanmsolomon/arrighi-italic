#!/bin/sh
# The other Trissino 1529 books (same type as the Epistola and Sophonisba) read with
# ligocr_tri1 (Nov 5 late night, user's go-ahead): more impressions for the thin Vicenza sets
# (j Z k ki ç ' grave) and perhaps arabic figures (La poetica first: largest, a treatise).
# Kraken segments each page itself (no _mc.xml yet); then letters cut into work/seg_tri1 and
# long letters re-cut by template (two passes), as tri1_books.sh. Skips pages already read.
# Progress: work/kraken/books.log; "tri1 more done" at the end.
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
export ARRIGHI_SEG=seg_tri1
B="bsb10147661 bsb10147659 bsb10147660 dialogodeltrissi0000tris bub_gb_OdlUCTKVL7kC"
$PY scripts/kraken_books.py --model=tri1 $B
for b in $B; do $PY scripts/seg_ocr.py $b tri1 > /dev/null; done
for b in $B; do $PY scripts/recut.py $b tri1 > /dev/null; $PY scripts/recut.py $b tri1 > work/seg_tri1/recut_$b.log; done
echo "tri1 more done $(date)" >> work/kraken/books.log

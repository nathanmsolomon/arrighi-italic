#!/bin/sh
# Queued behind tri1_more.sh (Nov 7): wait for "tri1 more done" in work/kraken/books.log, then
# read the books below the same way (tri1 OCR, seg_ocr, recut twice). Add books to B as they come.
# Progress: work/kraken/books.log; "tri1 after done" at the end.
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
export ARRIGHI_SEG=seg_tri1
# Dante, De la volgare eloquenzia, Vicenza: Janiculo 1529 (BSB, 52 pp); Ferreri, Hymni novi,
# Rome: Arrighi & Lautizio 1525 (BNC Roma, Google, 294 images; added Nov 7)
B="bsb10197819 bub_gb_uPTrwTBLIWwC"
until grep -q "tri1 more done" work/kraken/books.log; do sleep 300; done
$PY scripts/kraken_books.py --model=tri1 $B
for b in $B; do $PY scripts/seg_ocr.py $b tri1 > /dev/null; done
for b in $B; do $PY scripts/recut.py $b tri1 > /dev/null; $PY scripts/recut.py $b tri1 > work/seg_tri1/recut_$b.log; done
echo "tri1 after done $(date)" >> work/kraken/books.log

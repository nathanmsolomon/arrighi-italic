#!/bin/sh
# Nov 10: the user's new sources in the first italic. Downloads first (fetch_books.py skips what is
# there), THEN reads, so no book is read half-downloaded (Ferreri was, Nov 7: 205 of 294 pages).
# Ferreri's remaining pages; Il Polito (Rome 1525) and the Lyon Rime (Vicenza 1529) unpacked from
# the user's Google PDFs by pdf_pages.py; three BSB 1529 copies. tri1 OCR, seg_ocr, recut twice.
# Not here: Vida 1527 (a later, smaller italic) and Dorico's 1532 Calvo (type not identified yet).
# Progress: work/kraken/books.log; "tri1 nov10 done" at the end.
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
export ARRIGHI_SEG=seg_tri1
$PY scripts/fetch_books.py > work/fetch_nov10.log 2>&1
B="bub_gb_uPTrwTBLIWwC polito1525_google rime1529_lyon_google bsb10148100 bsb10166133 bsb10314362"
$PY scripts/kraken_books.py --model=tri1 $B
for b in $B; do $PY scripts/seg_ocr.py $b tri1 > /dev/null; done
for b in $B; do $PY scripts/recut.py $b tri1 > /dev/null; $PY scripts/recut.py $b tri1 > work/seg_tri1/recut_$b.log; done
echo "tri1 nov10 done $(date)" >> work/kraken/books.log

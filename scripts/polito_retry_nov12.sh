#!/bin/sh
# Nov 12: Il Polito pages n0029-n0073 failed tri1 OCR in the Nov 11 01:47 reboot; their
# <page>.tri1.fail markers made the restarted tri1_nov10.sh skip them (71 of 116 pages read).
# Clears the markers, reads them, cuts them (seg_ocr skips pages already cut), recuts the book.
# Rerun-safe. Progress in work/kraken/books.log, "polito retry done" at the end.
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
export ARRIGHI_SEG=seg_tri1
b=polito1525_google
rm -f work/kraken/$b/*.tri1.fail
$PY scripts/kraken_books.py --model=tri1 $b
$PY scripts/seg_ocr.py $b tri1 > /dev/null
$PY scripts/recut.py $b tri1 > /dev/null; $PY scripts/recut.py $b tri1 > work/seg_tri1/recut_$b.log
echo "polito retry done $(ls work/kraken/$b/*_tri1.xml | wc -l) pages read $(date)" >> work/kraken/books.log

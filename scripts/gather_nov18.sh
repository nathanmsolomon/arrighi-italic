#!/bin/sh
# Nov 18 (user: "finish gathering materials"; downloads approved): four more first-italic books.
#   Rome 1524 (Turin OPAL colour scans, on IA): SophonisbaTrissinoOpal (Sophonisba, Sept 1524, Arrighi
#   alone) and image230corrMiscellaneaOpal (Epistola de le lettere, 1524): Rome type WITH ε ω.
#   Vicenza 1529: bsb10166132, bsb10314363 (2nd and 3rd BSB Sophonisba copies).
# fetch -> tri1 OCR -> seg_ocr -> recut x2 -> new_books_nov18.sh (average, same-type check, scale to
# Rome, report). Rerun-safe (each step skips finished work). "gather nov18 done" in books.log.
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
export ARRIGHI_SEG=seg_tri1
$PY scripts/fetch_books.py > work/fetch_nov18.log 2>&1
B="SophonisbaTrissinoOpal image230corrMiscellaneaOpal bsb10166132 bsb10314363"
$PY scripts/kraken_books.py --model=tri1 $B
for b in $B; do [ -f work/seg_tri1/recut_$b.log ] || $PY scripts/seg_ocr.py $b tri1 > /dev/null; done
for b in $B; do [ -f work/seg_tri1/recut_$b.log ] || { $PY scripts/recut.py $b tri1 > /dev/null; $PY scripts/recut.py $b tri1 > work/seg_tri1/recut_$b.log; }; done
sh scripts/new_books_nov18.sh > work/avg/new2_run.log 2>&1
echo "gather nov18 done $(date)" >> work/kraken/books.log

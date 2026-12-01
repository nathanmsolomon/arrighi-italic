#!/bin/sh
# Controls for the fount comparison (queued Nov 3): waits for the whole-book OCR to finish,
# then reads every 4th page of a second Coryciana copy (BNC Roma, Google) and of Janiculo's
# Sophonisba, segments them, and compares: same edition (two copies), same printer (two
# Vicenza books) and across (Rome 1524 vs Vicenza 1529). Report: work/seg/CONTROLS.md
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
until grep -q "all books finished" work/kraken/books.log 2>/dev/null; do sleep 600; done
$PY scripts/kraken_books.py --every=4 bub_gb_jgQWxZ0d7gYC lasophonisbadelt00tris
for b in ARes06407 epistoladeltriss00tris ita-bnc-mag-00000616-001 bub_gb_jgQWxZ0d7gYC lasophonisbadelt00tris; do $PY scripts/seg_ocr.py $b > /dev/null; done
$PY scripts/check_letters.py ARes06407; $PY scripts/check_letters.py epistoladeltriss00tris
for pair in "ARes06407 bub_gb_jgQWxZ0d7gYC" "epistoladeltriss00tris lasophonisbadelt00tris" "ARes06407 epistoladeltriss00tris" "bub_gb_jgQWxZ0d7gYC lasophonisbadelt00tris" "ARes06407 ita-bnc-mag-00000616-001"; do
  set -- $pair; $PY scripts/compare_letters.py $1 $2 15 > /dev/null
done
{
  echo "# Fount comparison with controls"; echo
  echo "Median skeleton distance between the books' letters (px in a 64-px window) against each book's two halves."; echo
  echo "| Pair | What it tests | Result |"; echo "|---|---|---|"
  for row in "ARes06407 bub_gb_jgQWxZ0d7gYC|same edition, two copies (Rome 1524)" "epistoladeltriss00tris lasophonisbadelt00tris|same printer, two books (Vicenza 1529)" "ARes06407 epistoladeltriss00tris|Rome 1524 vs Vicenza 1529 (best scans)" "bub_gb_jgQWxZ0d7gYC lasophonisbadelt00tris|Rome 1524 vs Vicenza 1529 (second pair)" "ARes06407 ita-bnc-mag-00000616-001|first italic vs the 1526 type"; do
    pair=${row%%|*}; what=${row#*|}; set -- $pair
    echo "| $1 / $2 | $what | $(tail -1 work/seg/compare_$1_$2.md) |"
  done
} > work/seg/CONTROLS.md
echo "controls done $(date)" >> work/kraken/books.log

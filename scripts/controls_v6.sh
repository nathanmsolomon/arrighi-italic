#!/bin/sh
# The controls again with ligocr_v6 (current Ligature OCR model from Nov 4): reads every page
# controls.sh read, reusing its line segmentation (_mc.xml), segments into work/seg_v6 and
# writes work/seg_v6/CONTROLS.md, so v5 (work/seg) and v6 results sit side by side.
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
export ARRIGHI_SEG=seg_v6
$PY scripts/kraken_books.py --model=v6 ARes06407 epistoladeltriss00tris ita-bnc-mag-00000616-001
$PY scripts/kraken_books.py --model=v6 --every=4 bub_gb_jgQWxZ0d7gYC lasophonisbadelt00tris
for b in ARes06407 epistoladeltriss00tris ita-bnc-mag-00000616-001 bub_gb_jgQWxZ0d7gYC lasophonisbadelt00tris; do $PY scripts/seg_ocr.py $b v6 > /dev/null; done
$PY scripts/check_letters.py ARes06407; $PY scripts/check_letters.py epistoladeltriss00tris
for pair in "ARes06407 bub_gb_jgQWxZ0d7gYC" "epistoladeltriss00tris lasophonisbadelt00tris" "ARes06407 epistoladeltriss00tris" "bub_gb_jgQWxZ0d7gYC lasophonisbadelt00tris" "ARes06407 ita-bnc-mag-00000616-001"; do
  set -- $pair; $PY scripts/compare_letters.py $1 $2 15 > /dev/null
done
{
  echo "# Fount comparison with controls (ligocr_v6)"; echo
  echo "Median skeleton distance between the books' letters (px in a 64-px window) against each book's two halves."; echo
  echo "| Pair | What it tests | Result |"; echo "|---|---|---|"
  for row in "ARes06407 bub_gb_jgQWxZ0d7gYC|same edition, two copies (Rome 1524)" "epistoladeltriss00tris lasophonisbadelt00tris|same printer, two books (Vicenza 1529)" "ARes06407 epistoladeltriss00tris|Rome 1524 vs Vicenza 1529 (best scans)" "bub_gb_jgQWxZ0d7gYC lasophonisbadelt00tris|Rome 1524 vs Vicenza 1529 (second pair)" "ARes06407 ita-bnc-mag-00000616-001|first italic vs the 1526 type"; do
    pair=${row%%|*}; what=${row#*|}; set -- $pair
    echo "| $1 / $2 | $what | $(tail -1 work/seg_v6/compare_$1_$2.md) |"
  done
  echo; echo "Letter consistency:"; echo
  for b in ARes06407 epistoladeltriss00tris; do sed -n 3p work/seg_v6/${b}_check.md | sed "s/^/- $b: /"; done
} > work/seg_v6/CONTROLS.md
echo "controls v6 done $(date)" >> work/kraken/books.log

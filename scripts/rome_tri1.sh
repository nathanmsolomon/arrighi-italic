#!/bin/sh
# Rome books re-read with ligocr_tri1 (v6 read italic l as ſ), into work/seg_tri1 beside the
# Vicenza books; the Epistola re-cut with the Sophonisba ſ as template (its own ſ set was too
# mixed); then the design sheet and the controls on tri1 letters.
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
export ARRIGHI_SEG=seg_tri1
R="ARes06407 bub_gb_jgQWxZ0d7gYC"
$PY scripts/kraken_books.py --model=tri1 $R
for b in $R; do $PY scripts/seg_ocr.py $b tri1 > /dev/null; done
for b in $R; do $PY scripts/recut.py $b tri1 > /dev/null; $PY scripts/recut.py $b tri1 > work/seg_tri1/recut_$b.log; done
# Epistola: fresh cut, then ſ-family templates from Sophonisba
$PY scripts/seg_ocr.py epistoladeltriss00tris tri1 > /dev/null
export RECUT_FROM="lasophonisbadelt00tris:ſ,ſſ"
$PY scripts/recut.py epistoladeltriss00tris tri1 > /dev/null
$PY scripts/recut.py epistoladeltriss00tris tri1 > work/seg_tri1/recut_epistoladeltriss00tris.log
unset RECUT_FROM
for b in $R epistoladeltriss00tris; do $PY scripts/check_letters.py $b; done
$PY scripts/tri1_sheet.py
$PY scripts/design_sheet.py
for pair in "ARes06407 bub_gb_jgQWxZ0d7gYC" "ARes06407 epistoladeltriss00tris" "bub_gb_jgQWxZ0d7gYC lasophonisbadelt00tris"; do
  set -- $pair; $PY scripts/compare_letters.py $1 $2 15 > /dev/null
done
echo "rome tri1 done $(date)" >> work/kraken/books.log

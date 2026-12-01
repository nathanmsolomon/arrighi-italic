#!/bin/sh
# Nov 10: Trissino's capital U (the Ʊ form, which tri1 reads as U) on the page ink, seeded from the
# impressions seg_ocr cut as "U", in the Coryciana (Rome base) and the two Getty Vicenza books.
# Output: work/seg_extra/<book>/ (label Ʊ), review find_01B1.png; "find U done" in books.log.
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
export ARRIGHI_SEG=seg_tri1
$PY scripts/find_sort.py ARes06407 Ʊ n0062:268:442 n0219:357:1533 --min=0.8 > work/seg_extra/find_U_ARes06407.log 2>&1
$PY scripts/find_sort.py epistoladeltriss00tris Ʊ n0117:1811:181 --min=0.8 > work/seg_extra/find_U_epistola.log 2>&1
$PY scripts/find_sort.py lasophonisbadelt00tris Ʊ n0013:801:980 n0080:293:461 --min=0.8 > work/seg_extra/find_U_sophonisba.log 2>&1
echo "find U done $(date)" >> work/kraken/books.log

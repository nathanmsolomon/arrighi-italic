#!/bin/sh
# Nov 18 (user: the later-italic font comes from Collenuccio 1526): Arrighi's later, larger italic.
#   ita-bnc-mag-00000616-001  Collenuccio, Apologi IIII, [Rome: Vicentino] 1526 (BNCF, 600 ppi)
#   bub_gb_G3dxaF66GIkC       Collenuccio, Specchio di Esopo, 1526 (Google, ~300 ppi), same type by eye
# v6 OCR (general model: no Trissino letters here) -> seg_ocr into work/seg_1526 -> filter_margin
# (the Apologi's marginal notes are a smaller size) -> recut x2 -> filter_margin again -> average
# each book (CASLON_BELOW=0.55) into work/avg/later1526/<book> -> Specchio scaled onto the Apologi's
# canvas. Rerun-safe. "later 1526 v2 done" in work/kraken/books.log. Spacing + build: by hand after.
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
CAS=lib
export ARRIGHI_SEG=seg_1526
B="ita-bnc-mag-00000616-001 bub_gb_G3dxaF66GIkC"
BASE=ita-bnc-mag-00000616-001; OTHER=bub_gb_G3dxaF66GIkC
A=work/avg/later1526; mkdir -p $A
$PY scripts/kraken_books.py --model=v6 $B
for b in $B; do
  [ -f work/seg_1526/recut_$b.log ] && continue
  $PY scripts/seg_ocr.py $b v6 > /dev/null
  $PY scripts/filter_margin.py $b
  $PY scripts/recut.py $b v6 > /dev/null; $PY scripts/recut.py $b v6 > work/seg_1526/recut_$b.tmp
  $PY scripts/filter_margin.py $b
  mv work/seg_1526/recut_$b.tmp work/seg_1526/recut_$b.log
done
for b in $B; do
  [ -f $A/$b/glyphs.json ] && continue
  # Nov 19: cuts off their own line (one Apologi "ſi" was nearly the whole page) blew up
  # average.py's shared canvas -> out of memory. Moved aside, not deleted (rerun-safe).
  $PY scripts/drop_oversize.py $b
  ls -d "$PWD"/work/seg_1526/$b/n* > $A/dirs_$b.txt
  CASLON_BELOW=0.55 CASLON_MAXPER=300 $PY "$CAS/average.py" $A/$b @$A/dirs_$b.txt > $A/$b.log 2>&1
  tail -n 2 $A/$b.log
done
SCALE_FIT_RANGE=0.8,3.0 $PY scripts/scale_avg.py fit $A/$BASE $A/$OTHER "n,m,u,o,a,e,c,i,r,t" > $A/fit_$OTHER.txt 2>&1
s=$(grep "best scale" $A/fit_$OTHER.txt | awk '{print $4}' | sort -n | awk '{a[NR]=$1} END {print a[int((NR+1)/2)]}')
echo "$OTHER scale $s"
rm -rf $A/${OTHER}_on_base
[ -n "$s" ] && $PY scripts/scale_avg.py make $A/$BASE $A/$OTHER $A/${OTHER}_on_base $s | tail -n 3
$PY scripts/compare_letters.py $BASE $OTHER > $A/compare.txt 2>&1
# Nov 19: the Nov 18 run wrote "later 1526 done" although the Apologi average had crashed;
# the marker is now v2 and written only when both averages and the scaled Specchio exist.
if [ -f $A/$BASE/glyphs.json ] && [ -f $A/$OTHER/glyphs.json ] && [ -n "$s" ]; then
  echo "later 1526 v2 done $(date)" >> work/kraken/books.log
else
  echo "later 1526 v2 FAILED $(date): see work/later_1526.log" >> work/kraken/books.log
fi

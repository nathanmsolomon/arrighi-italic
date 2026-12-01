#!/bin/sh
# Nov 11: Trissino/Arrighi tt and gg ligature sorts, end to end, then the pilot rebuild.
# find_sort.py now records each cut's box from the ink inside its mask (with --close the gg's
# hairline tail loops were outside the closed piece's box and the averager cropped them off), so
# all three cuts are redone. tt from Rome (base design), gg from the Epistola (Rome has 1 gg).
# Progress: work/lig_nov11.log; "lig nov11 done" in work/kraken/books.log at the end.
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
CAS=lib
export ARRIGHI_SEG=seg_tri1
E=epistoladeltriss00tris
step() { echo "== $(date '+%H:%M') $*"; }

step cut Rome tt
$PY scripts/find_sort.py ARes06407 tt n0005:1334:1361 n0088:665:845 n0090:552:1330 n0014:1402:1728 --min=0.86
step cut Epistola tt
$PY scripts/find_sort.py $E tt n0031:1423:1512 n0037:2493:1340 n0046:1702:3307
step cut Epistola gg
$PY scripts/find_sort.py $E gg n0030:488:3007 n0031:2696:780 n0035:2379:3421 --close=3 --min=0.75
for b in ARes06407 $E; do
  ls -d work/seg_extra/$b/n* | sed "s#^#$PWD/#" > work/avg/dirs_${b}_lig.txt
  $PY scripts/sheet_cuts.py $b tt work/seg_extra/$b/tt_review.png 100
done
$PY scripts/sheet_cuts.py $E gg work/seg_extra/$E/gg_review.png 60

step average
rm -rf work/avg/ARes06407_lig work/avg/${E}_lig work/avg/ARes06407_lig_rome work/avg/${E}_lig_rome
CASLON_MAXPER=300 CASLON_ONLY_CHARS="tt" $PY "$CAS/average.py" work/avg/ARes06407_lig @work/avg/dirs_ARes06407_lig.txt > work/avg/ARes06407_lig.log 2>&1
CASLON_MAXPER=300 CASLON_ONLY_CHARS="ttgg" $PY "$CAS/average.py" work/avg/${E}_lig @work/avg/dirs_${E}_lig.txt > work/avg/${E}_lig.log 2>&1
tail -n 3 work/avg/ARes06407_lig.log work/avg/${E}_lig.log

step scale + sides
$PY scripts/scale_avg.py make work/avg/ARes06407 work/avg/ARes06407_lig work/avg/ARes06407_lig_rome 1.0 tt
$PY scripts/scale_avg.py make work/avg/ARes06407 work/avg/${E}_lig work/avg/${E}_lig_rome 0.836 tt,gg
$PY scripts/lig_sides.py work/avg/ARes06407_lig_rome work/avg/ARes06407_pilot tt
$PY scripts/lig_sides.py work/avg/${E}_lig_rome work/avg/ARes06407_pilot gg tt
$PY scripts/source_sheet.py work/vicenza/tt_gg_sources.png "tt,gg,g" work/avg/ARes06407_lig_rome work/avg/${E}_lig_rome work/avg/ARes06407_pilot

step build
$PY scripts/build.py work/avg/ARes06407_pilot fonts/Arrighi1524-Italic.otf --vicenza=work/vicenza/sources.json > work/build_nov11.log 2>&1
tail -n 5 work/build_nov11.log
$PY "$CAS/make_ttf.py" fonts/pilot fonts/Arrighi1524-Italic.otf

step proofs
F=fonts/Arrighi1524-Italic.otf
for p in n0050 n0150 n0230; do $PY scripts/proof.py $F ARes06407 $p work/proof/$p.png; done
$PY scripts/proof.py $F $E n0065 work/proof/epistola_n0065_ss03.png --pitch=123.44 --features=ss03
$PY scripts/proof.py $F lasophonisbadelt00tris n0036 work/proof/sophonisba_n0036_ss03.png --pitch=87.9 --features=ss03
echo "lig nov11 done $(date)" >> work/kraken/books.log
step done

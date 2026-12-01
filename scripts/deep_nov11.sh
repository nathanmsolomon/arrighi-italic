#!/bin/sh
# Nov 11: the averager (Caslon average.py) zeroes ink more than 0.36 x line pitch below the
# baseline (the next line's ascenders, set solid). That is ~37 px at Rome scale in all three
# books, and every descender in the pilot ends within a few px of it; the gg's tail loops (~0.43
# pitch) were cut off flat. Now CASLON_BELOW sets the clip.
# 1. gg re-averaged with CASLON_BELOW=0.6 (find_sort cuts are masked to their own ink, so no
#    neighbour line gets in), scaled, sides, pilot rebuilt + make_ttf + proofs.
# 2. DIAGNOSTIC, nothing built from it: the descender letters of each book re-averaged with
#    CASLON_BELOW=0.55 into work/avg/deep/, scaled to Rome, and compared with the current
#    averages: work/avg/deep/descenders.png (sheet) and depth.txt (lowest ink row, Rome px below
#    the baseline, current vs deep). seg_tri1 cuts are NOT masked, so a deep average may show a
#    faint ghost of the next line's ascenders: read the sheet, not just the numbers.
# Log work/deep_nov11.log; "deep nov11 done" in work/kraken/books.log.
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
CAS=lib
E=epistoladeltriss00tris; S=lasophonisbadelt00tris
step() { echo "== $(date '+%H:%M') $*"; }

step gg deep
rm -rf work/avg/${E}_lig work/avg/${E}_lig_rome
CASLON_BELOW=0.6 CASLON_MAXPER=300 CASLON_ONLY_CHARS="ttgg" $PY "$CAS/average.py" work/avg/${E}_lig @work/avg/dirs_${E}_lig.txt > work/avg/${E}_lig.log 2>&1
tail -n 2 work/avg/${E}_lig.log
$PY scripts/scale_avg.py make work/avg/ARes06407 work/avg/${E}_lig work/avg/${E}_lig_rome 0.836 tt,gg
$PY scripts/lig_sides.py work/avg/${E}_lig_rome work/avg/ARes06407_pilot gg tt
$PY scripts/source_sheet.py work/vicenza/tt_gg_sources.png "tt,gg,g" work/avg/ARes06407_lig_rome work/avg/${E}_lig_rome work/avg/ARes06407_pilot

step build
$PY scripts/build.py work/avg/ARes06407_pilot fonts/Arrighi1524-Italic.otf --vicenza=work/vicenza/sources.json > work/build_nov11.log 2>&1
tail -n 2 work/build_nov11.log
$PY "$CAS/make_ttf.py" fonts/pilot fonts/Arrighi1524-Italic.otf
F=fonts/Arrighi1524-Italic.otf
for p in n0050 n0150 n0230; do $PY scripts/proof.py $F ARes06407 $p work/proof/$p.png; done
$PY scripts/proof.py $F $E n0065 work/proof/epistola_n0065_ss03.png --pitch=123.44 --features=ss03
$PY scripts/proof.py $F $S n0036 work/proof/sophonisba_n0036_ss03.png --pitch=87.9 --features=ss03

step descender diagnostic
mkdir -p work/avg/deep
export CASLON_BELOW=0.55 CASLON_MAXPER=300
CASLON_ONLY_CHARS="gpqyfſj" $PY "$CAS/average.py" work/avg/deep/ARes06407 @work/avg/dirs_ARes06407.txt > work/avg/deep/ARes06407.log 2>&1
CASLON_ONLY_CHARS="gpqſj" $PY "$CAS/average.py" work/avg/deep/$E @work/avg/dirs_$E.txt > work/avg/deep/$E.log 2>&1
CASLON_ONLY_CHARS="gpqſj" $PY "$CAS/average.py" work/avg/deep/$S @work/avg/dirs_$S.txt > work/avg/deep/$S.log 2>&1
unset CASLON_BELOW
$PY scripts/scale_avg.py make work/avg/ARes06407 work/avg/deep/ARes06407 work/avg/deep/ARes06407_rome 1.0
$PY scripts/scale_avg.py make work/avg/ARes06407 work/avg/deep/$E work/avg/deep/${E}_rome 0.836
$PY scripts/scale_avg.py make work/avg/ARes06407 work/avg/deep/$S work/avg/deep/${S}_rome 1.174
$PY scripts/source_sheet.py work/avg/deep/descenders.png "g,p,q,y,f,ſ,j" work/avg/ARes06407_pilot work/avg/deep/ARes06407_rome \
  work/avg/${E}_rome work/avg/deep/${E}_rome work/avg/${S}_rome work/avg/deep/${S}_rome
$PY scripts/depth_report.py work/avg/deep/depth.txt "g,p,q,y,f,ſ,j" work/avg/ARes06407_pilot work/avg/deep/ARes06407_rome \
  work/avg/${E}_rome work/avg/deep/${E}_rome work/avg/${S}_rome work/avg/deep/${S}_rome
cat work/avg/deep/depth.txt
echo "deep nov11 done $(date)" >> work/kraken/books.log
step done

#!/bin/sh
# Nov 11 (user: no fabricated characters): the accented vowels as whole sorts, cut from the page
# (cut_accented.py), instead of a vowel + a separately cut grave composed in build.py.
# cut (both Vicenza books) -> average the Epistola's (the other Vicenza characters' source) ->
# scale to Rome -> sides (accent_sides.py: the plain vowel's; under 5 impressions = left out).
# Does NOT build the font. Log work/accent_nov11.log; "accent nov11 done" in work/kraken/books.log.
# Rerun-safe: it starts by removing its own outputs.
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
CAS=lib
E=epistoladeltriss00tris; S=lasophonisbadelt00tris
step() { echo "== $(date '+%H:%M') $*"; }

step cut
rm -rf work/seg_accent work/avg/${E}_accent work/avg/${E}_accent_rome
$PY scripts/cut_accented.py $E | tail -n 1
$PY scripts/cut_accented.py $S | tail -n 1
ls -d work/seg_accent/$E/n* | sed "s#^#$PWD/#" > work/avg/dirs_${E}_accent.txt

step average
CASLON_MAXPER=1000 CASLON_ONLY_CHARS="àèìòùὲὼ" $PY "$CAS/average.py" work/avg/${E}_accent @work/avg/dirs_${E}_accent.txt > work/avg/${E}_accent.log 2>&1
tail -n 3 work/avg/${E}_accent.log

step scale + sides
$PY scripts/scale_avg.py make work/avg/ARes06407 work/avg/${E}_accent work/avg/${E}_accent_rome 0.836
$PY scripts/accent_sides.py work/avg/${E}_accent_rome work/avg/ARes06407_pilot,work/avg/${E}_rome
echo "accent nov11 done $(date)" >> work/kraken/books.log
step done

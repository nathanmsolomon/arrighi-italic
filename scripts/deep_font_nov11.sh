#!/bin/sh
# Nov 11 (user's go-ahead): the font's descender letters re-averaged with CASLON_BELOW=0.55 (the
# averager's old 0.36-pitch clip cut every descender ~1-4 Rome px short; diagnostic in
# work/avg/deep/depth.txt). Rerun-safe: averages are skipped when their glyphs.json exists, the
# rest is recomputed from them. Log work/deep_font_nov11.log; "deep font nov11 done" in books.log.
#   Rome: g p q y f ff fi ffi ſ ſi ſt ſſ ſſi from seg_tri1, q; ꝙ ꝙ̃ C.sw from seg_extra -> subset
#   dir work/avg/ARes06407_deep, merged LAST into ARes06407_pilot (rebuild order), re-spaced.
#   Vicenza: Sophonisba p q (p.vic q.vic) and Epistola j swapped into their _rome source dirs
#   (backups <dir>_prev_deep; their sides are kept: the swap prints any edge that moves).
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
CAS=lib
export ARRIGHI_SEG=seg_tri1
E=epistoladeltriss00tris; S=lasophonisbadelt00tris; A=work/avg
step() { echo "== $(date '+%H:%M') $*"; }
avg() {   # out dir, dirs list, ONLY chars
  if [ -f "$1/glyphs.json" ]; then echo "$1 exists, kept"; return; fi
  CASLON_BELOW=0.55 CASLON_MAXPER=300 CASLON_ONLY_CHARS="$3" $PY "$CAS/average.py" "$1" @$2 > "$1.log" 2>&1
  tail -n 20 "$1.log" | grep " of " || tail -n 5 "$1.log"
}
mkdir -p $A/deep

step average Rome
avg $A/deep/ARes06407_font $A/dirs_ARes06407.txt "gpqyffiſſiſt"
avg $A/deep/ARes06407_extra $A/dirs_ARes06407_lig.txt "qꝫꝙ̃C.sw"
rm -rf $A/ARes06407_deep
$PY scripts/swap_letters.py subset $A/ARes06407_deep $A/deep/ARes06407_font "g,p,q,y,f,ff,fi,ffi,ſ,ſi,ſt,ſſ,ſſi"
$PY scripts/swap_letters.py subset $A/ARes06407_deep_extra $A/deep/ARes06407_extra "qꝫ,ꝙ,ꝙ̃,C.sw"

step merge + spacing Rome
[ -d $A/ARes06407_pilot_prev_deep ] || cp -r $A/ARes06407_pilot $A/ARes06407_pilot_prev_deep
rm -rf $A/ARes06407_pilot
$PY scripts/merge_avg.py $A/ARes06407_pilot $A/ARes06407 $A/ARes06407_gaps $A/ARes06407_que $A/ARes06407_paren \
  $A/ARes06407_swash $A/ARes06407_period $A/ARes06407_U $A/ARes06407_rparen $A/ARes06407_deep $A/ARes06407_deep_extra
# spacing_overrides.json and the like live in the pilot dir? keep any the old pilot had
for f in $A/ARes06407_pilot_prev_deep/*.json; do b=$(basename $f); [ -f $A/ARes06407_pilot/$b ] || cp $f $A/ARes06407_pilot/; done
$PY scripts/word_pos.py ARes06407 tri1 $A/ARes06407_pilot
$PY "$CAS/spacing.py" $A/ARes06407_pilot 0 @$A/spacing_dirs_ARes06407.txt > $A/ARes06407_pilot_spacing.log 2>&1
tail -n 3 $A/ARes06407_pilot_spacing.log
$PY - <<'EOF'
import json
a = json.load(open("work/avg/ARes06407_pilot_prev_deep/metrics.json", encoding="utf-8"))["glyphs"]
b = json.load(open("work/avg/ARes06407_pilot/metrics.json", encoding="utf-8"))["glyphs"]
for c in sorted(set(a) & set(b)):
    d = [b[c][k] - a[c][k] for k in ("lsb", "adv")]
    if max(map(abs, d)) > 0.3:
        print(f"side moved: {c}  lsb {d[0]:+.2f}  adv {d[1]:+.2f} px")
print("metrics compared:", len(set(a) & set(b)), "letters")
EOF

step Vicenza swaps
$PY scripts/swap_letters.py swap $A/${S}_rome $A/deep/${S}_rome "p,q"
$PY scripts/swap_letters.py swap $A/${E}_rome $A/deep/${E}_rome "j"

step build
$PY scripts/build.py $A/ARes06407_pilot fonts/Arrighi1524-Italic.otf --vicenza=work/vicenza/sources.json > work/build_nov11.log 2>&1
grep "^ink\|saved\|Traceback" work/build_nov11.log
$PY "$CAS/make_ttf.py" fonts/pilot fonts/Arrighi1524-Italic.otf

step check sheets + proofs
$PY scripts/depth_report.py $A/deep/depth_font.txt "g,p,q,y,f,ff,ffi,ſ,ſi,ſt,ſſ,ſſi,qꝫ,ꝙ,ꝙ̃,C.sw,j" \
  $A/ARes06407_pilot_prev_deep $A/ARes06407_pilot $A/${S}_rome_prev_deep $A/${S}_rome $A/${E}_rome_prev_deep $A/${E}_rome
cat $A/deep/depth_font.txt
$PY scripts/source_sheet.py $A/deep/descenders_font.png "g,p,q,y,f,ffi,ſ,ſt,ſſi,qꝫ,ꝙ,C.sw,j" \
  $A/ARes06407_pilot_prev_deep $A/ARes06407_pilot $A/${S}_rome_prev_deep $A/${S}_rome $A/${E}_rome_prev_deep $A/${E}_rome
F=fonts/Arrighi1524-Italic.otf
for p in n0050 n0150 n0230; do $PY scripts/proof.py $F ARes06407 $p work/proof/$p.png | tail -n 1; done
$PY scripts/proof.py $F $E n0065 work/proof/epistola_n0065_ss03.png --pitch=123.44 --features=ss03 | tail -n 1
$PY scripts/proof.py $F $S n0036 work/proof/sophonisba_n0036_ss03.png --pitch=87.9 --features=ss03 | tail -n 1
echo "deep font nov11 done $(date)" >> work/kraken/books.log
step done

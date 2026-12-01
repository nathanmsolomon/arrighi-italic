#!/bin/sh
# Nov 20 (user: "Do A then B"): the later-italic pilot font from Collenuccio 1526 (later_1526.sh
# averages). Rerun-safe (each step rebuilds its output from the averages).
#   1. pool the Specchio (scaled onto the Apologi canvas) into the Apologi averages, letter by letter
#      (pool_books.py: label check corr >= 0.85, weight n/scale^2; a letter that fails keeps the
#      Apologi's own average) -> work/avg/later1526/pool
#   0. (Nov 20) g: pick_desc.py descender test, g re-averaged -> <Apologi>_g; base = Apologi + that.
#      build.py --dots=i,j,?,;,:,! keeps the i's dot (spread thin by its varying position, so the ink-area
#      threshold dropped it) at half its own peak.
#   2. merge base + pool -> work/avg/later1526/font, without the "~" (marginal-note size) and "?" labels
#   3. word_pos + spacing.py on the Apologi pages (ARRIGHI_SEG=seg_1526, v6 OCR)
#   4. build.py --pitch=189 (Apologi line pitch, measure_pitch.py: median 189.0 px, IQR 185-191)
#      --space=137 (Rome's 135 x the word-gap ratio 354/350 units), make_ttf
#   5. source sheet (Apologi | Specchio | font source) and proofs of two Apologi pages
# NOT installed for Word. Log work/later1526_font.log; "later1526 font v2 done" in work/kraken/books.log.
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
CAS=lib
export ARRIGHI_SEG=seg_1526
A=work/avg/later1526; B=ita-bnc-mag-00000616-001; O=bub_gb_G3dxaF66GIkC
F=fonts/Arrighi1526-Italic.otf
step() { echo "== $(date '+%H:%M') $*"; }
mkdir -p fonts/later1526

step g: descender test + re-average
# Nov 20: v6 put ~200 of the Apologi's 245 "g" labels on t i o c; the real g descends ~1 x-height
$PY scripts/pick_desc.py $B g --min=0.7
if [ ! -f $A/${B}_g/glyphs.json ]; then
  CASLON_ONLY_CHARS=g CASLON_BELOW=0.55 CASLON_MAXPER=300 $PY "$CAS/average.py" $A/${B}_g @$A/dirs_$B.txt > $A/${B}_g.log 2>&1
  tail -n 2 $A/${B}_g.log
fi
rm -rf $A/base
$PY scripts/merge_avg.py $A/base $A/$B $A/${B}_g

step pool Specchio into Apologi
CH=$($PY - <<'EOF'
import json
g = lambda d: {v.get("ch", k) for k, v in json.load(open(f"work/avg/later1526/{d}/glyphs.json", encoding="utf-8"))["glyphs"].items()}
a, b = g("base"), g("bub_gb_G3dxaF66GIkC_on_base")
print(",".join(sorted(c for c in a & b if "~" not in c and "?" not in c and c != ",")))
EOF
)
echo "letters in both books: $CH"
rm -rf $A/pool
$PY scripts/pool_books.py $A/base $A/pool "$CH" $A/${O}_on_base | grep "^==\|POOLED\|not pooled"

step merge
rm -rf $A/font
$PY scripts/merge_avg.py $A/font $A/base $A/pool
$PY - <<'EOF'
import json
p = "work/avg/later1526/font/glyphs.json"
g = json.load(open(p, encoding="utf-8"))
drop = [k for k, v in g["glyphs"].items() if "~" in v["ch"] or (v["ch"].endswith("?") and len(v["ch"]) > 1) or v.get("n", 0) < 2]   # n=1 sorts out (Nov 20: the one Q was a garbled cut)
for k in drop:
    del g["glyphs"][k]
json.dump(g, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(g["glyphs"]), "letters kept;", len(drop), "marginal/doubtful labels left out")
print(" ".join(f"{v['ch']}:{v.get('n')}" for v in sorted(g["glyphs"].values(), key=lambda v: v["ch"])))
EOF

step word_pos + spacing
$PY scripts/word_pos.py $B v6 $A/font
ls -d "$PWD"/work/spacing/$B/n* | sed 's#^#+#' > $A/spacing_dirs_$B.txt
$PY "$CAS/spacing.py" $A/font 0 @$A/spacing_dirs_$B.txt > $A/font_spacing.log 2>&1
tail -n 3 $A/font_spacing.log

step build
$PY scripts/build.py $A/font $F --pitch=189 --space=137 --family="Arrighi 1526" --dots=i,j,?,;,:,! \
  --desc="Pilot reconstruction of Ludovico degli Arrighi's later italic (Collenuccio, Apologi and Specchio di Esopo, 1526). Each glyph is the registered average of the printed impressions; spacing solved from printed neighbours. Not for release." \
  > work/build_later1526.log 2>&1
grep "^ink\|saved\|Traceback\|deepest\|MISSING\|WARNING" work/build_later1526.log
$PY "$CAS/make_ttf.py" fonts/later1526 $F

step sheets + proofs
$PY scripts/source_sheet.py $A/sources_a.png "a,b,c,d,e,f,g,h,i,l,m,n,o,p,q,r,s,t,u,x,y,ſ,ſt,ſi,fi,ct,æ" $A/$B $A/${O}_on_base $A/font
$PY scripts/source_sheet.py $A/sources_b.png "A,B,C,D,E,F,G,H,I,L,M,N,O,P,Q,R,S,T,V,ff,ffi,œ,-,.,),?" $A/$B $A/${O}_on_base $A/font
mkdir -p work/proof/later1526
for p in n0040 n0090; do $PY scripts/proof.py $F $B $p work/proof/later1526/apologi_$p.png --pitch=189 --model=v6 | tail -n 1; done
echo "later1526 font v2 done $(date)" >> work/kraken/books.log
step done

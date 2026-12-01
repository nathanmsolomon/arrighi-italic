#!/bin/sh
# Nov 20 (user: "Do A then B"): pool the four gather_nov18 books (new_books_nov18.sh averages in
# work/avg/new2) into the first-italic font's thin letters, as pool_nov13.sh did. Rerun-safe: every
# step restarts from the _prev_pool2 backups.
#   Rome forms (ref ARes06407_pilot): ' ; K Q X & from the Turin Rome-type books (Sophonisba Rome 1524,
#     Epistola Rome 1524) + the two BSB 1529 Sophonisbe (these sorts do not differ between Rome and
#     Vicenza); G from the Turin books only (Vicenza's G is roman). -> work/avg/ARes06407_pool2,
#     merged LAST into ARes06407_pilot (rebuild order), word_pos + spacing rerun.
#   Vicenza forms, swapped in place (backups <dir>_prev_pool2): Sophonisba p q; Epistola j ε ω;
#     Epistola chars ' Z  <- the two BSB copies.
#   vicenza_sides.py, build, make_ttf, before/after sheets, proofs. NOT reinstalled for Word.
# Undo: copy back each <dir>_prev_pool2 and fonts/pilot_prev_pool2. Log work/pool_nov20.log;
# "pool nov20 v2 done" in work/kraken/books.log.
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
CAS=lib
export ARRIGHI_SEG=seg_tri1
A=work/avg; N=$A/new2; P=$A/pool2
E=epistoladeltriss00tris; S=lasophonisbadelt00tris
TUR="$N/SophonisbaTrissinoOpal_rome $N/image230corrMiscellaneaOpal_rome"
BSB="$N/bsb10166132_rome $N/bsb10314363_rome"
ROMECH="',;,Q,X,&"   # K left out (Nov 20): bsb10314363's "K" cell is X, and passed the check at 0.868
step() { echo "== $(date '+%H:%M') $*"; }
mkdir -p $P

step backups
[ -d $A/ARes06407_pilot_prev_pool2 ] || cp -r $A/ARes06407_pilot $A/ARes06407_pilot_prev_pool2
[ -d fonts/pilot_prev_pool2 ] || cp -r fonts/pilot fonts/pilot_prev_pool2
for d in ${S}_rome ${E}_rome ${E}_chars_rome; do [ -d $A/${d}_prev_pool2 ] || cp -r $A/$d $A/${d}_prev_pool2; done

step pool Rome forms
rm -rf $A/ARes06407_pool2 $P/RG
$PY scripts/pool_books.py $A/ARes06407_pilot_prev_pool2 $A/ARes06407_pool2 "$ROMECH" $TUR $BSB | grep "^==\|POOLED\|not pooled"
$PY scripts/pool_books.py $A/ARes06407_pilot_prev_pool2 $P/RG "G" $TUR | grep "^==\|POOLED\|not pooled"
for f in $P/RG/*.png; do [ -f "$f" ] && cp "$f" $A/ARes06407_pool2/; done
[ -f $P/RG/glyphs.json ] && $PY - <<'EOF'
import json
a = json.load(open("work/avg/ARes06407_pool2/glyphs.json", encoding="utf-8"))
b = json.load(open("work/avg/pool2/RG/glyphs.json", encoding="utf-8"))
a["glyphs"].update(b["glyphs"])
json.dump(a, open("work/avg/ARes06407_pool2/glyphs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("G merged into ARes06407_pool2:", list(b["glyphs"]))
EOF

step pool Vicenza forms
rm -rf $P/S $P/E $P/C
$PY scripts/pool_books.py $A/${S}_rome_prev_pool2 $P/S "p,q" $BSB | grep "^==\|POOLED\|not pooled"
$PY scripts/pool_books.py $A/${E}_rome_prev_pool2 $P/E "j,ε,ω" $BSB | grep "^==\|POOLED\|not pooled"
$PY scripts/pool_books.py $A/${E}_chars_rome_prev_pool2 $P/C "',Z" $BSB | grep "^==\|POOLED\|not pooled"
export SWAP_BAK=_prev_pool2
$PY scripts/swap_letters.py swap $A/${S}_rome $P/S "p,q"
$PY scripts/swap_letters.py swap $A/${E}_rome $P/E "j,ε,ω"
$PY scripts/swap_letters.py swap $A/${E}_chars_rome $P/C "',Z"

step merge + spacing Rome
rm -rf $A/ARes06407_pilot
$PY scripts/merge_avg.py $A/ARes06407_pilot $A/ARes06407 $A/ARes06407_gaps $A/ARes06407_que $A/ARes06407_paren \
  $A/ARes06407_swash $A/ARes06407_period $A/ARes06407_U $A/ARes06407_rparen $A/ARes06407_deep $A/ARes06407_deep_extra \
  $A/ARes06407_pool $A/ARes06407_pool2
for f in $A/ARes06407_pilot_prev_pool2/*.json; do b=$(basename $f); [ -f $A/ARes06407_pilot/$b ] || cp $f $A/ARes06407_pilot/; done
$PY scripts/word_pos.py ARes06407 tri1 $A/ARes06407_pilot
$PY "$CAS/spacing.py" $A/ARes06407_pilot 0 @$A/spacing_dirs_ARes06407.txt > $A/ARes06407_pilot_spacing.log 2>&1
tail -n 3 $A/ARes06407_pilot_spacing.log
$PY - <<'EOF'
import json
a = json.load(open("work/avg/ARes06407_pilot_prev_pool2/metrics.json", encoding="utf-8"))["glyphs"]
b = json.load(open("work/avg/ARes06407_pilot/metrics.json", encoding="utf-8"))["glyphs"]
for c in sorted(set(a) & set(b)):
    d = [b[c][k] - a[c][k] for k in ("lsb", "adv")]
    if max(map(abs, d)) > 0.3:
        print(f"side moved: {c}  lsb {d[0]:+.2f}  adv {d[1]:+.2f} px")
print("metrics compared:", len(set(a) & set(b)), "letters")
EOF

step vicenza sides
$PY scripts/vicenza_sides.py

step build
$PY scripts/build.py $A/ARes06407_pilot fonts/Arrighi1524-Italic.otf --vicenza=work/vicenza/sources.json > work/build_nov20.log 2>&1
grep "^ink\|saved\|Traceback\|deepest\|MISSING" work/build_nov20.log
$PY "$CAS/make_ttf.py" fonts/pilot fonts/Arrighi1524-Italic.otf

step before/after sheets
$PY scripts/source_sheet.py $P/before_after_rome.png "$ROMECH,G" $A/ARes06407_pilot_prev_pool2 $A/ARes06407_pilot
$PY scripts/source_sheet.py $P/before_after_vic.png "p,q,j,ε,ω" $A/${S}_rome_prev_pool2 $A/${S}_rome $A/${E}_rome_prev_pool2 $A/${E}_rome
$PY scripts/source_sheet.py $P/before_after_chars.png "',Z" $A/${E}_chars_rome_prev_pool2 $A/${E}_chars_rome
cat $A/ARes06407_pool2/pool_report.txt $P/RG/pool_report.txt $P/S/pool_report.txt $P/E/pool_report.txt $P/C/pool_report.txt > $P/pool_report.txt 2>/dev/null

step proofs
F=fonts/Arrighi1524-Italic.otf
for p in n0050 n0150 n0230; do $PY scripts/proof.py $F ARes06407 $p work/proof/$p.png | tail -n 1; done
$PY scripts/proof.py $F $E n0065 work/proof/epistola_n0065_ss03.png --pitch=123.44 --features=ss03 | tail -n 1
$PY scripts/proof.py $F $S n0036 work/proof/sophonisba_n0036_ss03.png --pitch=87.9 --features=ss03 | tail -n 1
echo "pool nov20 v2 done $(date)" >> work/kraken/books.log
step done

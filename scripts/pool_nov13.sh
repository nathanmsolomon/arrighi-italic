#!/bin/sh
# Nov 13 (user's go-ahead "Yes, pool them"): the font's thin letters get the new books' impressions
# (new_books_nov12.sh averages), pooled by scripts/pool_books.py (register, label check against
# the medoid at corr 0.85, weight n/scale^2). Rerun-safe: every step restarts from backups.
#   Rome forms (ref ARes06407_pilot; Ferreri, Il Polito) -> work/avg/ARes06407_pool, merged LAST
#     into ARes06407_pilot (rebuild order), word_pos + spacing rerun.
#   Vicenza forms, swapped in place (backups <dir>_prev_pool; swap_letters.py fixes metrics inkw):
#     Sophonisba p q; Epistola j ε ω; Epistola chars ' Z (the five Vicenza books; + Sophonisba for j ε ω)
#   vicenza_sides.py (x-band sides for p q j), build, make_ttf, before/after sheets, proofs.
#   NOT reinstalled for Word: the user looks at the sheets first (scripts/install_word.ps1).
# Undo: copy back each <dir>_prev_pool and fonts/pilot_prev_pool. Log work/pool_nov13.log;
# "pool nov13 done" in work/kraken/books.log.
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
CAS=lib
export ARRIGHI_SEG=seg_tri1
A=work/avg; N=$A/new; P=$A/pool
E=epistoladeltriss00tris; S=lasophonisbadelt00tris
VIC="$N/bsb10148100_rome $N/bsb10166133_rome $N/bsb10314362_rome $N/bsb10197819_rome $N/rime1529_lyon_google_rome"
ROMECH="&,-,:,;,G,K,Q,U,X,Y,ff,ffi,fi,j,y,œ"
step() { echo "== $(date '+%H:%M') $*"; }
mkdir -p $P

step backups
[ -d $A/ARes06407_pilot_prev_pool ] || cp -r $A/ARes06407_pilot $A/ARes06407_pilot_prev_pool
[ -d fonts/pilot_prev_pool ] || cp -r fonts/pilot fonts/pilot_prev_pool
for d in ${S}_rome ${E}_rome ${E}_chars_rome; do [ -d $A/${d}_prev_pool ] || cp -r $A/$d $A/${d}_prev_pool; done

step pool Rome forms
rm -rf $A/ARes06407_pool
$PY scripts/pool_books.py $A/ARes06407_pilot_prev_pool $A/ARes06407_pool "$ROMECH" $N/bub_gb_uPTrwTBLIWwC_rome $N/polito1525_google_rome | grep "^==\|POOLED\|not pooled"

step pool Vicenza forms
rm -rf $P/S $P/E $P/C
$PY scripts/pool_books.py $A/${S}_rome_prev_pool $P/S "p,q" $VIC | grep "^==\|POOLED\|not pooled"
$PY scripts/pool_books.py $A/${E}_rome_prev_pool $P/E "j,ε,ω" $VIC $A/${S}_rome_prev_pool | grep "^==\|POOLED\|not pooled"
$PY scripts/pool_books.py $A/${E}_chars_rome_prev_pool $P/C "',Z" $VIC | grep "^==\|POOLED\|not pooled"
export SWAP_BAK=_prev_pool
$PY scripts/swap_letters.py swap $A/${S}_rome $P/S "p,q"
$PY scripts/swap_letters.py swap $A/${E}_rome $P/E "j,ε,ω"
$PY scripts/swap_letters.py swap $A/${E}_chars_rome $P/C "',Z"

step merge + spacing Rome
rm -rf $A/ARes06407_pilot
$PY scripts/merge_avg.py $A/ARes06407_pilot $A/ARes06407 $A/ARes06407_gaps $A/ARes06407_que $A/ARes06407_paren \
  $A/ARes06407_swash $A/ARes06407_period $A/ARes06407_U $A/ARes06407_rparen $A/ARes06407_deep $A/ARes06407_deep_extra \
  $A/ARes06407_pool
for f in $A/ARes06407_pilot_prev_pool/*.json; do b=$(basename $f); [ -f $A/ARes06407_pilot/$b ] || cp $f $A/ARes06407_pilot/; done
$PY scripts/word_pos.py ARes06407 tri1 $A/ARes06407_pilot
$PY "$CAS/spacing.py" $A/ARes06407_pilot 0 @$A/spacing_dirs_ARes06407.txt > $A/ARes06407_pilot_spacing.log 2>&1
tail -n 3 $A/ARes06407_pilot_spacing.log
$PY - <<'EOF'
import json
a = json.load(open("work/avg/ARes06407_pilot_prev_pool/metrics.json", encoding="utf-8"))["glyphs"]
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
$PY scripts/build.py $A/ARes06407_pilot fonts/Arrighi1524-Italic.otf --vicenza=work/vicenza/sources.json > work/build_nov13.log 2>&1
grep "^ink\|saved\|Traceback\|deepest" work/build_nov13.log
$PY "$CAS/make_ttf.py" fonts/pilot fonts/Arrighi1524-Italic.otf

step before/after sheets
$PY scripts/source_sheet.py $P/before_after_rome.png "$ROMECH" $A/ARes06407_pilot_prev_pool $A/ARes06407_pilot
$PY scripts/source_sheet.py $P/before_after_vic.png "p,q,j,ε,ω" $A/${S}_rome_prev_pool $A/${S}_rome $A/${E}_rome_prev_pool $A/${E}_rome
$PY scripts/source_sheet.py $P/before_after_chars.png "',Z" $A/${E}_chars_rome_prev_pool $A/${E}_chars_rome
cat $A/ARes06407_pool/pool_report.txt $P/S/pool_report.txt $P/E/pool_report.txt $P/C/pool_report.txt > $P/pool_report.txt

step proofs
F=fonts/Arrighi1524-Italic.otf
for p in n0050 n0150 n0230; do $PY scripts/proof.py $F ARes06407 $p work/proof/$p.png | tail -n 1; done
$PY scripts/proof.py $F $E n0065 work/proof/epistola_n0065_ss03.png --pitch=123.44 --features=ss03 | tail -n 1
$PY scripts/proof.py $F $S n0036 work/proof/sophonisba_n0036_ss03.png --pitch=87.9 --features=ss03 | tail -n 1
echo "pool nov13 done $(date)" >> work/kraken/books.log
step done

#!/bin/sh
# Nov 18 (copy of new_books_nov12.sh for the gather_nov18.sh books): average every letter of the four books read with tri1 but not yet
# averaged, check each against its base book, bring each onto Rome's canvas, and report what they
# add to the font's sources. INFORMATION ONLY: nothing is merged into the pilot or built.
#   Rome 1525: Ferreri (bub_gb_uPTrwTBLIWwC), Il Polito (polito1525_google)  -> base ARes06407
#   Vicenza 1529: Rime Lyon copy, Epistola 2nd copy, Sophonisba, Rime, Dante  -> base Epistola
# Rerun-safe: an average whose glyphs.json exists is kept; the rest is recomputed.
# Log work/avg/new2_run.log; "new books nov18 done" in work/kraken/books.log.
# Output: work/avg/new/<book> (own scale), <book>_rome (Rome canvas), fit_<book>.txt,
#   report.md (n per letter, font sources vs new books), thin_*.png (source sheets).
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
CAS=lib
export ARRIGHI_SEG=seg_tri1
A=work/avg; N=$A/new2; R=$A/ARes06407
mkdir -p $N
step() { echo "== $(date '+%H:%M') $*"; }
ROME="SophonisbaTrissinoOpal image230corrMiscellaneaOpal"
VIC="bsb10166132 bsb10314363"

for b in $ROME $VIC; do
  step average $b
  if [ -f $N/$b/glyphs.json ]; then echo "kept"; else
    ls -d "$PWD"/work/seg_tri1/$b/n* > $A/dirs_$b.txt
    CASLON_BELOW=0.55 CASLON_MAXPER=300 $PY "$CAS/average.py" $N/$b @$A/dirs_$b.txt > $N/$b.log 2>&1
    tail -n 2 $N/$b.log
  fi
done

step same type checks
for b in $ROME; do [ -s $N/compare_$b.txt ] || $PY scripts/compare_letters.py ARes06407 $b > $N/compare_$b.txt 2>&1; tail -n 4 $N/compare_$b.txt; done
for b in $VIC; do [ -s $N/compare_$b.txt ] || $PY scripts/compare_letters.py epistoladeltriss00tris $b > $N/compare_$b.txt 2>&1; tail -n 4 $N/compare_$b.txt; done

step scale to Rome
for b in $ROME $VIC; do
  [ -f $N/$b/glyphs.json ] || { echo "$b: no average"; continue; }
  SCALE_FIT_RANGE=0.45,1.80 $PY scripts/scale_avg.py fit $R $N/$b "n,m,u,o,a,e,c,i,r,t" > $N/fit_$b.txt 2>&1
  s=$(grep "best scale" $N/fit_$b.txt | awk '{print $4}' | sort -n | awk '{a[NR]=$1} END {print a[int((NR+1)/2)]}')
  echo "$b scale $s"; grep "best scale" $N/fit_$b.txt | tr '\n' ' ' | cut -c1-400; echo
  rm -rf $N/${b}_rome
  [ -n "$s" ] && $PY scripts/scale_avg.py make $R $N/$b $N/${b}_rome $s | tail -n 3
done

step report
$PY - <<'EOF'
import json, os, glob
N = "work/avg/new2"
def g(d):
    p = os.path.join(d, "glyphs.json")
    return {v.get("ch", k): v.get("n", 0) for k, v in json.load(open(p, encoding="utf-8"))["glyphs"].items()} if os.path.exists(p) else {}
# the font's own source per letter: sources.json (Vicenza forms, Trissino's letters), else the Rome pilot
src = json.load(open("work/vicenza/sources.json", encoding="utf-8"))["letters"]
pil = g("work/avg/ARes06407_pilot"); font = dict(pil); fsrc = {c: "Rome" for c in pil}
for c, d in src.items():
    n = g(d).get(c)
    if n is not None:
        key = c + ".vic" if c in pil else c; font[key] = n; fsrc[key] = os.path.basename(d).replace("_rome", "")
cur = {"font": font}
new = {os.path.basename(d)[:-5]: g(d) for d in sorted(glob.glob(N + "/*_rome"))}
for x in new.values():
    for c in list(x):
        if c + ".vic" in font: x[c + ".vic"] = x[c]
chars = sorted(set().union(*cur.values(), *new.values()))
best = {c: max(x.get(c, 0) for x in cur.values()) for c in chars}
L = ["# New books: impressions per letter (n averaged, MAXPER 300)", "",
     "Thin = the font's own source for the letter (Rome pilot, or sources.json) has under 30; .vic = the Vicenza form (ss03). Letters the font lacks are marked NEW.", "",
     "| letter | font source | " + " | ".join(cur) + " | " + " | ".join(new) + " |", "|---" * (2 + len(cur) + len(new)) + "|"]
order = sorted(chars, key=lambda c: (best[c] >= 30, best[c] > 0, c))
for c in order:
    tag = "NEW " if best[c] == 0 else ("thin " if best[c] < 30 else "")
    L.append(f"| {tag}{c} | {fsrc.get(c, '')} | " + " | ".join(str(x.get(c, "")) for x in cur.values()) + " | "
             + " | ".join(str(x.get(c, "")) for x in new.values()) + " |")
open(N + "/report.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
thin = [c for c in order if best[c] < 30 and sum(x.get(c, 0) for x in new.values()) >= 5]
open(N + "/thin.txt", "w", encoding="utf-8").write(",".join(dict.fromkeys(c.replace(".vic", "") for c in thin)))
print(len(chars), "letters;", len(thin), "thin or new ones that the new books add 5+ impressions to:", " ".join(thin))
EOF

step source sheets
T=$(cat $N/thin.txt)
if [ -n "$T" ]; then
  i=0
  echo "$T" | tr ',' '\n' | awk 'NR%12==1 && NR>1 {print "--"} {print}' | awk 'BEGIN{RS="--\n"} {gsub("\n", ","); sub(",$", ""); print}' |
  while read cs; do
    i=$((i+1))
    $PY scripts/source_sheet.py $N/thin_$i.png "$cs" $A/ARes06407_pilot $A/epistoladeltriss00tris_rome $A/lasophonisbadelt00tris_rome $N/*_rome 2>&1 | tail -n 1
  done
fi
echo "new books nov18 done $(date)" >> work/kraken/books.log
step done

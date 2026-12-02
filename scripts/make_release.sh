#!/bin/sh
# Assemble the public release in ../arrighi-release (Dec 1 2026; Caslon 1734's make_release.sh is the
# model): release-named fonts + TrueType copies, specimens, coverage, documentation, licences, the
# scripts made self-contained, the shared library code they call (lib/), the hand-set configs.
# No scans, OCR output, cut letters or averages; no HANDOFF/CLAUDE notes; no git history from here.
# Nothing is published by this script: the release folder is a local git repo to review first.
#   REPO_URL  the public repo's address (goes into the fonts' name records)
#   VERSION   font version (0.900 = preview)
#   COLUMBIA=1  keep Σ Ʒ Є, which come only from Columbia's 1529 specimen-sheet scan: set it only
#               once Columbia's terms of use for a derived font are confirmed (default: left out)
# Run from Git Bash:  sh scripts/make_release.sh
set -e
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
R=../arrighi-release
L=../_typelib
OCR=../"Ligature OCR"
REPO_URL=${REPO_URL:-https://github.com/nathanmsolomon/arrighi-italic}
REPO=$(basename "$REPO_URL")
VERSION=${VERSION:-0.910}   # 0.910 (Dec 2): + the Impression versions
COLUMBIA=${COLUMBIA:-0}
mkdir -p $R
rm -rf $R/fonts $R/specimen $R/scripts $R/lib $R/work
mkdir -p $R/fonts/ttf $R/specimen $R/scripts $R/lib

echo "== fonts"
if [ "$COLUMBIA" = 1 ]; then DROP=""; SHEET="Trissino's capitals Σ Ʒ Є come from the 1529 specimen sheet (Columbia), the only place they appear."
  SHEET_USE="Σ Ʒ Є in Arrighi 1524"
else DROP="--drop=Sigma,uni01B7,uni0404"; SHEET="Trissino's capitals Σ Ʒ Є appear only on the 1529 specimen sheet and are left out of this version."
  SHEET_USE="checking only (Σ Ʒ Є, which only the sheet shows, are left out of this version)"
fi
$PY scripts/release_fonts.py fonts/Arrighi1524-Italic.otf $R/fonts/Arrighi1524-Italic.otf \
  --family="Arrighi 1524" --url="$REPO_URL" --version=$VERSION $DROP \
  --desc="Ludovico degli Arrighi's first italic (Rome 1524; Vicenza 1529 forms in ss03, Trissino's letters). Each glyph is the registered average of real printed impressions; letters without reliable impressions are left out. 1000 units = the measured body."
$PY scripts/release_fonts.py fonts/Arrighi1526-Italic.otf $R/fonts/Arrighi1526-Italic.otf \
  --family="Arrighi 1526" --url="$REPO_URL" --version=$VERSION \
  --desc="Ludovico degli Arrighi's later italic (Collenuccio, Apologi and Specchio di Esopo, 1526). Each glyph is the registered average of real printed impressions; letters without reliable impressions are left out. 1000 units = the measured body."
# Dec 2: the Impression versions (scripts/impression_fonts.sh builds them): one real, typical impression
# of each sort; same metrics, body and angle as the averaged fonts; the base names stay the reserved ones
$PY scripts/release_fonts.py fonts/impression/Arrighi1524ImpressionPilot-Italic.otf $R/fonts/Arrighi1524Impression-Italic.otf \
  --family="Arrighi 1524 Impression" --rfn="Arrighi 1524" --url="$REPO_URL" --version=$VERSION $DROP \
  --desc="Ludovico degli Arrighi's first italic (Rome 1524; Vicenza 1529 forms in ss03, Trissino's letters), Impression version: each glyph is one real, typical printed impression of its sort, with its ink spread and wear; spacing, body and angle as Arrighi 1524."
$PY scripts/release_fonts.py fonts/impression/Arrighi1526ImpressionPilot-Italic.otf $R/fonts/Arrighi1526Impression-Italic.otf \
  --family="Arrighi 1526 Impression" --rfn="Arrighi 1526" --url="$REPO_URL" --version=$VERSION \
  --desc="Ludovico degli Arrighi's later italic (Collenuccio, 1526), Impression version: each glyph is one real, typical printed impression of its sort, with its ink spread and wear; spacing, body and angle as Arrighi 1526."
$PY $L/make_ttf.py $R/fonts/ttf $R/fonts/Arrighi1524-Italic.otf $R/fonts/Arrighi1526-Italic.otf \
  $R/fonts/Arrighi1524Impression-Italic.otf $R/fonts/Arrighi1526Impression-Italic.otf

echo "== specimens + coverage"
$PY scripts/specimen.py $R/fonts/Arrighi1524-Italic.otf $R/specimen/Arrighi1524_specimen.png 1524
$PY scripts/specimen.py $R/fonts/Arrighi1526-Italic.otf $R/specimen/Arrighi1526_specimen.png 1526
$PY scripts/specimen.py $R/fonts/Arrighi1524Impression-Italic.otf $R/specimen/Arrighi1524Impression_specimen.png 1524
$PY scripts/specimen.py $R/fonts/Arrighi1526Impression-Italic.otf $R/specimen/Arrighi1526Impression_specimen.png 1526
$PY - "$R" <<'EOF'
import sys, os, unicodedata
from fontTools.ttLib import TTFont
R = sys.argv[1]
L = ["# Coverage", "", "Generated from the fonts by `scripts/make_release.sh`. A character not listed is not in the font.", ""]
for fn in ("Arrighi1524-Italic.otf", "Arrighi1526-Italic.otf"):
    f = TTFont(os.path.join(R, "fonts", fn)); cm = f.getBestCmap(); order = f.getGlyphOrder()
    zero = {u for u, g in cm.items() if f["hmtx"][g][0] == 0}
    chars = sorted(cm)
    groups = {"Lowercase": [], "Capitals": [], "Punctuation": [], "Other letters and marks": []}
    for u in chars:
        c = chr(u)
        if u == 0x20:
            continue
        cat = unicodedata.category(c)
        k = "Lowercase" if cat == "Ll" and u < 0x80 else "Capitals" if cat == "Lu" and u < 0x80 else "Punctuation" if cat[0] in "PS" else "Other letters and marks"
        groups[k].append(f"U+{u:04X} (zero-width stand-in)" if u in zero else
                         f"U+{u:04X} ({cm[u]})" if 0xE000 <= u <= 0xF8FF else c)
    gsub = f["GSUB"].table
    def real(fr):   # build.py writes an empty feature as "sub space by space"
        for li in fr.Feature.LookupListIndex:
            for st in gsub.LookupList.Lookup[li].SubTable:
                st = getattr(st, "ExtSubTable", st)
                if any(a != b for a, b in getattr(st, "mapping", {}).items()) or getattr(st, "ligatures", None) or getattr(st, "alternates", None):
                    return True
        return False
    feats = sorted({r.FeatureTag for r in gsub.FeatureList.FeatureRecord if real(r)})
    ligs = []
    for lk in gsub.LookupList.Lookup:
        for st in lk.SubTable:
            st = getattr(st, "ExtSubTable", st)
            for first, ls in getattr(st, "ligatures", {}).items():
                ligs += [l.LigGlyph for l in ls]
    alts = [g for g in order if "." in g and g != ".notdef"]
    L += [f"## {f['name'].getDebugName(4)} ({len(order)} glyphs)", ""]
    for k, v in groups.items():
        L.append(f"- **{k}** ({len(v)}): " + " ".join(v))
    L.append(f"- **Ligature sorts** ({len(ligs)}): " + " ".join(sorted(set(ligs))))
    if alts:
        L.append(f"- **Alternates** ({len(alts)}): " + " ".join(alts))
    L.append(f"- **Features**: " + " ".join(feats))
    figs = [d for d in "0123456789" if ord(d) not in cm]
    if figs:
        L.append("- **Not in the font**: arabic figures")
    L.append("")
open(os.path.join(R, "fonts", "COVERAGE.md"), "w", encoding="utf-8").write("\n".join(L))
print("wrote fonts/COVERAGE.md")
EOF

echo "== fidelity + catalogue + specimen PDF"
# Dec 2: as the other revivals: per-glyph fidelity, then catalogue.typ / specimen.typ, compiled by Typst
# against the release fonts only (no system fonts, so nothing can fall back)
TYPST=${TYPST:-../typst/typst.exe}
sh scripts/fidelity_release.sh $R | grep -E "^==|font vs|impression vs"
$PY scripts/catalogue.py $R
for t in catalogue specimen; do "$TYPST" compile --ignore-system-fonts --font-path $R/fonts $R/specimen/$t.typ $R/specimen/Arrighi_$t.pdf; done
echo "wrote specimen/Arrighi_catalogue.pdf, Arrighi_specimen.pdf"

echo "== scripts + lib + configs"
for f in scripts/*.py scripts/*.sh scripts/*.json scripts/*.vbs scripts/install_word.ps1; do cp "$f" $R/scripts/; done
rm -f $R/scripts/release_patch.py $R/scripts/eval_tri1.sh   # release_patch names this machine's paths; eval_tri1 runs on local test files only
for f in average.py build.py spacing.py make_ttf.py glyphnames.py typelib_profile.py; do cp $L/$f $R/lib/; done
cp "$OCR/lig_text.py" $R/lib/
cp $L/profiles/caslon.json $R/scripts/typelib.json   # Arrighi ran Caslon 1734's copies, i.e. its settings
mkdir -p $R/work/vicenza $R/work/avg
cp work/vicenza/sources.json work/vicenza/SOURCES.md $R/work/vicenza/
cp work/avg/spacing_overrides.json $R/work/avg/
for f in work/avg/*/spacing_overrides.json; do
  d=$(basename $(dirname $f)); case "$d" in *_prev_*) continue;; esac
  mkdir -p $R/work/avg/$d; cp $f $R/work/avg/$d/
done

echo "== documents"
cp release/README.md release/EXTENDING.md release/MODELS.md release/LICENSE release/.gitignore $R/
sed "s#{{REPO}}#$REPO#" release/OFL.txt > $R/OFL.txt
sed "s#{{SHEET}}#$SHEET#" release/DOCUMENTATION.md > $R/DOCUMENTATION.md
$PY - "$R" "$SHEET_USE" <<'EOF'
import sys, json, os
R, use = sys.argv[1], sys.argv[2]
B = json.load(open("scripts/books.json", encoding="utf-8"))
where = {"ia": "Internet Archive", "bsb": "Bayerische Staatsbibliothek (digitale-sammlungen.de)"}
font = {"first": "Arrighi 1524", "later": "Arrighi 1526", "hand": "reference (Arrighi's writing manual, woodcut)"}
L = ["# Sources", "", "The scans are not in this repository. `scripts/fetch_books.py` downloads every book below",
     "into `source/books/<id>/` (rerun-safe).", "", "| Id | Book | Font | Where |", "|---|---|---|---|"]
for b in B:
    L.append(f"| `{b['id']}` | {b['what']} | {font.get(b.get('type'), '')} | {where.get(b['src'], b['src'])} |")
L.append(open("release/SOURCES_manual.md", encoding="utf-8").read().replace("{{SHEET_USE}}", use))
open(os.path.join(R, "SOURCES.md"), "w", encoding="utf-8").write("\n".join(L))
print("wrote SOURCES.md")
EOF

echo "== self-contained + leak check"
$PY scripts/release_patch.py $R
echo "release assembled in $R: $(ls $R/fonts/*.otf | wc -l) fonts, $(ls $R/scripts | wc -l) scripts, $(ls $R/lib | wc -l) lib files (COLUMBIA=$COLUMBIA, VERSION=$VERSION, $REPO_URL)"

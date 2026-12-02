#!/bin/sh
# Fidelity of the two release fonts (Dec 2 2026): writes work/fidelity/1524.json and 1526.json, which
# scripts/catalogue.py prints in the catalogue and the README quotes. Each book is measured against the
# impressions its averages actually used (book@avg dirs; see scripts/fidelity.py).
# Usage (Git Bash, repository root): sh scripts/fidelity_release.sh <release dir>
set -e
cd "$(dirname "$0")/.."
PY="python -I -X utf8"
R=${1:-../arrighi-release}
A=work/avg
mkdir -p work/fidelity
$PY scripts/fidelity.py "$R/fonts/Arrighi1524-Italic.otf" 103.2 --pages=400 --json=work/fidelity/1524.json \
  work/seg_tri1/ARes06407@$A/ARes06407_pilot,$A/ARes06407,$A/ARes06407_deep \
  work/seg_extra/ARes06407@$A/ARes06407_que,$A/ARes06407_paren,$A/ARes06407_rparen,$A/ARes06407_U,$A/ARes06407_lig,$A/ARes06407_swash \
  work/seg_tri1/epistoladeltriss00tris:ss03@$A/epistoladeltriss00tris_rome,$A/epistoladeltriss00tris_chars_rome \
  work/seg_extra/epistoladeltriss00tris:ss03@$A/epistoladeltriss00tris_lig_rome,$A/epistoladeltriss00tris_ccedilla_rome \
  work/seg_accent/epistoladeltriss00tris:ss03@$A/epistoladeltriss00tris_accent_rome \
  work/seg_tri1/lasophonisbadelt00tris:ss03@$A/lasophonisbadelt00tris_rome
# 1526: the Apologi, the base the font's shapes, spacing and body come from. The Specchio (a lower-
# resolution Google scan, x-height 35 px against the Apologi's 62, pooled in at lower weight) is measured on its own below and reported in DOCUMENTATION.md:
# font 0.75 against print 0.81 there, the one source where the font is further from the print than the
# impressions are from each other (its heavier, blurrier impressions agree with each other more).
$PY scripts/fidelity.py "$R/fonts/Arrighi1526-Italic.otf" 189 --pages=400 --json=work/fidelity/1526.json \
  work/seg_1526/ita-bnc-mag-00000616-001@$A/later1526/ita-bnc-mag-00000616-001,$A/later1526/ita-bnc-mag-00000616-001_g
$PY scripts/fidelity.py "$R/fonts/Arrighi1526-Italic.otf" 101 --pages=400 --json=work/fidelity/1526_specchio.json \
  work/seg_1526/bub_gb_G3dxaF66GIkC@$A/later1526/bub_gb_G3dxaF66GIkC

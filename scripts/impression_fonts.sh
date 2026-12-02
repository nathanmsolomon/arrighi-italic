#!/bin/sh
# The Impression versions of both fonts (Dec 2 2026, user: "Yes, build them"): one real, typical impression
# of each sort instead of the average (build.py --variant=impression; see impression_mask there), with the
# averaged fonts' sidebearings, body and italic angle. Same sources and options as the averaged builds
# (pool_nov20.sh, later1526_font.sh). Writes fonts/impression/*.otf, a <font>.impressions.json per font and
# review sheets work/impression/review_<year>.png. work/impression/picks.json, if present, replaces chosen
# impressions after review by eye ("<avg dir name>/<gid>": png on the average's canvas).
# Usage (Git Bash, repository root): sh scripts/impression_fonts.sh
set -e
cd "$(dirname "$0")/.."
PY="python -u -I -X utf8"
O=fonts/impression
mkdir -p $O work/impression
PICKS=--picks=work/impression/picks.json
$PY scripts/build.py work/avg/ARes06407_pilot $O/Arrighi1524ImpressionPilot-Italic.otf --vicenza=work/vicenza/sources.json \
  --family="Arrighi 1524 Impression Pilot" --variant=impression $PICKS > work/impression/build_1524.log 2>&1
grep -E "^ink|saved|Traceback|IMP |below 0.6" work/impression/build_1524.log
ARRIGHI_SEG=seg_1526 $PY scripts/build.py work/avg/later1526/font $O/Arrighi1526ImpressionPilot-Italic.otf --pitch=189 --space=137 \
  --family="Arrighi 1526 Impression Pilot" "--dots=i,j,?,;,:,!" --variant=impression $PICKS > work/impression/build_1526.log 2>&1
grep -E "^ink|saved|Traceback|IMP |below 0.6" work/impression/build_1526.log
$PY scripts/impression_sheet.py $O/Arrighi1524ImpressionPilot-Italic.otf fonts/Arrighi1524-Italic.otf work/impression/review_1524.png
$PY scripts/impression_sheet.py $O/Arrighi1526ImpressionPilot-Italic.otf fonts/Arrighi1526-Italic.otf work/impression/review_1526.png

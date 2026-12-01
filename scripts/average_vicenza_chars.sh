#!/bin/sh
# Average the characters Vicenza text needs that the first runs left out (Nov 5 late night):
# apostrophe, the combining grave (cut on its own), Trissino's double hyphen "=", k, the ki
# sort (dotless i under the k's arm), Z. Labels were cleaned by split_sort.py first ("?" rejects).
# CASLON_ONLY_CHARS is a substring test, so "ki" also brings in i (unused).
# Output: work/avg/epistoladeltriss00tris_chars; "vicenza chars done" in work/kraken/books.log
cd "$(dirname "$0")/.."
export CASLON_MAXPER=300 CASLON_ONLY_CHARS="'̀=kiZ"
b=epistoladeltriss00tris
python -I -X utf8 lib/average.py work/avg/${b}_chars @work/avg/dirs_$b.txt > work/avg/${b}_chars.log 2>&1
echo "vicenza chars done $(date)" >> work/kraken/books.log

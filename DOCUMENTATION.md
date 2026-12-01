# How Arrighi 1524 and Arrighi 1526 were made

This records the method, the sources and the decisions. The code is in `scripts/` (this project)
and `lib/` (the averaging, spacing and outline code shared with Caslon 1734, and the ligature
OCR's text conversion). The scans, OCR output, cut letters and averages are not included; the
scripts recreate them from the sources in [SOURCES.md](SOURCES.md).

## 1. The type

Arrighi's first italic appears in Rome from 1524 (the *Coryciana*, Trissino's *Sophonisba* and
*Epistola de le lettere*) and, after the Sack of Rome, in Vicenza in 1529, where Tolomeo Ianiculo
printed Trissino's works with it. A specimen sheet of 1529 (the *Alfabeto*; copies at Columbia
and Harvard) shows the whole fount. One base design runs through all of them. The Vicenza
printing differs only in a few sorts: a short ſt that does not descend, v, a roman G, and
longer p and q descenders. Trissino added letters for his proposed spelling: ε and ω (open e
and o), Ω, ç, z, j, and a capital U in the form Ʊ.

Arrighi's later italic, larger and more upright (italic angle 6.9° against 10.6°), is the type
of Collenuccio's *Apologi* and *Specchio di Esopo* (1526).

## 2. Reading the pages

Pages were segmented into lines with Kraken and read with a ligature-aware OCR model
fine-tuned on Arrighi's pages, including Trissino's letters (held-out page character error 2.2%;
ε 22 of 23, ω 44 of 44). The 1526 books were read with the general model of the same family.
Each recognised character gives a position on the page; `seg_ocr.py` cuts the letter there,
and `recut.py` re-cuts long letters by template.

OCR labels are checked by shape before they are trusted:
- `pick_y.py` and `pick_desc.py`: a descending letter's cut must reach below the baseline (in the
  *Apologi*, about 200 of 245 cuts labelled g were other letters);
- `split_sort.py`: splits a label's cuts by shape template (commas read as full stops; the
  stroked q and its tilde form from q;);
- `find_sort.py`, `find_paren.py`, `cut_que.py`: sorts the OCR cannot read are found on the page
  ink from seed impressions (the swash C, both parentheses, Trissino's ç, the U, tt and gg);
- `cut_accented.py`: accented vowels are cut as one sort, vowel and accent together;
- `filter_margin.py`: in the *Apologi*, letters on lines of the smaller marginal type are set apart.

## 3. Averaging

`lib/average.py` registers all impressions of a sort and averages them (up to 300 per sort),
leaving out outliers. Descenders are kept whole (the clip that drops the next line's ascenders is
set at 0.55 of the line pitch below the baseline). Averages from other books are scaled to the
base book's x-height (`scale_avg.py`) and pooled (`pool_books.py`): each book's average is
registered to the medoid, any book whose average does not correlate at 0.85 or better is left out
(its OCR labelled other letters with that character), and the rest are combined, weighted by
impressions and scan resolution.

Arrighi 1524: the base is the Seville copy of the *Coryciana* (about 70 to 85 impressions per
letter), with thin sorts pooled from Ferreri's *Hymni* (1525), Tolomei's *Il Polito* (1525) and the
Turin copies of Trissino's Rome 1524 *Sophonisba* and *Epistola*. The Vicenza forms and Trissino's
letters come from the Getty *Epistola* and *Sophonisba* (1529), pooled with the Bayerische
Staatsbibliothek copies of Trissino's 1529 books, the Lyon *Rime* and the Dante *De la volgare
eloquenzia* (for example ε from 1,146 impressions, ω from 1,260, the Vicenza p and q from about
1,000 each).

Arrighi 1526: the *Apologi* (600 ppi scan, about 60 impressions per letter), with the *Specchio di
Esopo* pooled in where its letters pass the check.

## 4. Outlines

Each average is thresholded to the ink area of its real impressions, counters the average closed
up are re-opened (the e's eye), hairlines are recovered, specks are filled, and the shape is traced
with potrace. Traced and curve-fitted outlines were compared and looked the same, so tracing was
kept. In Arrighi 1526, the i's dot (which sits slightly differently on every impression and so
averages faint) is kept at half its own peak density. Nothing is drawn by hand.

## 5. Spacing and body

Sidebearings are solved from pairs of neighbouring letters measured on the pages
(`word_pos.py`, `lib/spacing.py`). Where the pairs mislead, a side is set by rule and the reason is
written beside it in a `spacing_overrides.json` (for example the Coryciana's space before a
verse-ending full stop, or sorts with no measured neighbours, which take their sides from the
corresponding plain letters). The body is the measured line pitch, set solid: 103.2 px on the
Coryciana pages, 189 px on the *Apologi*; the word space is measured the same way.

## 6. Checking

Proofs re-set OCR lines with the font under the scan and measure the overlap; source sheets put
each letter's averages from every book side by side. Proof overlap is about 0.33 (Rome), 0.25
(Epistola), 0.31 (Sophonisba) and 0.24 (Apologi); it is pulled down by OCR misreadings in the
re-set text, which has not been checked by hand.

## 7. What is missing

See [fonts/COVERAGE.md](fonts/COVERAGE.md) for each font's characters. Not in either font: arabic
figures. Arrighi 1524: & has three impressions, K three, Q and X one to four. Arrighi 1526: ( ' ; :
J K Q X Y Z j k z, ffi, the q; sort; ff and œ are thin (11 to 13 impressions); single-impression
sorts were left out. Trissino's capitals Σ Ʒ Є appear only on the 1529 specimen sheet and are left out of this version. A sort is added only when enough real impressions of it are found.

## 8. Rebuilding

The pipeline needs Python 3 with numpy, opencv-python, fonttools, uharfbuzz, potrace (pypotrace) and
Pillow; Kraken for the OCR, with the line model and the ligature OCR models named by environment
variables (`KRAKEN`, `KRAKEN_SEG_MODEL`, `LIGOCR_V5`, `LIGOCR_V6`, `LIGOCR_TRI1`); the
scans in `source/books/<id>/` (`scripts/fetch_books.py`). The dated `scripts/*.sh` files are the
jobs as they were run, in order; `scripts/typelib.json` holds the shared library settings they ran
with. Run Python as `python -I -X utf8` and set `ARRIGHI_SEG=seg_tri1` (Arrighi 1524) or
`seg_1526` (Arrighi 1526).

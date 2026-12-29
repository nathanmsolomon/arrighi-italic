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

**Corrections in 1.000.** Every glyph was looked at beside its impressions. Those that were blotted, broken or closed up
were averaged again from the good impressions only, leaving out the ones that were over-inked, damaged, or another
letter (one of the 13 impressions of Z was a Σ). Their Impression versions take a clean impression from the same set.
`scripts/repairs.json` lists them. They were set into the finished fonts, so a plain run of the scripts does not
reproduce them.

## 5. Spacing and body

Sidebearings are solved from pairs of neighbouring letters measured on the pages
(`word_pos.py`, `lib/spacing.py`). Where the pairs mislead, a side is set by rule and the reason is
written beside it in a `spacing_overrides.json` (for example the Coryciana's space before a
verse-ending full stop, or sorts with no measured neighbours, which take their sides from the
corresponding plain letters). The body is the measured line pitch, set solid: 103.2 px on the
Coryciana pages, 189 px on the *Apologi*; the word space is measured the same way.

In 1.000, letters that the measured pairs had left far too tight or too loose were given even spacing, judged from the
shape of their sides against the well-measured letters of the same font. All glyphs were raised by the same amount
(54 units in Arrighi 1524, 81 in Arrighi 1526), so that the letters stand on the baseline.

## 6. Checking

Proofs re-set OCR lines with the font under the scan and measure the overlap; source sheets put
each letter's averages from every book side by side. Proof overlap is about 0.33 (Rome), 0.25
(Epistola), 0.31 (Sophonisba) and 0.24 (Apologi); it is pulled down by OCR misreadings in the
re-set text, which has not been checked by hand.

**Fidelity** (`scripts/fidelity.py`, run by `scripts/fidelity_release.sh`) is the measure the
other revivals made with this pipeline publish. For each glyph it takes the median overlap
(IoU) between the glyph, rendered at the printed size, and each of its printed impressions. It
compares that with the overlap of the impressions with each other, measured the same way (crop
level, aligned to the sub-pixel by phase correlation). Because the labels are the OCR's, each book
is measured only against the impressions its averages actually used: the pages they drew on,
minus the impressions they rejected. A crop outside 0.6 to 1.6 times the glyph's size in either
direction (a fragment, or two letters) is left out. The scale is the base book's line pitch,
with other books scaled by their median x-height.

| Font | Measured on | Font vs print | Print vs print | Glyphs measured (of those in the catalogue) |
|---|---|---|---|---|
| Arrighi 1524 | *Coryciana* (Seville), *Epistola* and *Sophonisba* (Getty; Vicenza forms with ss03) | **0.787** | 0.735 | 83 of 96 |
| Arrighi 1526 | *Apologi* (BNC Firenze) | **0.792** | 0.728 | 48 of 53 |
| Arrighi 1526 | *Specchio di Esopo* (Google scan), on its own | 0.748 | 0.813 | 44 |
| Arrighi 1524 Impression | as Arrighi 1524 | **0.762** | 0.735 | 83 of 96 |
| Arrighi 1526 Impression | *Apologi* | **0.776** | 0.727 | 48 of 53 |

Punctuation, the apostrophe and the double hyphen are too small to measure this way. The swash C,
the flicked e and Z have no OCR labels to measure them against.

The *Specchio* is the one source where the font is further from the print than the impressions
are from each other. Its scan has about half the *Apologi*'s resolution (x-height 35 px against
62), and its impressions are heavier and blurrier, which makes them agree with each other more.
It was pooled into Arrighi 1526 at a lower weight than the *Apologi*. Every glyph's numbers are
in the catalogue (`specimen/Arrighi_catalogue.pdf`, `specimen/catalogue.json`).

## 6a. The Impression versions

Arrighi 1524 Impression and Arrighi 1526 Impression (`scripts/impression_fonts.sh`, `build.py
--variant=impression`) take one real impression of each sort instead of the average: the one that
departs least from the consensus, which `average.py` keeps beside each average. Before it is
traced, it is registered onto the averaged glyph (shifts of up to 4 scan px, best overlap). It is
then thresholded to the mean ink area of the real impressions, and only ink that touches the
averaged letter is kept, so a speck from the next line or a neighbour's edge drops out. Nothing
is smoothed or repaired: the impression's own grain, ink spread and wear stay. Sidebearings, body
and italic angle are the averaged font's, so the two versions set line for line alike.

As first chosen, every impression overlapped its average by 0.68 or more (`work/impression/review_*.png`
put each over its average). The lowest are Arrighi 1524's ff, f and j (0.68 to 0.72, a tail or
stem a little broken in that impression). An impression can be
replaced by another real one after review (`work/impression/picks.json`). In 1.000 the rebuilt letters (section 4) take a clean impression from their chosen
copies instead.

## 7. What is missing

See [fonts/COVERAGE.md](fonts/COVERAGE.md) for each font's characters. Not in either font: arabic
figures. Arrighi 1524: & has three impressions, K two, Q and X one each. Arrighi 1526: ( ' ; :
K Q X Y Z j k v w z, ffi, the q; sort; ff and œ are thin (11 to 13 impressions); single-impression
sorts were left out. Trissino's capitals Σ Ʒ Є appear only on the 1529 specimen sheet and are left out of this version. A sort is added only when enough real impressions of it are found.

The stand-ins are the ones printers of the time used: W is two V's set close, in both fonts, and w two v's in
Arrighi 1524; in Arrighi 1526 J gives the I, U the V and v the u. The *Apologi* prints u for v throughout (*uidebatur*,
*ciuitas*). Up to 0.920 the font had a "v", averaged from five impressions that turned out to be capital V's and P's of the
smaller type in the margins; it is gone.

## 8. Rebuilding

See [EXTENDING.md](EXTENDING.md) for the setup, the jobs in the order they were run, how to
rebuild the fonts from the averages, and how to add a book or fill a missing letter.
`scripts/typelib.json` holds the shared library settings the jobs ran with. The three ligature
OCR models are attached to the v0.900 release (see [MODELS.md](MODELS.md)), so every stage can be
rerun from the public scans.

# Extending Arrighi 1524 and Arrighi 1526

How to rebuild the fonts, measure them, add a book or fill a missing letter. Read
[DOCUMENTATION.md](DOCUMENTATION.md) first: its rule (measure, never invent) decides what may go
into a font.

This project differs from the other revivals made with the same pipeline (Caslon 1734, Colines,
Christoffel 1768, Kis 1691) in one way that matters here. Their pages were transcribed by hand, so
a few config files drive the whole build. Arrighi's pages, about 2,500 of them across 22
books, were read by OCR, so the build has more stages. The stages are run by the dated
`scripts/*.sh` jobs, listed below in the order they were run.

## Setup

- Python 3.12+ and
  `pip install numpy scipy opencv-python pillow fonttools uharfbuzz potracer kraken`.
  The `.sh` jobs need a POSIX shell (Git Bash on Windows). Run Python as `python -I -X utf8`.
- `python -I -X utf8 scripts/fetch_books.py` downloads every book in `scripts/books.json`
  (Internet Archive and Bayerische Staatsbibliothek) into `source/books/<id>/`. It is safe to
  rerun, and pages that fail are retried on the next run. [SOURCES.md](SOURCES.md) lists the few
  sources that have to be fetched by hand.
- OCR models, named by environment variables:
  - `KRAKEN`: the `kraken` executable.
  - `KRAKEN_SEG_MODEL`: the CATMuS line model `McCATMuS_nfd_nofix_V1.mlmodel` (public, from
    HTR-United).
  - `LIGOCR_V5`, `LIGOCR_V6`, `LIGOCR_TRI1`: the ligature-aware fine-tunes of McCATMuS that
    read ſ, æ, the ligature sorts and Trissino's letters. Download `ligocr_v5.safetensors`,
    `ligocr_v6.safetensors` and `ligocr_tri1.safetensors` from the
    [v0.900 release](https://github.com/nathanmsolomon/arrighi-italic/releases/tag/v0.900),
    then set the three variables to their paths, or put the files in the directory you run
    the jobs from. See [MODELS.md](MODELS.md) for which job uses which model and for their
    licence.
- `ARRIGHI_SEG=seg_tri1` for Arrighi 1524, or `ARRIGHI_SEG=seg_1526` for Arrighi 1526: which
  set of cut letters the scripts read.
- [Typst](https://typst.app), for the catalogue and specimen.

Everything the jobs make goes to `work/`, and only the hand-set parts of it are in this
repository:
- `work/kraken/<book>/`: OCR output (ALTO).
- `work/seg_tri1/<book>/<page>/` and `work/seg_1526/...`: cut letters with their
  `instances.json`.
- `work/seg_extra/` and `work/seg_accent/`: sorts found on the page ink, and the accented
  sorts.
- `work/avg/<set>/`: the averages (`avg_*.png`, `glyphs.json` with impression counts, and
  `metrics.json`).
- `work/avg/*/spacing_overrides.json` and `work/vicenza/sources.json`: the hand-set sides and
  the Vicenza letter sources. These are included.

## Rebuild from the start

The jobs, in the order they were run. Each one is rerun-safe: it skips work that is already
done.

| Stage | Job | What it makes |
|---|---|---|
| OCR + cut, Vicenza | `tri1_books.sh` | Trissino's books read with the tri1 model, letters cut and re-cut by template |
| OCR + cut, Rome | `rome_tri1.sh` | the *Coryciana* read the same way; design sheet |
| Average | `average_books.sh`, `average_vicenza_chars.sh` | every letter of each book averaged; Trissino's rarer sorts |
| More books | `tri1_more.sh`, `tri1_after.sh`, `tri1_nov10.sh`, `polito_retry_nov12.sh`, `gather_nov18.sh` | the other 1524–29 books, read and cut |
| Sorts the OCR cannot read | `find_U.sh`, `lig_nov11.sh`, `accent_nov11.sh` | Ʊ, tt and gg, and the accented vowels as whole sorts |
| Descenders | `deep_nov11.sh`, `deep_font_nov11.sh` | descender letters re-averaged without the old clip |
| Pool | `new_books_nov12.sh`, `pool_nov13.sh`, `new_books_nov18.sh`, `pool_nov20.sh` | thin letters pooled from the extra books, then the **Arrighi 1524** build |
| Arrighi 1526 | `later_1526.sh`, `later1526_font.sh` | the *Apologi* and *Specchio* read, cut, averaged and pooled, then the **Arrighi 1526** build |
| Release | `make_release.sh` | release-named fonts, TrueType copies, coverage, fidelity, catalogue, specimen |

`run_all.sh`, `controls.sh` and `controls_v6.sh` are the earlier survey and comparison runs.
They chose the books and checked the OCR, and no font depends on them.

## Rebuild the fonts from the averages

Once `work/avg/` exists, the last steps of `pool_nov20.sh` and `later1526_font.sh` rebuild the
fonts on their own:

```sh
# Arrighi 1524: spacing from the Coryciana's printed pairs, then the build with the Vicenza letters
python -I -X utf8 scripts/word_pos.py ARes06407 tri1 work/avg/ARes06407_pilot
ls -d "$PWD"/work/spacing/ARes06407/n* > work/avg/spacing_dirs_ARes06407.txt
python -I -X utf8 lib/spacing.py work/avg/ARes06407_pilot 0 @work/avg/spacing_dirs_ARes06407.txt
python -I -X utf8 scripts/vicenza_sides.py
python -I -X utf8 scripts/build.py work/avg/ARes06407_pilot fonts/pilot/Arrighi1524Pilot-Italic.otf --vicenza=work/vicenza/sources.json

# Arrighi 1526: body = the Apologi's line pitch (189 px); the i's dot kept at half its peak
ARRIGHI_SEG=seg_1526 python -I -X utf8 scripts/word_pos.py ita-bnc-mag-00000616-001 v6 work/avg/later1526/font
ls -d "$PWD"/work/spacing/ita-bnc-mag-00000616-001/n* > work/avg/later1526/spacing_dirs_ita-bnc-mag-00000616-001.txt
python -I -X utf8 lib/spacing.py work/avg/later1526/font 0 @work/avg/later1526/spacing_dirs_ita-bnc-mag-00000616-001.txt
python -I -X utf8 scripts/build.py work/avg/later1526/font fonts/later1526/Arrighi1526Pilot-Italic.otf --pitch=189 --space=137 --dots="i,j,?,;,:,!"

# the Impression versions: one real impression per sort, same metrics (and review sheets)
sh scripts/impression_fonts.sh

# release names, TrueType copies, coverage, fidelity, catalogue and specimen
sh scripts/make_release.sh
```

## Measure

`scripts/fidelity_release.sh` measures each font against the impressions its averages used: for
each glyph, the median overlap (IoU) with its printed impressions, compared with the overlap of the
impressions with each other. It writes `work/fidelity/*.json`. `scripts/catalogue.py` prints those
numbers in `specimen/Arrighi_catalogue.pdf` and in `specimen/catalogue.json`. Proofs
(`scripts/proof.py <font> <book> <page> <out.png>`) set a page's OCR text in the font under the
scan.

## Add a book

1. Add it to `scripts/books.json` (`id`, `src`: `ia` or `bsb`, `what`, and `type`: `first`
   for the 1524 italic or `later` for the 1526) and run `fetch_books.py`.
2. Read and cut it as `tri1_nov10.sh` does: OCR with the tri1 model (or v6 for the 1526 type),
   then `seg_ocr.py`, then `recut.py` twice.
3. Average it, bring it onto the base book's scale and check it against the base, as
   `new_books_nov18.sh` does. Its report lists which letters the book would add or thicken.
4. Pool it as `pool_nov20.sh` does. `pool_books.py` leaves out any book whose average of a
   letter does not match the others (correlation below 0.85).
5. Rebuild, measure, and look at the before/after sheets.

## Fill a missing letter

A letter is added only when real impressions of that sort are found. It is never drawn, composed
from other glyphs or mirrored.
- **The OCR misreads it** (the parentheses, Ʊ, the swash C, ç, tt and gg): seed
  `find_sort.py` with one or two impressions found by eye. It finds the rest on the page ink.
  Check its review sheet, then average.
- **The OCR labels other letters with it** (y, g in the *Apologi*): filter the cuts with
  `pick_y.py` or `pick_desc.py` (by descender) or `split_sort.py` (by shape template) before
  averaging.
- **It printed only a handful of times** (è, ù): pick the impressions by eye with
  `pick_accented.py`, which records each kept and rejected cut and the reason.

Then add the average to the build (to the base set, or as a line in `work/vicenza/sources.json`
for a Vicenza letter), give it sides in that set's `spacing_overrides.json` if it has no measured
neighbours, and say why there.

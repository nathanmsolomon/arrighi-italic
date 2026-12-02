# Arrighi 1524 and Arrighi 1526

Digital reconstructions of the two italic types of Ludovico degli Arrighi, the papal scribe
who turned printer in Rome in the 1520s, built from impressions of the real type rather than
redrawn:

- **Arrighi 1524**: his first italic, as printed in the *Coryciana* (Rome, 1524), with the
  forms it took when Gian Giorgio Trissino printed with it in Vicenza (1529) and the extra
  letters Trissino had cut for his spelling reform (ε ω Ω ç and others).
- **Arrighi 1526**: his later, larger italic, from Pandolfo Collenuccio's *Apologi* and
  *Specchio di Esopo* (1526).

![Arrighi 1524 specimen](specimen/Arrighi1524_specimen.png)

![Arrighi 1526 specimen](specimen/Arrighi1526_specimen.png)

**Version 0.900: a preview.** The letters are complete enough to set text in the languages
the books used (Latin and Italian); the gaps are listed below and in
[fonts/COVERAGE.md](fonts/COVERAGE.md).

## How they were made

Every glyph is the **registered average of many printed impressions of that sort**: the pages
were read with an OCR model trained on Arrighi's letters, each letter was cut from the scan,
the impressions of each sort were aligned and averaged, and the average was traced. Spacing
is solved from how the letters actually stood next to each other on the page. The method is
the one used for [Caslon 1734](https://github.com/nathanmsolomon/caslon-1734); the details,
and every decision taken along the way, are in [DOCUMENTATION.md](DOCUMENTATION.md).

## Faithful, not completed

Nothing is invented. A sort that never printed, or that printed too rarely or too badly to
average, is **missing**: it is not drawn, composed from other letters, or mirrored. The
italic capitals of this period are upright roman-style capitals, as printed. Arabic figures
are missing from both fonts (the books print too few of them).

## Installing

Download the fonts from the **[Releases](https://github.com/nathanmsolomon/arrighi-italic/releases)**
page: one zip of TrueType fonts, one of OpenType, each with installation notes.

Install **one** of the two sets, not both: they share font names, and with both installed an
application may pick either.

- **Microsoft Word and Office: use the TrueType set** (`fonts/ttf/` here). Word lays out text in
  OpenType fonts with PostScript (CFF) outlines in another font.
- **Everything else** (InDesign, Affinity, LibreOffice, macOS, the web): the OpenType set
  (`fonts/*.otf`), the reference versions.

## Using the fonts

The fonts set the long s (ſ) and Arrighi's ligature sorts through the standard ligatures
feature, which is on by default.

Arrighi 1524 also has:

| Feature | What it does |
|---|---|
| `ss01` | the flicked final e of the *Coryciana* |
| `ss02` (and `swsh`) | the swash italic C |
| `ss03` | the Vicenza forms of p q v G ſt (Trissino's 1529 printing) |
| `q` + U+A76B | the *-que* sort q; |
| U+A759, U+A759 U+0303 | q with a stroke (*quod*), with a tilde above |
| ε ω Ω ç z j k, ki, ’, ⸗, Ʊ | Trissino's letters, apostrophe, double hyphen and capital U |
| à ò ì è ù and Trissino's ὲ (U+1F72) | the accented vowels, each a whole sort |

In Word, stylistic sets are bit flags: `Font.StylisticSet = 1` is ss01, 2 is ss02, 4 is ss03.
Word sends private-use code points to another font, so use the stylistic sets rather than
U+E012/U+E013.

## Sources

The scans are not included. [SOURCES.md](SOURCES.md) lists every book and copy used, and
`scripts/fetch_books.py` downloads the ones that are freely downloadable (Internet Archive,
Bayerische Staatsbibliothek). The fonts are averages of the printed letters, not copies of
any image.

## Licence

Fonts: SIL Open Font License 1.1 with Reserved Font Names "Arrighi 1524" and "Arrighi 1526"
([OFL.txt](OFL.txt)). Everything else: MIT ([LICENSE](LICENSE)).

# Arrighi 1524 and Arrighi 1526

Digital reconstructions of the two italic types of **Ludovico degli Arrighi**, the papal scribe
who turned printer in Rome in the 1520s. The fonts are built from impressions of the real type
on his pages, not redrawn.

- **Arrighi 1524**: his first italic, as printed in the *Coryciana* (Rome, 1524). It also has
  the forms the type took when Gian Giorgio Trissino printed with it in Vicenza (1529), and the
  extra letters Trissino had cut for his spelling reform (ε ω Ω ç and others).
- **Arrighi 1526**: his later, larger italic, from Pandolfo Collenuccio's *Apologi* and
  *Specchio di Esopo* (1526).

![Arrighi 1524 specimen](specimen/Arrighi1524_specimen.png)

![Arrighi 1526 specimen](specimen/Arrighi1526_specimen.png)

There are enough letters to set text in the languages the books used (Latin and Italian). The
gaps are listed below.

## The fonts

| Family | Base book | Body (line pitch) | Glyphs | Fidelity: font vs print (print vs print) |
|---|---|---|---|---|
| Arrighi 1524 | *Coryciana*, Rome 1524 (Seville copy); Trissino's *Epistola* and *Sophonisba*, Vicenza 1529 (Getty copies) | ~18.5 pt | 101 | **0.787** (0.735) |
| Arrighi 1524 Impression | the same | ~18.5 pt | 101 | **0.762** (0.735) |
| Arrighi 1526 | Collenuccio, *Apologi*, Rome 1526 (BNC Firenze copy) | ~22.7 pt | 55 | **0.792** (0.728) |
| Arrighi 1526 Impression | the same | ~22.7 pt | 55 | **0.776** (0.727) |

Each font comes in two versions:

- **Arrighi 1524**, **Arrighi 1526**: the shape of the type itself, estimated by registering
  and averaging every usable impression of each sort. Most letters of Arrighi 1524 are
  averaged from 70 to 85 impressions in the *Coryciana*. Trissino's ε and ω are averaged from
  more than 1,000 each.
- **Arrighi 1524 Impression**, **Arrighi 1526 Impression**: one real, typical impression of
  each sort, as it printed, with its ink spread and wear. The two versions share their spacing,
  body and italic angle, so a text sets line for line alike in either.

![Arrighi 1524 Impression specimen](specimen/Arrighi1524Impression_specimen.png)

Fidelity is the median overlap (IoU) between each letter of the font and its printed
impressions. In all four fonts it beats the overlap of the impressions with each other. The pages
were read by OCR, not transcribed by hand. See DOCUMENTATION.md for how that affects the
measurement and for the one source where the font scores lower.

## Partial fonts, on purpose

Nothing is invented. A sort that never printed, or that printed too rarely or too badly to
average, is **missing**: it is not drawn or mirrored. The only stand-ins are the ones printers of
the time used: W is two V’s set close (and w two v’s in Arrighi 1524). Arrighi 1526 has no J, U or v:
J gives the font's I, U its V, and v its u, as the *Apologi* itself prints (*uidebatur*). The
catalogue ([specimen/Arrighi_catalogue.pdf](specimen/Arrighi_catalogue.pdf)) shows every glyph,
the number of impressions it was averaged from, its fidelity, and what each font lacks.
[fonts/COVERAGE.md](fonts/COVERAGE.md) lists the characters as text.

- **Neither font has figures or !.** The books print too few of them, or none.
- **Arrighi 1524** lacks nothing else a Latin or Italian text of the time calls for. The italic capitals of this period are
  upright roman-style capitals, as printed. Its weakest glyphs are è (a single impression),
  ò, à and Trissino's ὲ, ſ and ſi (long, thin strokes),
  Q and X (one each).
- **Arrighi 1526** also lacks Q X Y Z j k v w z, the accented vowels, ; : ( & and ’. Its weakest
  glyph is ff.

## Using the fonts

- The body is the measured line pitch, set solid. Set Arrighi 1524 at about **18.5 pt** and
  Arrighi 1526 at about **22.7 pt** to match the books at actual size.
- The long s (ſ, U+017F) and Arrighi's ligature sorts come from typing their letters (standard
  ligatures, on by default). In Microsoft Word, Font > Advanced > Ligatures: All.

Arrighi 1524 also has:

| Feature | What it does |
|---|---|
| `ss01` | the flicked final e of the *Coryciana* |
| `ss02` (and `swsh`) | the swash italic C |
| `ss03` | the Vicenza forms of p q v G ſt (Trissino's 1529 printing) |
| `q` + U+A76B | the *-que* sort q; |
| U+A759, U+A759 U+0303 | q with a stroke (*quod*), with a tilde above |
| ε ω Ω ç z j k, ki, ’, ⸗, Ʊ | Trissino's letters, apostrophe, double hyphen and capital U |
| à ò ì è ù and Trissino's ὲ (U+1F72) | the accented vowels, each a whole sort |

In Word, stylistic sets are bit flags: `Font.StylisticSet = 1` is ss01, 2 is ss02, 4 is ss03.
Word sends private-use code points to another font, so use the stylistic sets rather than
U+E012/U+E013.

## Installing

Download the fonts from the **[Releases](https://github.com/nathanmsolomon/arrighi-italic/releases)**
page: one zip of TrueType fonts, one of OpenType, each with installation notes. Install **one**
of the two sets, not both: they share font names, and with both installed an application may
pick either.

- **Microsoft Word and Office: use the TrueType set** (`fonts/ttf/`). Word on Windows does not
  lay out OpenType fonts with CFF outlines correctly.
- **Everything else (InDesign, Affinity, LibreOffice, macOS, the web): the OpenType set**
  (`fonts/*.otf`). These are the reference versions.

## Repository

- `fonts/`: the four OpenType (CFF) fonts; `fonts/ttf/`: the same with TrueType outlines;
  `fonts/COVERAGE.md`: every character in each font.
- `specimen/`: a specimen and the catalogue (PDF, with their Typst sources), the per-glyph
  numbers in `catalogue.json`, and the specimen images above.
- `DOCUMENTATION.md`: the type, reading the pages, averaging, outlines, spacing, checks, and
  what is missing.
- `EXTENDING.md`: how to rebuild the fonts, measure them, add a book or fill a missing letter.
- `SOURCES.md`: every book and copy used.
- `scripts/`, `lib/`: the complete pipeline (Python). `lib/` holds the averaging, spacing and
  outline code shared with the other revivals. `work/` holds the hand-set spacing overrides and
  the Vicenza letter sources.
- `MODELS.md`: the three OCR models the pages were read with, attached to the release (CC BY 4.0).
- The scans are not redistributed: `scripts/fetch_books.py` downloads the freely available ones.

## Why "Arrighi 1524" and "Arrighi 1526"

The fonts are named after the printer and the year of each type's first book. Arrighi's italics
have been revived before, most famously as Frederic Warde's *Arrighi* (the italic companion of
Bruce Rogers's *Centaur*) and Monotype's *Blado*. These fonts are unrelated to any of them:
they are averages of the printed letters, not redrawings.

## Changes

- **1.0.1** (December 2026): no letter changes its look. The W of the Impression fonts, two V's set close, had overlapping
  outlines, which could leave small gaps in cutting or engraving software; it is now one outline.
  The box shown for a missing character is an open box again, not a black one.
- **1.000** (December 2026): first full release. Eighteen glyphs rebuilt, because blotted, broken or wrongly labelled
  impressions had crept into their averages: among them the e of both fonts, whose eye had closed, and the question
  mark, double hyphen, è and ff of Arrighi 1524. The v of Arrighi 1526 is removed: it had been averaged from capital
  V's and P's of the smaller type in the book's margins, and the book has no v. Letters set much too tight or too loose are respaced, above all the f
  of Arrighi 1524 and the capitals of Arrighi 1526. Both fonts now stand on the baseline (they sat 54 and 81 units
  below it). New stand-ins: W in both fonts, w in Arrighi 1524, J, U and v in Arrighi 1526. These changes were set into the finished
  fonts, so a plain run of the scripts does not reproduce them.
- **0.920** (December 2026): no more ink wedges where two strokes nearly meet. The tracing step that restores faint
  hairlines used to fill the narrow gap between close strokes, capping a stroke with a small
  diamond or joining two strokes. A dozen letters in the two fonts lose such a wedge; nothing else changes.
- **0.910** (December 2026): the Impression versions of both fonts. The averaged fonts are unchanged.
- **0.900** (December 2026): first public version, a preview.

## Credits

Scans: **Universidad de Sevilla** and the **Getty Research Institute**, via the **Internet
Archive**; **Biblioteca Nazionale Centrale di Firenze**; the **Bayerische Staatsbibliothek**;
and the other libraries listed in [SOURCES.md](SOURCES.md). The scans themselves are not
included here.

Made with the same pipeline as [Caslon 1734](https://github.com/nathanmsolomon/caslon-1734),
[Colines Gros-romain](https://github.com/nathanmsolomon/colines-1531),
[Christoffel 1768](https://github.com/nathanmsolomon/christoffel-1768) and
[Kis 1691](https://github.com/nathanmsolomon/kis-1691).

## Licence

Fonts: [SIL Open Font License 1.1](OFL.txt), Reserved Font Names "Arrighi 1524" and "Arrighi 1526".
Code and documentation: [MIT](LICENSE).

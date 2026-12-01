# Sources

The scans are not in this repository. `scripts/fetch_books.py` downloads every book below
into `source/books/<id>/` (rerun-safe).

| Id | Book | Font | Where |
|---|---|---|---|
| `ARes06407` | Coryciana, Rome 1524 (Sevilla) | Arrighi 1524 | Internet Archive |
| `epistoladeltriss00tris` | Trissino, Epistola etc., Vicenza 1529 (Getty, 500 ppi) | Arrighi 1524 | Internet Archive |
| `ita-bnc-mag-00000616-001` | Collenuccio, Apologi, 1526 (BNCF, 600 ppi) | Arrighi 1526 | Internet Archive |
| `lasophonisbadelt00tris` | Trissino, Sophonisba, Vicenza 1529 (Getty, 350 ppi) | Arrighi 1524 | Internet Archive |
| `bub_gb_jgQWxZ0d7gYC` | Coryciana 1524 (BNC Roma, Google) | Arrighi 1524 | Internet Archive |
| `bub_gb_M_V8gq_9wW4C` | Coryciana 1524 (BNC Roma, Google) | Arrighi 1524 | Internet Archive |
| `dialogodeltrissi0000tris` | Trissino, Castellano, Vicenza 1529 (Warwick) | Arrighi 1524 | Internet Archive |
| `bub_gb_OdlUCTKVL7kC` | Trissino, Rime, Vicenza 1529 (BNC Roma, Google) | Arrighi 1524 | Internet Archive |
| `bub_gb_G3dxaF66GIkC` | Collenuccio, Specchio di Esopo, 1526 (Google) | Arrighi 1526 | Internet Archive |
| `bsb10147661` | Trissino, La poetica, Vicenza 1529 (BSB) | Arrighi 1524 | Bayerische Staatsbibliothek (digitale-sammlungen.de) |
| `bsb10147659` | Trissino, Castellano, Vicenza 1529 (BSB) | Arrighi 1524 | Bayerische Staatsbibliothek (digitale-sammlungen.de) |
| `bsb10147660` | Trissino, Epistola, Vicenza 1529 (BSB) | Arrighi 1524 | Bayerische Staatsbibliothek (digitale-sammlungen.de) |
| `laoperinadiludou00arri` | La Operina (woodcut hand, Getty) - reference only | reference (Arrighi's writing manual, woodcut) | Internet Archive |
| `bsb10197819` | Dante, De la volgare eloquenzia (tr. Trissino), Vicenza: Janiculo 1529 (BSB) | Arrighi 1524 | Bayerische Staatsbibliothek (digitale-sammlungen.de) |
| `bub_gb_uPTrwTBLIWwC` | Ferreri, Hymni novi ecclesiastici, Rome: Arrighi & Lautizio 1525 (BNC Roma, Google) | Arrighi 1524 | Internet Archive |
| `bsb10148100` | Trissino, Epistola, Vicenza 1529, second BSB copy | Arrighi 1524 | Bayerische Staatsbibliothek (digitale-sammlungen.de) |
| `bsb10314362` | Trissino, Rime, Vicenza 1529 (BSB, quarto, smaller images) | Arrighi 1524 | Bayerische Staatsbibliothek (digitale-sammlungen.de) |
| `bsb10166133` | Trissino, Sophonisba, Vicenza 1529 (BSB) | Arrighi 1524 | Bayerische Staatsbibliothek (digitale-sammlungen.de) |
| `SophonisbaTrissinoOpal` | Trissino, Sophonisba, Rome Sept 1524, Arrighi (Turin OPAL, colour) | Arrighi 1524 | Internet Archive |
| `image230corrMiscellaneaOpal` | Trissino, Epistola de le lettere, Rome 1524, Arrighi & Lautizio (Turin OPAL, colour) | Arrighi 1524 | Internet Archive |
| `bsb10166132` | Trissino, Sophonisba, Vicenza 1529 (BSB, 2nd copy) | Arrighi 1524 | Bayerische Staatsbibliothek (digitale-sammlungen.de) |
| `bsb10314363` | Trissino, Sophonisba, Vicenza 1529 (BSB, 3rd copy) | Arrighi 1524 | Bayerische Staatsbibliothek (digitale-sammlungen.de) |

## Sources that are not fetched automatically

| Source | Used for | Where |
|---|---|---|
| Tolomei ("Adriano Franci"), *Il Polito*, Rome: Arrighi, 1525 | Arrighi 1524: pooled thin sorts | Google Books scan (downloaded as PDF, 116 pp; unpacked by `scripts/pdf_pages.py` into `source/books/polito1525_google`) |
| Trissino, *Rime*, Vicenza: Ianiculo, 1529 (Lyon copy) | Arrighi 1524: pooled Vicenza forms | Google Books scan (PDF, 107 pp; `source/books/rime1529_lyon_google`) |
| Trissino/Ianiculo specimen sheet (*Alfabeto*), Vicenza 1529, Columbia University RBML, BOOKART Z232.J25 1529 L96 | the sheet's letter set; checking only (Σ Ʒ Є, which only the sheet shows, are left out of this version) | 600 ppi scan ordered from Columbia's Rare Book & Manuscript Library |
| The same sheet, Harvard, Houghton Library F TYPTS 525.29.847 | early comparison only; nothing in the fonts | Harvard Digital Repository, drs:23223666 |
| Romei, catalogue of Arrighi's editions | identifying the books | reference only |

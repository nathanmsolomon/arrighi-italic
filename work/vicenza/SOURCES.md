# Source per letter: Rome base + Vicenza (step 3, Nov 5)

Scale to Rome: Vicenza averages resized to Rome's x-height (ink height of n m u, ~5000 cut letters
per book: Rome 33.58 px, Epistola 40.15, Sophonisba 28.62; scripts/scale_avg.py). The x-height,
not line pitch, sets the scale: Rome's letters stand ~3% larger on the body than Vicenza's
(x-height/pitch 0.330 vs 0.323 / 0.319), and the font must match the letters, not the lines.
Checks: t registered against Rome's t gives 0.84 / 1.18 (broad peak); page-median x-heights
34/41/29 give 0.829 / 1.172.

| Book | scale | scaled dir (Rome canvas) |
|---|---|---|
| Epistola (Getty) | 0.836 | work/avg/epistoladeltriss00tris_rome |
| Sophonisba (Getty) | 1.174 | work/avg/lasophonisbadelt00tris_rome |

Comparison sheets (Rome | Epistola | Sophonisba, as build.py traces them):
work/vicenza/sources_a.png (G v p q t ſ ſt), work/vicenza/sources_b.png (z ë j ç ε ω Ω).

| Letter | Role | Source | n | Why |
|---|---|---|---|---|
| everything else | base | Rome ARes06407_pilot | | as built |
| ſ, t, ë | base | Rome | 81, 74, 78 | same design in both cities; the Vicenza ſ averages also carry a piece of the next letter |
| ſt | Vicenza alternate (short ſ) | Epistola | 89 | clean; Sophonisba the same shape |
| v | Vicenza alternate | Epistola | 91 | Sophonisba the same |
| G | Vicenza alternate (roman) | Epistola | 93 | most impressions |
| p | Vicenza alternate (long descender) | **Sophonisba** | 26 | Epistola's p is ragged (mixed set, known weak) |
| q | Vicenza alternate (long descender) | **Sophonisba** | 37 | Epistola's q has a blob on the foot (q; or swash cuts mixed in) |
| z | Trissino | Epistola | 96 | Rome has no z average |
| j | Trissino | Epistola | 15 | Rome's 4 blur; Sophonisba 8 |
| ç | Trissino | Epistola | 3 | the only one; weak, compare the specimen sheet's ç before release |
| ε | Trissino | Epistola | 91 | Rome's "ε" is a mislabelled c |
| ω | Trissino | Epistola | 94 | |
| Ω | Trissino | Epistola | 60 | |

Not done yet (step 4): spacing for the Vicenza letters (build.py needs metrics.json per source
dir: word_pos.py + spacing.py on the Vicenza books, then scale the metrics by the same factor),
glyph names for the alternates (p.vic etc. and a "Vicenza" stylistic set), and codes for
Trissino's letters.

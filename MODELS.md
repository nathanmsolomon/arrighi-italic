# OCR models

Three Kraken recognition models read the pages these fonts were built from. They are attached to
the [v0.900 release](https://github.com/nathanmsolomon/arrighi-italic/releases/tag/v0.900) and
are not stored in the repository.

| File | Used by | What it is | SHA-256 |
|---|---|---|---|
| `ligocr_tri1.safetensors` | Arrighi 1524: every `tri1_*.sh`, `rome_tri1.sh`, `gather_nov18.sh`, `polito_retry_nov12.sh` | v6 fine-tuned further on 101 hand-transcribed lines in Trissino's spelling (*Epistola* 1529 and the 1529 specimen sheet). It adds ε, ω, ç (U+E010), the flicked e (U+E012) and more j. Held-out Trissino page: character error 2.2%; ε read 22 of 23 times, ω 44 of 44. | `aad5c278281c58f708df7930b0ea269f993f99e546add5fdc4be1c38006658dc` |
| `ligocr_v6.safetensors` | Arrighi 1526 (`later_1526.sh`), `controls_v6.sh` | The general model of the family, for any early-modern roman or italic. Diplomatic character error 1.6% on an unseen test page (Fludd 1617); ligatures and ſ read in full. | `fded3855f2811804aaf72d26f3ab6c61e07a1a9c25ff234c7a632dd63821257d` |
| `ligocr_v5.safetensors` | the survey runs (`run_all.sh`, `controls.sh`); `kraken_books.py` without `--model` | The earlier version of v6 (2.1% on the same page). | `3a504bbdf57c18270e76a2474658f46a908f36c634bfde94e0e12144f04d9f72` |

All three are fine-tunes of **McCATMuS** (Alix Chagué, *McCATMuS: Transcription model for
handwritten, printed and typewritten documents from the 16th century to the 21st century*,
[doi:10.5281/zenodo.13788177](https://doi.org/10.5281/zenodo.13788177), CC BY 4.0). They were
trained on diplomatic ground truth from type specimen sheets and early printed books, so unlike
the base model they keep ſ, æ and œ as letters of their own. They also output each ligature
sort as its letters joined by U+200D ZERO WIDTH JOINER (ſ‍t, c‍t, f‍i). The text is in NFD, as
with McCATMuS. `kraken_books.py` first segments each page with Kraken's default baseline
segmenter and reads it with McCATMuS itself (`McCATMuS_nfd_nofix_V1.mlmodel`, from the same
record), then re-reads those same lines with the fine-tune.

## Using them

```sh
export LIGOCR_V5=/path/to/ligocr_v5.safetensors
export LIGOCR_V6=/path/to/ligocr_v6.safetensors
export LIGOCR_TRI1=/path/to/ligocr_tri1.safetensors
export KRAKEN_SEG_MODEL=/path/to/McCATMuS_nfd_nofix_V1.mlmodel
python -I -X utf8 scripts/kraken_books.py --model=tri1 <book id>
```

Outside this project, they load like any Kraken model:
`kraken -i page.jpg out.txt segment -bl ocr -m ligocr_v6.safetensors`.

## Licence

The models are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), like the
model they were fine-tuned from. Credit McCATMuS (above) and this repository. The changes from
McCATMuS are the fine-tuning described here. The fonts stay under the OFL and the code under MIT
(see README.md).
